/**
 * In-page GFM Markdown viewer for Ariadne GitHub Pages.
 * Fetches relative .md → marked → DOMPurify → #md-body.
 * Deep links: ?doc=purpose.md or #doc=purpose.md
 */

function resolveDocParam() {
  const params = new URLSearchParams(window.location.search);
  if (params.get("doc")) return params.get("doc");
  const hash = window.location.hash.replace(/^#/, "");
  if (hash.startsWith("doc=")) return decodeURIComponent(hash.slice(4));
  return null;
}

function setDeepLink(relPath) {
  const url = new URL(window.location.href);
  url.searchParams.set("doc", relPath);
  history.replaceState({}, "", url);
}

function rewireMarkdownLinks(container) {
  container.querySelectorAll("a[href]").forEach((a) => {
    const href = a.getAttribute("href") || "";
    if (href.startsWith("http://") || href.startsWith("https://") || href.startsWith("mailto:")) {
      return;
    }
    if (href.endsWith(".md") || href.includes(".md#")) {
      const clean = href.split("#")[0];
      a.addEventListener("click", (ev) => {
        ev.preventDefault();
        loadDoc(clean);
      });
    }
  });
}

async function loadDoc(relPath) {
  const titleEl = document.getElementById("md-title");
  const bodyEl = document.getElementById("md-body");
  const downloadEl = document.getElementById("md-download");
  const viewer = document.getElementById("md-viewer");
  if (!bodyEl || !viewer) return;

  viewer.hidden = false;
  if (titleEl) titleEl.textContent = relPath;
  if (downloadEl) {
    downloadEl.href = relPath;
    downloadEl.setAttribute("download", relPath.split("/").pop() || "doc.md");
  }

  try {
    const res = await fetch(relPath);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const text = await res.text();
    if (typeof window.marked === "undefined" || typeof window.DOMPurify === "undefined") {
      throw new Error("marked/DOMPurify not loaded");
    }
    const html = window.marked.parse(text, { gfm: true, breaks: false });
    bodyEl.innerHTML = window.DOMPurify.sanitize(html);
    rewireMarkdownLinks(bodyEl);
    setDeepLink(relPath);
    viewer.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (err) {
    bodyEl.innerHTML = `<p class="error">Failed to load <code>${relPath}</code>: ${String(err)}</p>`;
  }
}

function onDocOpenClick(ev) {
  const download = ev.target.closest("a.download-raw");
  if (download) return;
  const el = ev.target.closest("[data-md]");
  if (!el) return;
  const path = el.getAttribute("data-md");
  if (!path) return;
  ev.preventDefault();
  loadDoc(path);
}

function boot() {
  document.addEventListener("click", onDocOpenClick);
  const initial = resolveDocParam();
  if (initial) loadDoc(initial);
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", boot);
} else {
  boot();
}

export { loadDoc };
