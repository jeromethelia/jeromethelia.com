#!/usr/bin/env python3
"""Builds the site from content/ into _site/.

    python build.py            # build
    python build.py --serve    # build, then serve at http://localhost:8000

Requires: pip install pyyaml jinja2 markdown pillow
"""
import os, re, shutil, sys, json, hashlib
import yaml, markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape
from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(ROOT, "content")
OUT = os.path.join(ROOT, "_site")
SITE = yaml.safe_load(open(os.path.join(ROOT, "site.yml")))
# URL prefix when served from a sub-folder (e.g. username.github.io/repo). Empty on the real domain.
BASE = os.environ.get("BASE_PATH", "").rstrip("/")

THUMB_W = 1200   # grid images
FULL_W = 2400    # lightbox / homepage
CACHE = os.path.join(ROOT, ".imgcache")

env = Environment(loader=FileSystemLoader(os.path.join(ROOT, "templates")),
                  autoescape=select_autoescape(["html"]))


def read_md(path):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", raw, re.S)
    if not m:
        raise SystemExit(f"{path}: missing --- front matter ---")
    return yaml.safe_load(m.group(1)) or {}, m.group(2).strip()


def md_lines(text):
    """Project credits: every line becomes its own paragraph (no blank lines needed)."""
    return "".join(markdown.markdown(l) for l in text.splitlines() if l.strip())


def md_block(text):
    return markdown.markdown(text)


def video_embed(url):
    m = re.search(r"vimeo\.com/(?:video/)?(\d+)", url)
    if m:
        return f"https://player.vimeo.com/video/{m.group(1)}?autoplay=1&dnt=1"
    m = re.search(r"(?:youtu\.be/|youtube\.com/(?:embed/|watch\?v=))([\w-]{11})", url)
    if m:
        return f"https://www.youtube-nocookie.com/embed/{m.group(1)}?autoplay=1&rel=0"
    raise SystemExit(f"Don't know how to embed video: {url}")


