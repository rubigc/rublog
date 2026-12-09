"""Build rublog into index.html (local preview) and dist/ (Cloudflare Pages)."""
from datetime import date
from html import escape, unescape
from itertools import groupby
from pathlib import Path
from shutil import copytree, rmtree
from string import Template
from urllib.parse import urlsplit
import hashlib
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


def asset_version(rel_path):
    return hashlib.sha256((ROOT / rel_path).read_bytes()).hexdigest()[:8]


def safe_url(value):
    value = (value or "").strip()
    if not value:
        return ""
    if urlsplit(value).scheme.lower() not in ("", "https", "http") or value.startswith(("//", "\\")):
        raise ValueError(f"Unsupported URL: {value}")
    return escape(value.removeprefix("/"), quote=True)


def external_attrs(url):
    return ' target="_blank" rel="noopener noreferrer"' if url.startswith(("http://", "https://")) else ""


def strip_html(html_text):
    text = re.sub(r"<[^>]+>", " ", html_text)
    return re.sub(r"\s+", " ", unescape(text)).strip()


def parse_markdown_doc(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        raise ValueError(f"{path}: missing front matter")
    normalized = text.replace("\r\n", "\n")
    header, body = normalized[4:].split("\n---\n", 1)
    data = yaml.safe_load(header) or {}
    slug = path.stem
    if not re.fullmatch(r"[\w-]+", slug):
        raise ValueError(f"{path}: choose a lowercase, hyphenated filename")
    html_body = markdown.markdown(body, extensions=["fenced_code", "tables", "sane_lists"])
    # Keep CMS media links usable in local index.html previews as well as on Pages.
    html_body = re.sub(r'(src|href)="/media/', r'\1="media/', html_body)
    return slug, data, html_body


def read_project(path):
    slug, data, html_body = parse_markdown_doc(path)
    data["slug"] = slug
    data["html"] = html_body
    try:
        data["sort_order"] = float(data["order"]) if data.get("order") is not None else 9999.0
    except (TypeError, ValueError):
        data["sort_order"] = 9999.0
    summary = (data.get("summary") or "").strip()
    if not summary:
        plain = strip_html(html_body)
        summary = (plain[:125].rsplit(" ", 1)[0] + "...") if len(plain) > 128 else plain
    data["summary_text"] = summary
    return data


def render_projects(projects):
    if not projects:
        return dict(project_cards='<p class="empty-note">No projects yet.</p>', project_modals="")

    cards, modals = [], []
    for item in projects:
        slug = item["slug"]
        modal_id = f"project-modal-{slug}"
        title = escape(str(item.get("title") or slug))
        tag = escape(str(item.get("tag") or "").strip())
        tag_html = f'<span class="mini-tag">{tag}</span>' if tag else ""
        summary = escape(item["summary_text"])
        image = safe_url(item.get("thumbnail"))
        card_thumb = f'<img class="project-card-thumb" src="{image}" alt="">' if image else ""
        modal_thumb = f'<img class="project-modal-thumb" src="{image}" alt="">' if image else ""

        raw_url = (item.get("url") or "").strip()
        link = safe_url(raw_url)
        link_label = "GitHub" if "github.com" in raw_url.lower() else "Open link"
        ext_link_html = (
            f'<a class="project-ext-link" href="{link}"{external_attrs(link)}>{link_label} &#8599;</a>'
            if link
            else ""
        )

        cards.append(
            f'<button type="button" class="project-card" data-project-dialog="{modal_id}">'
            f'{card_thumb}'
            '<div class="project-card-body">'
            f'<div class="project-card-head"><h3>{title}</h3>{tag_html}</div>'
            f'<p class="project-card-summary">{summary}</p>'
            '<span class="project-card-more">read more &raquo;</span>'
            '</div>'
            '</button>'
        )

        body_content = item["html"].strip() or f"<p>{summary}</p>"
        modals.append(
            f'<dialog class="window project-modal" id="{modal_id}" aria-labelledby="project-title-{slug}">'
            '<div class="window-bar">'
            f'<span class="window-title"><span class="px-dot" aria-hidden="true"></span>projects/{slug}.md</span>'
            '<button type="button" class="window-close" data-close-dialog aria-label="Close window">&times;</button>'
            '</div>'
            '<div class="window-body project-modal-body">'
            '<div class="project-modal-header">'
            f'<div class="project-modal-title-row"><h2 id="project-title-{slug}">{title}</h2>{tag_html}</div>'
            f'{ext_link_html}'
            '</div>'
            f'{modal_thumb}'
            f'<div class="post-body">{body_content}</div>'
            '</div>'
            '</dialog>'
        )

    return dict(
        project_cards=f'<div class="projects-grid">\n{"".join(cards)}\n</div>',
        project_modals="\n".join(modals),
    )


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
    slug, post, html_body = parse_markdown_doc(path)
    reserved_ids = set(re.findall(r' id="([^"]+)"', (ROOT / "template.html").read_text(encoding="utf-8")))
    if slug in reserved_ids:
        raise ValueError(f"{path}: choose a unique filename")
    post["slug"] = slug
    post["day"] = date.fromisoformat(str(post["date"])[:10])
    post["html"] = html_body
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

    projects_dir = ROOT / "projects"
    projects = sorted(
        (read_project(p) for p in projects_dir.glob("*.md")) if projects_dir.exists() else (),
        key=lambda p: (p["sort_order"], str(p.get("title") or "").lower(), p["slug"]),
    )
    fields.update(render_projects(projects))

    views = ["journal", "projects", *(p["slug"] for p in posts)]
    fields["skip_links"] = "\n".join(f'<a class="skip-link" href="#{v}">Skip to content</a>' for v in views)
    fields["skip_styles"] = "\n".join(
        f'body:has([id="{v}"]:target) .skip-link[href="#{v}"] {{ display: block; }}' for v in views
    )

    fields["archive_hidden"] = "" if posts else "hidden"
    fields["archive_link"] = f'<a class="jump-link" href="#archive">{fields["archive_label"]}</a>' if posts else ""
    if not posts:
        fields["journal_rows"] = '<p class="empty-note">No entries yet.</p>'
        fields["archive_rows"] = ""

    fields["v_style"] = asset_version("assets/style.css")
    fields["v_custom"] = asset_version("assets/custom.css")
    fields["v_theme"] = asset_version("assets/theme.js")
    fields["v_github"] = asset_version("assets/github.js")

    html = Template((ROOT / "template.html").read_text(encoding="utf-8")).substitute(fields)
    html = "\n".join(line if line.strip() else "" for line in html.splitlines()) + "\n"

    output = ROOT / "dist"
    if output.exists():
        rmtree(output)
    output.mkdir(exist_ok=True)
    for folder in ("assets", "media"):
        copytree(ROOT / folder, output / folder, dirs_exist_ok=True)
    (output / "_headers").write_text(
        "/\n"
        "  Cache-Control: public, max-age=0, must-revalidate\n"
        "/index.html\n"
        "  Cache-Control: public, max-age=0, must-revalidate\n"
        "/assets/*.css\n"
        "  Cache-Control: public, max-age=0, must-revalidate\n"
        "/assets/*.js\n"
        "  Cache-Control: public, max-age=0, must-revalidate\n",
        encoding="utf-8",
    )
    (output / "index.html").write_text(html, encoding="utf-8")
    homepage.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
