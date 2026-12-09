# Editing rublog

All site content lives in simple JSON and Markdown files. You can edit them directly in your editor or online through [Pages CMS](../.pages.yml), then run `python build.py` (or push to `main` if Cloudflare Pages is connected).

## Where everything lives

| What you want to edit | In Pages CMS | By hand |
| --- | --- | --- |
| Site title, tagline, bio, handle, status, mood, Discord, avatar, default theme hue & backdrop | **Site and profile** | Edit matching fields in `site.json` |
| Welcome bulletin box & interest tags | **Site and profile → Welcome bulletin box** | Edit `bulletin` in `site.json` (leave empty to hide) |
| `currently.log` sidebar widget | **Site and profile → Currently widget** | Edit the `currently` list in `site.json` |
| `links & nav` 2-column sidebar box | **Site and profile → Sidebar links** | Edit `contact_links` in `site.json` |
| `88x31 stamps` wall | **Site and profile → 88x31 pixel stamps** | Edit `badges` in `site.json` (built-in pixel stamps or custom 88×31 images in `media/`) |
| Journal posts & screenshots | **Journal posts** | Add `.md` files in `posts/` and images in `media/` |
| Projects page blocks | **Projects** | Edit `sections` in `projects.json` |
| Quick CSS tweaks | Edit in repo | Add overrides to `assets/custom.css` |
| Core theme & window structure | Edit in repo | `assets/style.css`, `template.html`, `build.py`, `assets/theme.js` |

## Preview edits locally

Install the two Python build dependencies once:

```powershell
python -m pip install -r requirements.txt
```

Whenever you edit `site.json`, `projects.json`, `posts/`, or `assets/`, run:

```powershell
python build.py
Start-Process .\index.html
```

Each build regenerates both `index.html` (for direct local preview) and `dist/` (for hosting).

## Customizing widgets & 88×31 stamps

Every sidebar widget and the welcome bulletin are optional — removing all items from a list in `site.json` hides that window automatically.

### Built-in & image 88×31 stamps

Each item in `badges` supports either a styled text badge or an actual 88×31 image (PNG/GIF) placed in `media/`:

```json
{ "label": "RUBLOG", "sub": "v1.0", "style": "cyber" }
```

Available built-in styles: `cyber`, `acid`, `ice`, `violet`, `amber`, `pink`, `chrome`.

To use a real 88×31 GIF or PNG:

```json
{ "label": "My stamp", "image": "media/my-stamp.gif", "url": "https://example.com" }
```

### Default theme & custom CSS

- Set `"theme_hue"` (`0`–`359`) and `"backdrop"` (`"grid"`, `"dots"`, `"hatch"`, or `"clean"`) in `site.json` to choose the default site look.
- Visitors can also preview other palettes, backdrops, or test an avatar color live from the **+ Customize** menu.
- Put your own CSS tweaks in `assets/custom.css` — it loads right after `assets/style.css` so your overrides stay separate from the core stylesheet.

## Write a journal entry

Create a Markdown file in `posts/`, e.g. `posts/2026-12-09-hello-rublog.md`. Its filename becomes its permalink (`#2026-12-09-hello-rublog`).

```markdown
---
title: Setting up rublog
date: '2026-12-09'
summary: First notes on the new retro cyber-portal layout.
category: Meta
---

Welcome to the new journal!

### Screenshots

![Portal screenshot](media/example.png)
```

Entries sort automatically by date (newest first), and the monthly **Archive** window appears in the sidebar as soon as your first post is published.

## Arrange Projects

Edit `projects.json` (or use **Projects** in Pages CMS) with any mix of `text`, `featured`, and `group` blocks:

```json
{
  "sections": [
    {
      "_block": "text",
      "body": "Small tools, experiments, and web things I'm building."
    },
    {
      "_block": "featured",
      "heading": "Featured",
      "items": [
        {
          "title": "rublog",
          "tag": "web",
          "description": "My Y2K cyber-portal blog & project site.",
          "url": "https://github.com/rubigc/rublog"
        }
      ]
    }
  ]
}
```

## Edit online & deploy

1. Connect `rubigc/rublog` to **Pages CMS** and pick `main` (or a draft branch).
2. Connect `rubigc/rublog` to **Cloudflare Pages**:
   - Build command: `python -m pip install -r requirements.txt && python build.py`
   - Output directory: `dist`
3. Every commit pushed to `main` (from Git or Pages CMS) automatically rebuilds and publishes the site.