def resize(src, dst, width):
    """Resize src to at most `width` px wide JPEG, cached by content hash."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    h = hashlib.sha1(open(src, "rb").read()).hexdigest()[:16]
    cached = os.path.join(CACHE, f"{h}-{width}.jpg")
    if not os.path.exists(cached):
        os.makedirs(CACHE, exist_ok=True)
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        if im.width > width:
            im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        im.save(cached, "JPEG", quality=84, progressive=True)
    shutil.copy(cached, dst)
    with Image.open(cached) as im:
        return im.size


def image(folder, name):
    src = os.path.join(C, "images", folder, name)
    if not os.path.exists(src):
        raise SystemExit(f"Missing image: content/images/{folder}/{name}")
    stem = os.path.splitext(name)[0]
    w, h = resize(src, f"{OUT}/img/{folder}/{stem}-{THUMB_W}.jpg", THUMB_W)
    resize(src, f"{OUT}/img/{folder}/{stem}.jpg", FULL_W)
    return {"thumb": f"{BASE}/img/{folder}/{stem}-{THUMB_W}.jpg", "full": f"{BASE}/img/{folder}/{stem}.jpg",
            "w": w, "h": h}


# Film/TV filter buttons: (key, button label, pattern matched against the first credit line).
# A project can also set `category: <key>` in its front matter to override the type line.
CATEGORIES = [
    ("narrative-feature", "Narrative features", r"narrative feature"),
    ("narrative-short", "Narrative shorts", r"narrative short"),
    ("documentary-feature", "Doc features", r"documentary feature|doc feature"),
    ("documentary-short", "Doc shorts", r"documentary short|doc short"),
    ("documentary-series", "Doc series", r"documentary series|doc series"),
]


def category(meta, body):
    if meta.get("category"):
        if meta["category"] not in [k for k, _, _ in CATEGORIES]:
            raise SystemExit(f"category '{meta['category']}' is not one of {[k for k, _, _ in CATEGORIES]}")
        return meta["category"]
    first = (body.strip().splitlines() or [""])[0].lower()
    return next((k for k, _, pat in CATEGORIES if re.search(pat, first)), None)


def load_project(slug):
    path = os.path.join(C, "projects", f"{slug}.md")
    if not os.path.exists(path):
        raise SystemExit(f"sections.yml lists '{slug}' but content/projects/{slug}.md doesn't exist")
    meta, body = read_md(path)
    media = []
    for m in meta.get("media") or []:
        if isinstance(m, str):
            media.append({"kind": "image", **image(slug, m)})
        else:
            poster = image(slug, m["poster"]) if m.get("poster") else None
            media.append({"kind": "video", "embed": video_embed(m["video"]), "url": m["video"],
                          **(poster or {"thumb": "", "full": "", "w": 16, "h": 9})})
    # Optional `rows: [1, 2, 3]` = how many images sit on each line, instead of the 4-across grid.
    rows, counts = [], meta.get("rows") or []
    if counts:
        if sum(counts) != len(media):
            raise SystemExit(f"{slug}: rows adds up to {sum(counts)} but there are {len(media)} media items")
        rest = iter(media)
        rows = [[next(rest) for _ in range(c)] for c in counts]
    return {"slug": slug, "title": meta["title"], "credits": md_lines(body), "media": media, "rows": rows,
            "category": category(meta, body),
            "description": re.sub(r"\s+", " ", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", body))[:160]}


def home_groups(home):
    """Homepage slideshow: one list of full-size still URLs per project group in home.yml."""
    groups = [[image("home", f)["full"] for f in files] for files in (home.get("groups") or {}).values() if files]
    if not groups:
        raise SystemExit("home.yml: no groups of stills for the slideshow")
    return groups


EXTERNAL_LINK = re.compile(r'<a (?![^>]*\btarget=)([^>]*\bhref="https?://(?!(?:www\.)?jeromethelia\.com)[^"]*"[^>]*)>')


def write(path, html):
    # Links that leave the site open in a new tab, so the site stays open.
    html = EXTERNAL_LINK.sub(r'<a \1 target="_blank" rel="noopener">', html)
    path = os.path.join(OUT, path.strip("/"), "index.html") if not path.endswith(".html") else os.path.join(OUT, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(html)


def main():
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(ROOT, "static"), OUT, dirs_exist_ok=True)

    sections = yaml.safe_load(open(os.path.join(C, "sections.yml")))
    nav = [{"href": f"{BASE}/", "label": "~", "key": "home"}]
    nav += [{"href": f"{BASE}/{k}/", "label": v["title"], "key": k} for k, v in sections.items()]
    nav += [{"href": f"{BASE}/about/", "label": "ABOUT", "key": "about"},
            {"href": f"{BASE}/contact/", "label": "CONTACT", "key": "contact"}]
    # Version stamp on css/js links so browsers fetch the new files after each change.
    ver = hashlib.md5(b"".join(open(os.path.join(ROOT, "static", f), "rb").read()
                               for f in ("css/site.css", "js/site.js"))).hexdigest()[:8]
    g = {"site": SITE, "nav": nav, "base": BASE, "ver": ver}

    listed = set()
    for key, sec in sections.items():
        projects = [load_project(s) for s in sec["projects"]]
        listed.update(sec["projects"])
        filters = []
        if sec.get("filters"):
            used = {p["category"] for p in projects}
            filters = [{"key": k, "label": l, "count": sum(p["category"] == k for p in projects)}
                       for k, l, _ in CATEGORIES if k in used]
            loose = [p["slug"] for p in projects if not p["category"]]
            if loose:
                print(f"note: {key}: no filter category for {', '.join(loose)} (shown under All only)")
        write(f"/{key}/", env.get_template("section.html").render(
            **g, active=key, title=sec["title"], projects=projects, filters=filters))
        for p in projects:
            write(f"/{p['slug']}/", env.get_template("project.html").render(
                **g, active=key, title=p["title"], p=p, section=sec, section_key=key))

    unlisted = [f[:-3] for f in os.listdir(os.path.join(C, "projects"))
                if f.endswith(".md") and f[:-3] not in listed]
    for u in unlisted:
        print(f"note: content/projects/{u}.md isn't listed in sections.yml, so it's not published")

    for page in ("about", "contact"):
        meta, body = read_md(os.path.join(C, "pages", f"{page}.md"))
        img = image(page, meta["image"]) if meta.get("image") else None
        write(f"/{page}/", env.get_template("page.html").render(
            **g, active=page, title=meta["title"], body=md_block(body), image=img))

    home = yaml.safe_load(open(os.path.join(C, "home.yml")))
    groups = home_groups(home)
    write("/", env.get_template("home.html").render(**g, active="home", title=None, groups=groups,
                                                     first=groups[0][0],
                                                     enter=BASE + home.get("enter", "/film-tv/")))

    redirects = yaml.safe_load(open(os.path.join(C, "redirects.yml"))) or {}
    redirects.setdefault("film", "film-tv")
    for old, new in redirects.items():
        write(f"/{old}/", env.get_template("redirect.html").render(to=f"{BASE}/{new}/"))

    write("404.html", env.get_template("404.html").render(**g, active=None, title="Not found"))
    if SITE.get("domain") and not BASE:
        open(os.path.join(OUT, "CNAME"), "w").write(SITE["domain"] + "\n")
    open(os.path.join(OUT, ".nojekyll"), "w").write("")
    n = sum(len(s["projects"]) for s in sections.values())
    print(f"Built {n} projects in {len(sections)} sections -> _site/")


if __name__ == "__main__":
    main()
    if "--serve" in sys.argv:
        import http.server, functools
        h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=OUT)
        print("Serving http://localhost:8000")
        http.server.ThreadingHTTPServer(("", 8000), h).serve_forever()
