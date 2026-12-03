import fitz
import pytest
from fastapi.testclient import TestClient

from app.ingestion.chunker import chunk_pages
from app.ingestion.pdf_extractor import PDFExtractionError, extract_pdf
from app.main import app
from app.storage.memory import paper_store

client = TestClient(app)


def make_pdf(text: str = "Graph neural networks are used in scientific research.", title: str = "Test Research Paper") -> bytes:
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    document.set_metadata({"title": title, "author": "Synapse Test"})
    data = document.tobytes()
    document.close()
    return data


def test_extract_pdf_reads_text_and_metadata():
    paper = extract_pdf(make_pdf())
    assert paper.title == "Test Research Paper"
    assert paper.authors == "Synapse Test"
    assert paper.page_count == 1
    assert "Graph neural networks" in paper.pages[0].text


def test_extract_pdf_rejects_non_pdf():
    with pytest.raises(PDFExtractionError):
        extract_pdf(b"not a pdf")


def test_chunk_pages_preserves_page_number_and_limits_size():
    from app.ingestion.pdf_extractor import ExtractedPage

    page = ExtractedPage(page_number=3, text=" ".join(f"word{i}" for i in range(500)))
    chunks = chunk_pages([page], chunk_size=100, overlap=20)
    assert len(chunks) > 1
    assert all(chunk.page_number == 3 for chunk in chunks)
    assert all(len(chunk.text.split()) <= 100 for chunk in chunks)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_upload_and_fetch_paper():
    paper_store._papers.clear()
    response = client.post(
        "/papers/upload",
        files={"file": ("sample.pdf", make_pdf(), "application/pdf")},
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["title"] == "Test Research Paper"
    assert payload["passage_count"] >= 1

    detail = client.get(f"/papers/{payload['paper_id']}")
    assert detail.status_code == 200
    assert detail.json()["passages"][0]["page_number"] == 1


def test_upload_rejects_non_pdf_extension():
    response = client.post(
        "/papers/upload",
        files={"file": ("sample.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 415



def test_extract_pdf_uses_filename_when_metadata_title_is_missing():
    paper = extract_pdf(make_pdf(title=""), filename="mobile_learning_study_v2.pdf")
    assert paper.title == "mobile learning study v2"


def test_upload_uses_filename_as_title_fallback():
    paper_store._papers.clear()
    response = client.post(
        "/papers/upload",
        files={"file": ("mobile_learning_study.pdf", make_pdf(title=""), "application/pdf")},
    )
    assert response.status_code == 201
    assert response.json()["title"] == "mobile learning study"


def test_batch_upload_processes_multiple_pdfs_and_reports_failures():
    paper_store._papers.clear()
    response = client.post(
        "/papers/upload-batch",
        files=[
            ("files", ("first.pdf", make_pdf(title="First Paper"), "application/pdf")),
            ("files", ("second.pdf", make_pdf(title="Second Paper"), "application/pdf")),
            ("files", ("notes.txt", b"not a PDF", "text/plain")),
        ],
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["processed_count"] == 3
    assert payload["success_count"] == 2
    assert payload["failure_count"] == 1
    assert [item["success"] for item in payload["results"]] == [True, True, False]
    assert len(paper_store.list_papers()) == 2
