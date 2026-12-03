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


function GraphView({ graph, selectedId, onSelect }) {
  const [category, setCategory] = useState("all");
  const entities = graph.entities.filter((item) => category === "all" || item.category === category);
  const ids = new Set(entities.map((item) => item.entity_id));
  const points = new Map(entities.map((item, index) => {
    const angle = (2 * Math.PI * index / Math.max(entities.length, 1)) - Math.PI / 2;
    return [item.entity_id, { x: 400 + 300 * Math.cos(angle), y: 200 + 145 * Math.sin(angle) }];
  }));
  const edges = graph.relations.filter((edge) => ids.has(edge.source) && ids.has(edge.target));
  return <div className="graph-explorer">
    <div className="graph-toolbar"><span className="muted">Select a node to inspect its source passages.</span>
      <select value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Filter graph">
        <option value="all">All categories</option><option value="method">Methods</option><option value="dataset">Datasets</option><option value="concept">Concepts</option>
      </select>
    </div>
    <div className="graph-canvas"><svg viewBox="0 0 800 410" role="img" aria-label="Interactive knowledge graph">
      {edges.map((edge) => { const a = points.get(edge.source), b = points.get(edge.target); return <line key={edge.source + edge.target} x1={a.x} y1={a.y} x2={b.x} y2={b.y} className="graph-edge" strokeWidth={Math.min(1.5 + edge.cooccurrence_count * .4, 5)} />; })}
      {entities.map((entity) => { const p = points.get(entity.entity_id); return <g key={entity.entity_id} className={`graph-node ${entity.category} ${selectedId === entity.entity_id ? "selected" : ""}`} onClick={() => onSelect(entity.entity_id)} role="button" tabIndex="0" onKeyDown={(event) => { if (event.key === "Enter" || event.key === " ") onSelect(entity.entity_id); }}>
        <circle cx={p.x} cy={p.y} r={Math.min(8 + entity.mention_count, 19)} /><text x={p.x} y={p.y + 34} textAnchor="middle">{entity.name.length > 19 ? entity.name.slice(0, 17) + "…" : entity.name}</text>
      </g>; })}
    </svg></div>
    <div className="graph-legend"><span><i className="dot method"/>Method</span><span><i className="dot dataset"/>Dataset</span><span><i className="dot concept"/>Concept</span><span className="muted">{entities.length} nodes · {edges.length} links</span></div>
  </div>;
}

function App() {
  const [files, setFiles] = useState([]);
  const [uploadReport, setUploadReport] = useState([]);
  const [papers, setPapers] = useState([]);
  const [query, setQuery] = useState("");
  const [method, setMethod] = useState("hybrid");
  const [results, setResults] = useState([]);
  const [graph, setGraph] = useState(null);
  const [selectedEntity, setSelectedEntity] = useState(null);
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

  async function inspectEntity(entityId) {
    try { setSelectedEntity(await request(`/graph/entities/${encodeURIComponent(entityId)}`)); }
    catch (err) { setError(err.message); }
  }

  async function uploadPaper(event) {
    event.preventDefault();
    if (!files.length) return;
    setBusy("upload");
    setError("");
    setMessage("");
    setUploadReport([]);
    const form = new FormData();
    files.forEach((file) => form.append("files", file));
    try {
      const uploaded = await request("/papers/upload-batch", { method: "POST", body: form });
      setUploadReport(uploaded.results || []);
      setMessage(`Processed ${uploaded.processed_count} PDFs: ${uploaded.success_count} added, ${uploaded.failure_count} failed.`);
      setFiles([]);
      event.target.reset();
      if (uploaded.success_count > 0) {
        await refreshPapers();
        await refreshGraph();
      }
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
          <h2>Add papers</h2>
          <p className="muted">Select multiple text-based PDFs (up to 20 MB each, maximum 20 files). Files stay in the running API process.</p>
        </div>
        <form className="upload-form" onSubmit={uploadPaper}>
          <input
            aria-label="Choose PDF papers"
            type="file"
            accept="application/pdf,.pdf"
            multiple
            onChange={(event) => setFiles(Array.from(event.target.files || []))}
          />
          <button className="button primary" disabled={!files.length || busy === "upload"}>
            {busy === "upload" ? "Uploading…" : `Upload ${files.length || ""} PDF${files.length === 1 ? "" : "s"}`}
          </button>
        </form>
        {files.length > 0 && <p className="selected-files">{files.length} file(s) selected: {files.map((file) => file.name).join(", ")}</p>}
        {uploadReport.length > 0 && <ul className="upload-report">{uploadReport.map((item, index) => <li key={`${item.filename}-${index}`}><span className={item.success ? "upload-ok" : "upload-failed"}>{item.success ? "Added" : "Failed"}</span><span>{item.filename}</span><small>{item.message}</small></li>)}</ul>}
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
                    <p key={`${edge.source}-${edge.target}`}>
                      {path.nodes.find((node) => node.entity_id === edge.source)?.name || edge.source} <b>co-occurs with</b> {path.nodes.find((node) => node.entity_id === edge.target)?.name || edge.target} · {edge.cooccurrence_count} shared passages · {edge.evidence.map((item) => `p. ${item.page_number}`).join(", ")}
                    </p>
                  ))}
                </div>
              </article>
            )) : <div className="empty-state compact">No graph path found. Try a query containing a method, dataset, or concept present in the uploaded papers.</div>}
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
        ) : method !== "multihop" ? (
          <div className="empty-state">Search results will appear here.</div>
        ) : null}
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
            {graph.entities.length ? <GraphView graph={graph} selectedId={selectedEntity?.entity_id} onSelect={inspectEntity} /> : <div className="empty-state compact">No supported vocabulary matches yet. Upload a paper containing terms in the current baseline vocabulary.</div>}
            {selectedEntity && <section className="entity-detail">
              <div className="entity-detail-head"><div><p className="section-kicker">SELECTED ENTITY</p><h3>{selectedEntity.name}</h3><span className="muted">{selectedEntity.category} · {selectedEntity.mention_count} mentions</span></div><button className="text-button" onClick={() => setSelectedEntity(null)}>Close ×</button></div>
              <h4>Source evidence</h4>
              {selectedEntity.evidence.map((item, index) => <article className="evidence-row" key={item.passage_id + index}><div><strong>{item.paper_title || item.paper_id.slice(0, 8)}</strong><span>Page {item.page_number} · {item.paper_id.slice(0, 8)}</span></div><p>{item.excerpt || "Source passage available in paper."}</p></article>)}
            </section>}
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
