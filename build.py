"""Build rublog into index.html (local preview) and dist/ (Cloudflare Pages)."""
from datetime import date
from html import escape
from itertools import groupby
from pathlib import Path
from shutil import copytree, rmtree
from string import Template
from urllib.parse import urlsplit
import json
import re

import markdown
import yaml

ROOT = Path(__file__).resolve().parent

CONTACT_ICONS = {
    "code": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M5 4 1 8l4 4M11 4l4 4-4 4M9 2 7 14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="square"/></svg>',
    "note": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 2h10v12H3zM5 5h6M5 8h6M5 11h4" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>',
    "folder": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 3h4l2 2h6v8H2z" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>',
    "clock": '<svg viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 5v3l2 2" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>',
    "link": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M6.5 9.5 9.5 6.5M5 7 3.5 8.5a2.5 2.5 0 0 0 3.5 3.5L8.5 10.5M11 9l1.5-1.5A2.5 2.5 0 0 0 9 4L7.5 5.5" fill="none" stroke="currentColor" stroke-width="1.5"/></svg>',
    "star": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 2 9.8 6l4.2.4-3.2 2.8 1 4.2L8 11.2 4.2 13.4l1-4.2L2 6.4 6.2 6z" fill="none" stroke="currentColor" stroke-width="1.4"/></svg>',
}

BADGE_STYLES = {"cyber", "acid", "ice", "violet", "amber", "pink", "chrome"}
BACKDROPS = {"grid", "dots", "hatch", "clean"}


def safe_url(value):
    value = (value or "").strip()
    if not value:
        return ""
    if urlsplit(value).scheme.lower() not in ("", "https", "http") or value.startswith(("//", "\\")):
        raise ValueError(f"Unsupported URL: {value}")
    return escape(value.removeprefix("/"), quote=True)


def external_attrs(url):
    return ' target="_blank" rel="noopener noreferrer"' if url.startswith(("http://", "https://")) else ""


def project(item):
    title = escape(item["title"])
    link = safe_url(item.get("url"))
    if link:
        title = f'<a href="{link}"{external_attrs(link)}>{title}</a>'
    image = safe_url(item.get("image"))
    thumb = f'<img class="entry-thumb" src="{image}" alt="">' if image else ""
    description = escape(item.get("description") or "")
    tag = escape(item.get("tag") or "")
    tag_html = f'<span class="mini-tag">{tag}</span>' if tag else ""
    return (
        f'<article class="entry-row">{thumb}'
        f'<div class="entry-copy"><div class="entry-title-line"><h4>{title}</h4>{tag_html}</div>'
        f'<p>{description}</p></div></article>'
    )


def section(data):
    kind = data["_block"]
    heading = escape(data.get("heading") or "")
    heading_html = f'<h3 class="block-heading">{heading}</h3>' if heading else ""
    if kind == "text":
        return f'<div class="project-note">{heading_html}<p>{escape(data["body"])}</p></div>'
    if kind not in ("featured", "group"):
        raise ValueError(f"Unknown Projects section: {kind}")
    items = "".join(project(item) for item in data.get("items", []))
    return f'<section class="project-group">{heading_html}<div class="projects-{kind}">{items}</div></section>'


def render_bulletin(bulletin):
    if not isinstance(bulletin, dict):
        return ""
    title = escape((bulletin.get("title") or "").strip())
    message = escape((bulletin.get("message") or "").strip())
    tags = [escape(str(t).strip()) for t in (bulletin.get("tags") or []) if str(t).strip()]
    if not (title or message or tags):
        return ""
    tag_pills = "".join(f'<span class="tag-pill">#{t}</span>' for t in tags)
    tags_html = f'<div class="tag-row" aria-label="Interests">{tag_pills}</div>' if tag_pills else ""
    title_text = title or "bulletin.txt"
    body_html = f"<p>{message}</p>" if message else ""
    return (
        '<section class="window bulletin-window" aria-labelledby="bulletin-heading">'
        '<div class="window-bar">'
        f'<span class="window-title" id="bulletin-heading"><span class="px-dot" aria-hidden="true"></span>{title_text}</span>'
        '<span class="window-controls" aria-hidden="true"><span>_</span><span>&#9633;</span><span>&times;</span></span>'
        '</div>'
        f'<div class="window-body bulletin-body">{body_html}{tags_html}</div>'
        '</section>'
    )


def render_contact_box(links):
    items = []
    for link in links or []:
        label = escape((link.get("label") or "").strip())
        url = safe_url(link.get("url"))
        if not (label and url):
            continue
        icon_name = (link.get("icon") or "link").strip().lower()
        icon = CONTACT_ICONS.get(icon_name, CONTACT_ICONS["link"])
        items.append(f'<li><a href="{url}"{external_attrs(url)}>{icon}<span>{label}</span></a></li>')
    if not items:
        return ""
    return (
        '<section class="window sidebar-window" aria-labelledby="contact-heading">'
        '<div class="window-bar">'
        '<span class="window-title" id="contact-heading">links &amp; nav</span>'
        '<span class="window-controls" aria-hidden="true"><span>_</span><span>&times;</span></span>'
        '</div>'
        f'<ul class="contact-grid">{"".join(items)}</ul>'
        '</section>'
    )


