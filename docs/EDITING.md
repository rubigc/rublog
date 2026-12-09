# Editing rublog

All site content lives in simple JSON and Markdown files. You can edit them directly in your editor or online through [Pages CMS](../.pages.yml), then run `python build.py` (or push to `main` if Cloudflare Pages is connected).

## Where everything lives

| What you want to edit | In Pages CMS | By hand |
| --- | --- | --- |
| Site title, tagline, profile name, handle, bio, Discord, avatar, default theme mode | **Site and profile** | Edit matching fields in `site.json` (leave `tagline`, `handle`, or `bio` empty to hide them) |
| Live GitHub `currently` widget | **Site and profile → GitHub username / repo count** | Edit `github` and `github_limit` in `site.json` (leave `github` empty to hide) |
| Optional intro / bulletin box | **Site and profile → Optional intro box** | Fill in `bulletin` in `site.json` (hidden while empty) |
| `links` sidebar box | **Site and profile → Sidebar links** | Edit `contact_links` in `site.json` |
| Journal posts & screenshots | **Journal posts** | Add `.md` files in `posts/` and images in `media/` |
| Projects | **Projects** | Add `.md` files in `projects/` (short `summary` shows on the card; full Markdown body pops out on click) |
| Quick CSS tweaks | Edit in repo | Add overrides to `assets/custom.css` |
| Core theme & window structure | Edit in repo | `assets/style.css`, `template.html`, `build.py`, `assets/theme.js`, `assets/github.js` |

## Preview edits locally

Install the two Python build dependencies once:

```powershell
python -m pip install -r requirements.txt
```

Whenever you edit `site.json`, `posts/`, `projects/`, or `assets/`, run:

```powershell
python build.py
Start-Process .\index.html
```

Each build regenerates both `index.html` (for direct local preview) and `dist/` (for hosting).

## Live GitHub avatar & `currently` widget

- **Profile picture:** When `"avatar"` in `site.json` is left empty and `"github"` is set, rublog automatically loads your live GitHub profile picture (`https://avatars.githubusercontent.com/<username>?s=460`) — so changing your GitHub avatar updates the site without rebuilding. Uploading an image to `"avatar"` overrides it, and if offline it falls back to your monogram.
- **`currently` widget:** `assets/github.js` fetches your most recently pushed public repositories and their latest commit messages directly from GitHub's REST API in the visitor's browser (cached for 15 minutes in `localStorage` to stay well under rate limits). Pushing a commit to a public repo updates the widget automatically without rebuilding the site.

- Set `"github"` in `site.json` to your GitHub username (or `""` to hide the widget).
- Set `"github_limit"` (`1`–`8`) to choose how many repositories to list.
- Because it runs client-side without an embedded token, only **public** repositories appear.

## Default theme & custom CSS

- Set `"default_theme"` in `site.json` (or Pages CMS) to `"system"` (matches the visitor's browser/OS setting), `"dark"` (Win2K / IRIX Midnight Cobalt), or `"light"` (Platinum OS & Cobalt).
- Visitors can flip between Light and Dark anytime from the toggle button in the top navigation bar.
- Put your own CSS tweaks in `assets/custom.css` — it loads right after `assets/style.css` so your overrides stay separate from the core stylesheet.

## Write a journal entry

Create a Markdown file in `posts/`, e.g. `posts/2026-12-09-first-post.md`. Its filename becomes its permalink (`#2026-12-09-first-post`).

```markdown
---
title: First post
date: '2026-12-09'
summary: Short summary for the journal list.
category: Notes
---

Write your entry here in Markdown.

### Screenshots

![Example screenshot](media/example.png)
```

Entries sort automatically by date (newest first), and the monthly **Archive** window appears in the sidebar once you have at least one post.

## Add a project

Each project is a Markdown file in `projects/` (or an entry under **Projects** in Pages CMS). On the Projects tab it renders as a compact card showing the title, tag, optional thumbnail, and short `summary`; clicking the card pops out a retro window with the full Markdown write-up and external link button.

```markdown
---
title: Rublog
tag: Dev
summary: Short 1-2 line description shown on the project card.
url: https://github.com/rubigc/rublog
order: 1
---

Full project write-up in **Markdown** — headings, code blocks, screenshots, and lists all work here.
```

## Edit online & deploy

1. Connect `rubigc/rublog` to **Pages CMS** and pick `main` (or a draft branch).
2. Connect `rubigc/rublog` to **Cloudflare Pages**:
   - Build command: `python -m pip install -r requirements.txt && python build.py`
   - Output directory: `dist`
3. Every commit pushed to `main` (from Git or Pages CMS) automatically rebuilds and publishes the site.
