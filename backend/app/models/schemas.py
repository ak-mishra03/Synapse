from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str


class PassageResponse(BaseModel):
    passage_id: str
    paper_id: str
    text: str
    page_number: int = Field(ge=1)
    chunk_index: int = Field(ge=0)


class PaperResponse(BaseModel):
    paper_id: str
    title: str
    authors: str | None = None
    filename: str
    page_count: int = Field(ge=1)
    passage_count: int = Field(ge=0)


class PaperDetailResponse(PaperResponse):
    passages: list[PassageResponse]


class UploadResponse(PaperResponse):
    message: str