def render_currently_box(entries):
    rows = []
    for entry in entries or []:
        label = escape((entry.get("label") or "").strip())
        value = escape((entry.get("value") or "").strip())
        if not (label and value):
            continue
        rows.append(f'<div class="currently-row"><dt>{label}</dt><dd>{value}</dd></div>')
    if not rows:
        return ""
    return (
        '<section class="window sidebar-window" aria-labelledby="currently-heading">'
        '<div class="window-bar">'
        '<span class="window-title" id="currently-heading">currently.log</span>'
        '<span class="window-controls" aria-hidden="true"><span>_</span><span>&times;</span></span>'
        '</div>'
        f'<dl class="currently-list">{"".join(rows)}</dl>'
        '</section>'
    )


def render_badges_box(badges):
    items = []
    for badge in badges or []:
        image = safe_url(badge.get("image"))
        url = safe_url(badge.get("url"))
        label = escape((badge.get("label") or "").strip())
        sub = escape((badge.get("sub") or "").strip())
        style = (badge.get("style") or "cyber").strip().lower()
        if style not in BADGE_STYLES:
            style = "cyber"
        if image:
            inner = f'<img class="badge-img" src="{image}" alt="{label or "88x31 badge"}" width="88" height="31">'
            cls = "pixel-badge is-image"
        elif label:
            sub_html = f'<span class="badge-sub">{sub}</span>' if sub else ""
            inner = f'<span class="badge-main">{label}</span>{sub_html}'
            cls = f"pixel-badge badge-{style}"
        else:
            continue
        if url:
            items.append(f'<a class="{cls}" href="{url}"{external_attrs(url)}>{inner}</a>')
        else:
            items.append(f'<span class="{cls}">{inner}</span>')
    if not items:
        return ""
    return (
        '<section class="window stamps-window" aria-labelledby="badges-heading">'
        '<div class="window-bar">'
        '<span class="window-title" id="badges-heading"><span class="px-dot" aria-hidden="true"></span>88x31 stamps</span>'
        '<span class="window-controls" aria-hidden="true"><span>_</span><span>&#9633;</span><span>&times;</span></span>'
        '</div>'
        f'<div class="badge-wall">{"".join(items)}</div>'
        '</section>'
    )


