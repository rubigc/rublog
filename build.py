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
    tags_html = f'<div class="tag-row" aria-label="Tags">{tag_pills}</div>' if tag_pills else ""
    title_text = title or "about"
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
        '<span class="window-title" id="contact-heading">links</span>'
        '<span class="window-controls" aria-hidden="true"><span>_</span><span>&times;</span></span>'
        '</div>'
        f'<ul class="contact-grid">{"".join(items)}</ul>'
        '</section>'
    )


def render_github_widget(username, limit):
    user = (username or "").strip()
    if not user or not re.fullmatch(r"[A-Za-z0-9-]+", user):
        return ""
    try:
        count = max(1, min(8, int(limit or 4)))
    except (TypeError, ValueError):
        count = 4
    safe_user = escape(user, quote=True)
    return (
        f'<section class="window sidebar-window github-window" data-github-user="{safe_user}" data-github-limit="{count}" aria-labelledby="currently-heading">'
        '<div class="window-bar">'
        '<span class="window-title" id="currently-heading">currently</span>'
        '<span class="window-controls" aria-hidden="true"><span>_</span><span>&times;</span></span>'
        '</div>'
        '<div class="window-body github-body">'
        f'<div class="github-feed" aria-live="polite"><p class="github-state">loading github activity&hellip;</p></div>'
        f'<p class="github-more"><a href="https://github.com/{safe_user}" target="_blank" rel="noopener noreferrer">github.com/{safe_user} &raquo;</a></p>'
        '</div>'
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
    complex_keys = {"footer_links", "bulletin", "contact_links"}
    fields = {k: escape(str(v or "")) for k, v in settings.items() if k not in complex_keys}

    # Defaults for theme hue and backdrop pattern
    try:
        hue = int(settings.get("theme_hue", 274)) % 360
    except (TypeError, ValueError):
        hue = 274
    backdrop = str(settings.get("backdrop", "grid")).strip().lower()
    if backdrop not in BACKDROPS:
        backdrop = "grid"
    fields["theme_hue"] = str(hue)
    fields["backdrop"] = backdrop

    avatar = safe_url(settings.get("avatar"))
    github_user = (settings.get("github") or "").strip()
    if not avatar and github_user and re.fullmatch(r"[A-Za-z0-9-]+", github_user):
        avatar = f"https://avatars.githubusercontent.com/{escape(github_user, quote=True)}?s=460"
    if avatar:
        cors = ' crossorigin="anonymous"' if avatar.startswith(("http://", "https://")) else ""
        fields["avatar_image"] = f'<img src="{avatar}" alt=""{cors}>'
    else:
        fields["avatar_image"] = ""

    tagline_text = fields.get("tagline", "").strip()
    fields["tagline_html"] = f'<p class="tagline">{tagline_text}</p>' if tagline_text else ""

    handle_text = fields.get("handle", "").strip()
    fields["handle_line"] = f'<span class="profile-handle">{handle_text}</span>' if handle_text else ""

    bio_text = fields.get("bio", "").strip()
    fields["bio_html"] = f'<p class="profile-bio">{bio_text}</p>' if bio_text else ""

    discord_text = fields.get("discord", "").strip()
    fields["discord_html"] = (
        '<p class="discord-contact">'
        '<svg width="17" height="14" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">'
        '<path d="M20.3 4.4a19 19 0 0 0-4.6-1.5l-.6 1.2a18 18 0 0 0-6.2 0l-.6-1.2a19 19 0 0 0-4.6 1.5C.9 8.6.1 12.7.5 16.8a19 19 0 0 0 5.6 2.9l1.2-1.9-1.8-.9.4-.3a14 14 0 0 0 12.2 0l.4.3-1.8.9 1.2 1.9a19 19 0 0 0 5.6-2.9c.5-4.8-.8-8.8-3.2-12.4ZM8.3 14.9c-1.1 0-1.9-1-1.9-2.2s.8-2.2 1.9-2.2 2 1 2 2.2-.9 2.2-2 2.2Zm7.4 0c-1.1 0-2-1-2-2.2s.9-2.2 2-2.2 1.9 1 1.9 2.2-.8 2.2-1.9 2.2Z"/>'
        '</svg>'
        f'<span>Discord <strong>{discord_text}</strong></span>'
        '</p>'
        if discord_text
        else ""
    )

    fields["bulletin_widget"] = render_bulletin(settings.get("bulletin"))
    fields["contact_widget"] = render_contact_box(settings.get("contact_links"))
    fields["github_widget"] = render_github_widget(settings.get("github"), settings.get("github_limit", 4))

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

    views = ["journal", "projects", *(p["slug"] for p in posts)]
    fields["skip_links"] = "\n".join(f'<a class="skip-link" href="#{v}">Skip to content</a>' for v in views)
    fields["skip_styles"] = "\n".join(
        f'body:has([id="{v}"]:target) .skip-link[href="#{v}"] {{ display: block; }}' for v in views
    )

    sections = json.loads((ROOT / "projects.json").read_text(encoding="utf-8")).get("sections", [])
    fields["project_sections"] = "\n".join(map(section, sections)) or '<p class="empty-note">No projects yet.</p>'

    fields["archive_hidden"] = "" if posts else "hidden"
    fields["archive_link"] = f'<a class="jump-link" href="#archive">{fields["archive_label"]}</a>' if posts else ""
    if not posts:
        fields["journal_rows"] = '<p class="empty-note">No entries yet.</p>'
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
