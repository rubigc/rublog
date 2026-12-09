# rublog

![rublog retro cyber-portal preview](docs/preview.png)

**rublog** is rubi's personal static blog and project site — styled with a retro workstation OS window layout, fixed **Win2K / IRIX Midnight Cobalt (Dark)** and **Platinum OS & Cobalt (Light)** modes, pixel typography, and a live GitHub activity widget.

[Editing guide](docs/EDITING.md) · [Site config](site.json) · [Journal](posts/) · [Projects](projects/) · [Custom CSS](assets/custom.css)

## Features

- **Retro cyber-portal layout** — clean Y2K window frames (`rubi`, `currently`, `links`, `Latest entries`, `Projects`, and monthly archive)
- **Live GitHub `currently` widget** — pulls your most recently pushed public repos and latest commit messages straight from GitHub in the browser, so it stays fresh without rebuilding the site
- **Two curated theme modes** — automatic system preference (`dark`/`light`) plus a 1-click toggle between **Win2K / IRIX Midnight Cobalt (Dark)** and **Platinum OS & Cobalt (Light)** with zero flash on load
- **Easy to make yours** — write your own bio, tagline, optional intro box, posts, and projects in JSON/Markdown or via [Pages CMS](.pages.yml), and add CSS tweaks in [assets/custom.css](assets/custom.css)

## Run locally

Open `index.html` in a browser to view the current build. After editing content or styles, rebuild from the repo root:

```sh
python -m pip install -r requirements.txt
python build.py
```

Refresh `index.html` to preview. The same build writes the deployable site to `dist/`.

## Customize it

| What you want to change | Where to edit | What happens |
| --- | --- | --- |
| Name, tagline, bio, Discord, GitHub username, sidebar links, optional intro box, default theme (`dark`/`light`/`system`) | [site.json](site.json) | Updates the header, profile, live GitHub widget, and default mode |
| Journal entries | [posts/](posts/) | Converts Markdown files into articles, journal rows, and monthly archive links |
| Projects | [projects/](projects/) | Renders compact project cards that pop out into full Markdown windows when clicked |
| Quick SpaceHey-style CSS tweaks | [assets/custom.css](assets/custom.css) | Overrides variables or rules cleanly on top of the base theme |
| Core theme tokens & layout | [assets/style.css](assets/style.css) | Controls palette, window styling, typography, and breakpoints |

See [docs/EDITING.md](docs/EDITING.md) for examples and [Pages CMS](.pages.yml) instructions.

## Deploy with Cloudflare Pages

Connect `rubigc/rublog` to Cloudflare Pages with:

- **Production branch:** `main`
- **Build command:** `python -m pip install -r requirements.txt && python build.py`
- **Build output directory:** `dist`
