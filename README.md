# rublog

![rublog retro cyber-portal preview](docs/preview.png)

**rublog** is rubi's personal corner of the web — a lightweight static blog and project portal styled like a dark Y2K / SpaceHey cyber-portal, with pixel typography, retro window modules, 88×31 stamps, and an accent theme that can adapt to your avatar.

[Editing guide](docs/EDITING.md) · [Site config](site.json) · [Journal](posts/) · [Projects](projects.json) · [Custom CSS](assets/custom.css)

## Features

- **Retro cyber-portal layout** — framed window panels (`rubi.exe`, `currently.log`, `links & nav`, welcome bulletin, `88x31 stamps`, and monthly archive)
- **Live customizer** — switch accent hues (or extract one automatically from your profile picture) and backdrop patterns (`grid`, `dots`, `hatch`, `clean`)
- **Flexible customization** — configure profile details, status/mood, sidebar widgets, and 88×31 badges in `site.json`, or drop SpaceHey-style CSS tweaks into `assets/custom.css`
- **Zero-framework static build** — one small Python script builds both `index.html` (offline preview) and `dist/` (deployment), with [Pages CMS](.pages.yml) support built in

## Run locally

Open `index.html` in any browser to view the current build. After making edits, rebuild from the repo root:

```sh
python -m pip install -r requirements.txt
python build.py
```

Refresh `index.html` to preview the update. The same build writes the deployable site into `dist/`.

## Customize it

| What you want to change | Where to edit | What happens |
| --- | --- | --- |
| Profile, status, mood, `currently.log`, links, bulletin, 88×31 stamps, default hue & backdrop | [site.json](site.json) | Updates the portal header, sidebar widgets, stamps, and default theme |
| Journal entries | [posts/](posts/) | Converts Markdown files into articles, journal feed rows, and monthly archive links |
| Project notes, featured grids, or lists | [projects.json](projects.json) | Renders project blocks in the exact order listed |
| Quick SpaceHey-style CSS tweaks | [assets/custom.css](assets/custom.css) | Overrides variables or rules cleanly on top of the base theme |
| Core theme tokens & layout | [assets/style.css](assets/style.css) | Controls the palette, window styling, typography, and breakpoints |

See [docs/EDITING.md](docs/EDITING.md) for examples of writing posts, adding custom 88×31 GIFs, and editing online with [Pages CMS](.pages.yml).

## Deploy with Cloudflare Pages

Connect `rubigc/rublog` to Cloudflare Pages with:

- **Production branch:** `main`
- **Build command:** `python -m pip install -r requirements.txt && python build.py`
- **Build output directory:** `dist`
