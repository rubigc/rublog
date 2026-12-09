/*
 * Live GitHub activity for the sidebar "currently" widget.
 * Fetches recently pushed public repositories and their latest commit message
 * directly in the browser (no site rebuild required), with a 15-minute cache.
 */
(() => {
  const widget = document.querySelector(".github-window");
  if (!widget) return;

  const user = (widget.dataset.githubUser || "").trim();
  const limit = Math.max(1, Math.min(8, Number(widget.dataset.githubLimit) || 4));
  const feed = widget.querySelector(".github-feed");
  if (!user || !feed) return;

  const CACHE_KEY = `rublog-gh:${user}:${limit}`;
  const CACHE_TTL_MS = 15 * 60 * 1000;

  function formatRelativeDate(iso) {
    if (!iso) return "";
    const then = new Date(iso);
    if (Number.isNaN(then.getTime())) return "";
    const diffSec = Math.max(0, Math.floor((Date.now() - then.getTime()) / 1000));
    if (diffSec < 3600) return `${Math.max(1, Math.floor(diffSec / 60))}m ago`;
    if (diffSec < 86400) return `${Math.floor(diffSec / 3600)}h ago`;
    const days = Math.floor(diffSec / 86400);
    if (days < 30) return `${days}d ago`;
    return then.toLocaleDateString("en-US", { month: "short", day: "numeric" });
  }

  function renderItems(items) {
    if (!items.length) {
      feed.innerHTML = '<p class="github-state">No recent public repos found.</p>';
      return;
    }

    const list = document.createElement("ul");
    list.className = "github-list";

    for (const item of items) {
      const li = document.createElement("li");
      li.className = "github-item";

      const head = document.createElement("div");
      head.className = "github-item-head";

      const link = document.createElement("a");
      link.href = item.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = item.name;
      head.append(link);

      const meta = document.createElement("span");
      meta.className = "github-meta";
      const parts = [];
      if (item.language) parts.push(item.language);
      const when = formatRelativeDate(item.pushedAt);
      if (when) parts.push(when);
      meta.textContent = parts.join(" · ");
      head.append(meta);

      li.append(head);

      if (item.commitMessage) {
        const msg = document.createElement("p");
        msg.className = "github-commit";
        msg.textContent = item.commitMessage;
        li.append(msg);
      }

      list.append(li);
    }

    feed.replaceChildren(list);
  }

  function readCache() {
    try {
      const raw = localStorage.getItem(CACHE_KEY);
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      if (!parsed || !Array.isArray(parsed.items)) return null;
      if (Date.now() - parsed.savedAt > CACHE_TTL_MS) return null;
      return parsed.items;
    } catch {
      return null;
    }
  }

  function writeCache(items) {
    try {
      localStorage.setItem(CACHE_KEY, JSON.stringify({ savedAt: Date.now(), items }));
    } catch {
      /* Ignore storage quota / privacy mode errors. */
    }
  }

  async function fetchLatestCommit(repoFullName) {
    try {
      const res = await fetch(
        `https://api.github.com/repos/${encodeURIComponent(repoFullName).replace("%2F", "/")}/commits?per_page=1`,
        { headers: { Accept: "application/vnd.github+json" } }
      );
      if (!res.ok) return "";
      const commits = await res.json();
      const firstLine = commits?.[0]?.commit?.message?.split("\n")[0]?.trim() || "";
      return firstLine;
    } catch {
      return "";
    }
  }

  async function loadActivity() {
    const cached = readCache();
    if (cached) {
      renderItems(cached);
      return;
    }

    try {
      const res = await fetch(
        `https://api.github.com/users/${encodeURIComponent(user)}/repos?sort=pushed&direction=desc&type=owner&per_page=${limit + 2}`,
        { headers: { Accept: "application/vnd.github+json" } }
      );
      if (!res.ok) throw new Error(`GitHub API ${res.status}`);
      const repos = await res.json();

      // Skip the profile README repo if other repos exist.
      const filtered = repos
        .filter((repo) => repo.name.toLowerCase() !== user.toLowerCase())
        .slice(0, limit);
      const selected = filtered.length ? filtered : repos.slice(0, limit);

      const items = await Promise.all(
        selected.map(async (repo) => ({
          name: repo.name,
          url: repo.html_url,
          language: repo.language || "",
          pushedAt: repo.pushed_at || repo.updated_at || "",
          commitMessage: await fetchLatestCommit(repo.full_name),
        }))
      );

      writeCache(items);
      renderItems(items);
    } catch {
      feed.innerHTML = '<p class="github-state">Could not reach GitHub right now.</p>';
    }
  }

  loadActivity();
})();
