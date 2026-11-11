/* Vanilla JS client. Untrusted document text is ALWAYS set via textContent,
   never assigned into innerHTML directly. */

async function refreshHealth() {
  try {
    const r = await fetch("/api/health");
    const h = await r.json();
    const el = document.getElementById("health");
    el.textContent = `status: ${h.status} | points: ${h.points_count} | docs: ${h.documents_count}`;
  } catch (e) {
    document.getElementById("health").textContent = "health check failed";
  }
}

document.getElementById("ingest-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const files = document.getElementById("files").files;
  if (!files.length) return;
  const fd = new FormData();
  for (const f of files) fd.append("files", f);
  const r = await fetch("/api/ingest", { method: "POST", body: fd });
  const data = await r.json();
  const ul = document.getElementById("ingest-results");
  ul.textContent = "";
  for (const item of data.results) {
    const li = document.createElement("li");
    if (item.error) {
      li.textContent = `${item.filename}: ERROR — ${item.error}`;
      li.className = "error";
    } else {
      li.textContent =
        item.images_count > 0
          ? `${item.filename}: ${item.chunks_count} chunks, ${item.images_count} images`
          : `${item.filename}: ${item.chunks_count} chunks`;
    }
    ul.appendChild(li);
  }
  refreshHealth();
});

document.getElementById("search-form").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const query = document.getElementById("query").value;
  const topk = parseInt(document.getElementById("topk").value || "10", 10);
  const r = await fetch("/api/search", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, top_k: topk }),
  });
  const data = await r.json();
  const container = document.getElementById("results");
  container.textContent = "";

  // Generated answer (RAG): model output is untrusted text, rendered as
  // markdown only after DOMPurify sanitization.
  const answerBox = document.getElementById("answer");
  const answerBody = document.getElementById("answer-body");
  const answerSources = document.getElementById("answer-sources");
  answerBody.textContent = "";
  answerSources.textContent = "";
  if (data.answer) {
    answerBox.hidden = false;
    answerBody.innerHTML = DOMPurify.sanitize(marked.parse(data.answer));
    for (const src of data.answer_sources || []) {
      const chip = document.createElement("span");
      chip.className = "source-chip";
      chip.textContent = `[Nguồn ${src.index}] ${src.filename}`;
      answerSources.appendChild(chip);
    }
  } else {
    answerBox.hidden = true;
  }

  for (const res of data.results) {
    const card = document.createElement("div");
    card.className = "result";

    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = `${res.payload.filename || ""} — page ${res.payload.page ?? "?"}, lang ${res.payload.language ?? "?"}`;

    card.appendChild(meta);

    // Image results: render the actual image from /images (image_ref is
    // server-generated, but URL-encode anyway and never build HTML strings).
    if (res.payload.content_type === "image" && res.payload.image_ref) {
      const img = document.createElement("img");
      img.className = "result-image";
      img.alt = res.payload.caption || "";
      img.src = "/images/" + encodeURIComponent(res.payload.image_ref);
      card.appendChild(img);
    }

    // Render markdown tables via marked, sanitized by DOMPurify before any
    // innerHTML assignment — untrusted document text never reaches the DOM
    // as unsanitized HTML (script tags, event handlers, javascript: URIs all
    // stripped by DOMPurify). The raw-text snippet div is deliberately not
    // appended: it duplicated the rendered content.
    const rendered = document.createElement("div");
    rendered.innerHTML = DOMPurify.sanitize(marked.parse(res.snippet));
    const safeSnippet = document.createElement("div");
    safeSnippet.appendChild(rendered);

    const scores = document.createElement("div");
    scores.className = "scores";
    scores.textContent = `rrf=${res.rrf_score.toFixed(4)} rerank=${res.rerank_score ?? "-"}`;

    card.appendChild(safeSnippet);
    card.appendChild(scores);
    container.appendChild(card);
  }
});

async function deleteDoc(docId) {
  if (!confirm("Delete this document?")) return;
  await fetch(`/api/docs/${docId}`, { method: "DELETE" });
  refreshHealth();
}

refreshHealth();
