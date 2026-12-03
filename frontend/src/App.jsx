import { useEffect, useState } from "react";

const API = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, options);
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return body;
}

function App() {
  const [file, setFile] = useState(null);
  const [papers, setPapers] = useState([]);
  const [query, setQuery] = useState("");
  const [method, setMethod] = useState("hybrid");
  const [results, setResults] = useState([]);
  const [graph, setGraph] = useState(null);
  const [multiHop, setMultiHop] = useState(null);
  const [busy, setBusy] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function refreshPapers() {
    const data = await request("/papers");
    setPapers(data);
  }

  async function refreshGraph() {
    const data = await request("/graph");
    setGraph(data);
  }

  useEffect(() => {
    refreshPapers().catch((err) => setError(err.message));
  }, []);

  async function uploadPaper(event) {
    event.preventDefault();
    if (!file) return;
    setBusy("upload");
    setError("");
    setMessage("");
    const form = new FormData();
    form.append("file", file);
    try {
      const uploaded = await request("/papers/upload", { method: "POST", body: form });
      setMessage(`Added ${uploaded.title} · ${uploaded.passage_count} passages`);
      setFile(null);
      event.target.reset();
      await refreshPapers();
      await refreshGraph();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function search(event) {
    event.preventDefault();
    if (!query.trim()) return;
    setBusy("search");
    setError("");
    setMessage("");
    try {
      const isMultiHop = method === "multihop";
      const data = await request(isMultiHop ? "/search/multihop" : `/search/${method}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(isMultiHop
          ? { query, top_k: 8, max_hops: 3, max_paths: 10 }
          : { query, top_k: 8 }),
      });
      setMultiHop(isMultiHop ? data : null);
      setResults(isMultiHop ? [] : (data.results || []));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  async function loadGraph() {
    setBusy("graph");
    setError("");
    try {
      await refreshGraph();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  return (
    <main className="shell">
      <header className="topbar">
        <a className="wordmark" href="/">synapse<span>.</span></a>
        <span className="topnote">Scientific paper search · local prototype</span>
      </header>

      <section className="intro">
        <p className="eyebrow">RESEARCH WORKSPACE</p>
        <h1>Find the evidence in your papers.</h1>
        <p className="lede">Upload PDFs, search across passages, and inspect the concepts that appear together.</p>
      </section>

      {error && <div className="notice error" role="alert">{error}</div>}
      {message && <div className="notice success" role="status">{message}</div>}

      <section className="panel upload-panel">
        <div>
          <p className="section-kicker">01 / LIBRARY</p>
          <h2>Add a paper</h2>
          <p className="muted">Text-based PDF, up to 20 MB. Files stay in the running API process.</p>
        </div>
        <form className="upload-form" onSubmit={uploadPaper}>
          <input
            aria-label="Choose a PDF"
            type="file"
            accept="application/pdf,.pdf"
            onChange={(event) => setFile(event.target.files?.[0] || null)}
          />
          <button className="button primary" disabled={!file || busy === "upload"}>
            {busy === "upload" ? "Uploading…" : "Upload PDF"}
          </button>
        </form>
        <div className="library-line">
          <span>{papers.length} {papers.length === 1 ? "paper" : "papers"} in this session</span>
          {papers.length > 0 && <span>{papers.reduce((sum, paper) => sum + paper.passage_count, 0)} passages indexed</span>}
        </div>
        {papers.length > 0 && (
          <ul className="paper-list">
            {papers.map((paper) => (
              <li key={paper.paper_id}>
                <span>{paper.title}</span>
                <small>{paper.filename} · {paper.page_count} pages</small>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="search-section">
        <div className="section-heading">
          <div>
            <p className="section-kicker">02 / RETRIEVAL</p>
            <h2>Search your collection</h2>
          </div>
          <span className="muted">Results link back to source pages</span>
        </div>
        <form className="search-form" onSubmit={search}>
          <input
            className="query-input"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="e.g. How are mobile devices used for language learning?"
            aria-label="Search query"
          />
          <select value={method} onChange={(event) => setMethod(event.target.value)} aria-label="Retrieval method">
            <option value="hybrid">Hybrid</option>
            <option value="keyword">Keyword</option>
            <option value="semantic">Semantic</option>
            <option value="multihop">Multi-hop evidence</option>
          </select>
          <button className="button primary" disabled={!query.trim() || busy === "search"}>
            {busy === "search" ? "Searching…" : "Search"}
          </button>
        </form>

        {multiHop && (
          <section className="path-results">
            <div className="path-heading">
              <strong>Graph paths</strong>
              <span>{multiHop.paths.length} paths · up to {multiHop.max_hops} hops</span>
            </div>
            {multiHop.paths.length ? multiHop.paths.map((path, index) => (
              <article className="path-card" key={`${path.seed_entity_id}-${index}`}>
                <div className="path-nodes">
                  {path.nodes.map((node, nodeIndex) => (
                    <span className="path-node" key={`${node.entity_id}-${nodeIndex}`}>
                      <strong>{node.name}</strong><small>{node.category}</small>
                    </span>
                  ))}
                </div>
                <div className="path-evidence">
                  {path.edges.map((edge, edgeIndex) => (
                    <p key={`${edge.source.entity_id}-${edge.target.entity_id}`}>
                      {path.nodes.find((node) => node.entity_id === edge.source)?.name || edge.source} <b>co-occurs with</b> {path.nodes.find((node) => node.entity_id === edge.target)?.name || edge.target} · {edge.cooccurrence_count} shared passages · {edge.evidence.map((item) => `p. ${item.page_number}`).join(", ")}
                    </p>
                  ))}
                </div>
              </article>
            )) : <div className="empty-state compact">No multi-hop path found from the extracted query entities. Try a query containing a known method, dataset, or concept.</div>}
            <p className="path-note">{multiHop.note}</p>
          </section>
        )}

        {results.length > 0 ? (
          <div className="results">
            <div className="results-meta">{results.length} passages · {method === "multihop" ? "hybrid seed retrieval" : `${method} retrieval`}</div>
            {results.map((item, index) => (
              <article className="result" key={item.passage_id}>
                <div className="result-head">
                  <span className="result-number">{String(index + 1).padStart(2, "0")}</span>
                  <div className="result-source">
                    <strong>{item.paper_title || "Research paper"}</strong>
                    <span>Page {item.page_number} · {item.paper_id.slice(0, 8)}</span>
                  </div>
                  <span className="score">{Number(item.score).toFixed(4)}</span>
                </div>
                <p>{item.text}</p>
                {item.retrieval_sources && (
                  <div className="source-tags">
                    {item.retrieval_sources.map((source) => <span key={source}>{source}</span>)}
                  </div>
                )}
              </article>
            ))}
          </div>
        ) : (
          <div className="empty-state">Search results will appear here.</div>
        )}
      </section>

      <section className="panel graph-panel">
        <div className="section-heading">
          <div>
            <p className="section-kicker">03 / KNOWLEDGE GRAPH</p>
            <h2>Concepts found in the papers</h2>
            <p className="muted">Connections mean two extracted terms appeared in the same passage.</p>
          </div>
          <button className="button secondary" onClick={loadGraph} disabled={busy === "graph"}>
            {busy === "graph" ? "Loading…" : "Refresh graph"}
          </button>
        </div>
        {graph ? (
          <>
            <div className="graph-stats">
              <div><strong>{graph.paper_count}</strong><span>papers with matches</span></div>
              <div><strong>{graph.entity_count}</strong><span>entities</span></div>
              <div><strong>{graph.relation_count}</strong><span>co-occurrences</span></div>
            </div>
            {graph.entities.length ? (
              <div className="entity-list">
                {graph.entities.slice(0, 16).map((entity) => (
                  <div className="entity-row" key={entity.entity_id}>
                    <div><strong>{entity.name}</strong><small>{entity.category}</small></div>
                    <span>{entity.mention_count} mentions</span>
                  </div>
                ))}
              </div>
            ) : <div className="empty-state compact">No supported vocabulary matches yet. Upload a paper containing terms in the current baseline vocabulary.</div>}
          </>
        ) : <div className="empty-state compact">Upload a paper, then refresh to inspect extracted entities.</div>}
      </section>

      <footer>
        <span>Synapse · prototype</span>
        <span>Evidence first. No generated answers.</span>
      </footer>
    </main>
  );
}

export default App;