def read_post(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        raise ValueError(f"{path}: missing front matter")
    normalized = text.replace("\r\n", "\n")
    header, body = normalized[4:].split("\n---\n", 1)
    post = yaml.safe_load(header)
    slug = path.stem
    reserved_ids = set(re.findall(r' id="([^"]+)"', (ROOT / "template.html").read_text(encoding="utf-8")))
    if not re.fullmatch(r"[\w-]+", slug) or slug in reserved_ids:
        raise ValueError(f"{path}: choose a unique lowercase, hyphenated filename")
    post["slug"] = slug
    post["day"] = date.fromisoformat(str(post["date"])[:10])
    post["html"] = markdown.markdown(body, extensions=["fenced_code", "tables", "sane_lists"])
    # Keep CMS media links usable in local index.html previews as well as on Pages.
    post["html"] = re.sub(r'(src|href)="/media/', r'\1="media/', post["html"])
    return post


def journal(posts, journal_label):
    rows, articles = [], []
    for post in posts:
        slug, day = post["slug"], post["day"]
        title = escape(post["title"])
        category = escape(post["category"]) if post.get("category") else ""
        meta = f'<p class="entry-meta"><time datetime="{day}">{day:%Y-%m-%d}</time>'
        if category:
            meta += f' <span class="mini-tag">{category}</span>'
        meta += "</p>"
        image = safe_url(post.get("thumbnail"))
        thumb = f'<img class="entry-thumb" src="{image}" alt="">' if image else ""
        rows.append(
            f'<article class="entry-row">{thumb}<div class="entry-copy">'
            f'<h3><a href="#{slug}">{title}</a></h3>'
            f'{meta}<p>{escape(post.get("summary") or "")}</p></div></article>'
        )
        articles.append(
            f'<article class="preview-view window post-window" id="{slug}" tabindex="-1" aria-labelledby="heading.{slug}">'
            '<div class="window-bar">'
            f'<span class="window-title"><span class="px-dot" aria-hidden="true"></span>posts/{slug}.md</span>'
            '<span class="window-controls" aria-hidden="true"><span>_</span><span>&#9633;</span><span>&times;</span></span>'
            '</div>'
            '<div class="window-body">'
            f'<p class="post-back"><a href="#journal">&laquo; Back to {journal_label}</a></p>'
            f'<div class="post-body"><h2 id="heading.{slug}">{title}</h2>{meta}{post["html"]}</div>'
            '</div></article>'
        )
    archive = []
    for month, entries in groupby(posts, key=lambda post: post["day"].strftime("%B %Y")):
        links = [
            f'<li><time datetime="{p["day"]}">{p["day"]:%d}</time> '
            f'<a href="#{p["slug"]}">{escape(p.get("short_title") or p["title"])}</a></li>'
            for p in entries
        ]
        archive.append(f'<h3>{month}</h3><ul>{"".join(links)}</ul>')
    return dict(journal_rows="\n".join(rows), articles="\n".join(articles), archive_rows="\n".join(archive))


def build():
    homepage = ROOT / "index.html"
    settings = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
    complex_keys = {"footer_links", "bulletin", "contact_links", "currently", "badges"}
    fields = {k: escape(str(v or "")) for k, v in settings.items() if k not in complex_keys}

    # Defaults for theme hue and backdrop pattern
    try:
        hue = int(settings.get("theme_hue", 194)) % 360
    except (TypeError, ValueError):
        hue = 194
    backdrop = str(settings.get("backdrop", "grid")).strip().lower()
    if backdrop not in BACKDROPS:
        backdrop = "grid"
    fields["theme_hue"] = str(hue)
    fields["backdrop"] = backdrop

    avatar = safe_url(settings.get("avatar"))
    fields["avatar_image"] = f'<img src="{avatar}" alt="">' if avatar else ""

    status_text = fields.get("status", "").strip()
    fields["status_badge"] = (
        f'<span class="status-pill"><span class="status-led" aria-hidden="true"></span>{status_text}</span>'
        if status_text
        else ""
    )
    mood_text = fields.get("mood", "").strip()
    fields["mood_line"] = (
        f'<p class="mood-line"><span class="meta-key">mood</span> <span>{mood_text}</span></p>'
        if mood_text
        else ""
    )
    handle_text = fields.get("handle", "").strip()
    fields["handle_line"] = f'<span class="profile-handle">{handle_text}</span>' if handle_text else ""

    fields["bulletin_widget"] = render_bulletin(settings.get("bulletin"))
    fields["contact_widget"] = render_contact_box(settings.get("contact_links"))
    fields["currently_widget"] = render_currently_box(settings.get("currently"))
    fields["badges_widget"] = render_badges_box(settings.get("badges"))

    fields["footer_nav"] = " &middot; ".join(
        f'<a href="{safe_url(link["url"])}"{external_attrs(safe_url(link["url"]))}>{escape(link["label"])}</a>'
        for link in settings.get("footer_links", [])
        if link.get("label") and link.get("url")
    )

    posts = sorted(
        (read_post(p) for p in (ROOT / "posts").glob("*.md")),
        key=lambda p: (p["day"], p["slug"]),
        reverse=True,
    )
    fields.update(journal(posts, fields["journal_label"]))
    fields["post_count"] = f'{len(posts)} {"entry" if len(posts) == 1 else "entries"}'

    views = ["journal", "projects", *(p["slug"] for p in posts)]
    fields["skip_links"] = "\n".join(f'<a class="skip-link" href="#{v}">Skip to content</a>' for v in views)
    fields["skip_styles"] = "\n".join(
        f'body:has([id="{v}"]:target) .skip-link[href="#{v}"] {{ display: block; }}' for v in views
    )

    sections = json.loads((ROOT / "projects.json").read_text(encoding="utf-8")).get("sections", [])
    fields["project_sections"] = "\n".join(map(section, sections)) or (
        '<div class="empty-panel">'
        '<p class="empty-title">// project bay empty</p>'
        '<p>Add featured grids, lists, or notes in <code>projects.json</code> or via Pages CMS.</p>'
        '</div>'
    )

    fields["archive_hidden"] = "" if posts else "hidden"
    fields["archive_link"] = f'<a class="jump-link" href="#archive">{fields["archive_label"]}</a>' if posts else ""
    if not posts:
        fields["journal_rows"] = (
            '<div class="empty-panel">'
            '<p class="empty-title">// no journal logs yet</p>'
            '<p>Drop a Markdown file into <code>posts/</code> or publish from Pages CMS to log your first entry.</p>'
            '</div>'
        )
        fields["archive_rows"] = ""

    html = Template((ROOT / "template.html").read_text(encoding="utf-8")).substitute(fields)
    html = "\n".join(line if line.strip() else "" for line in html.splitlines()) + "\n"

    output = ROOT / "dist"
    if output.exists():
        rmtree(output)
    output.mkdir(exist_ok=True)
    for folder in ("assets", "media"):
        copytree(ROOT / folder, output / folder, dirs_exist_ok=True)
    (output / "index.html").write_text(html, encoding="utf-8")
    homepage.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
