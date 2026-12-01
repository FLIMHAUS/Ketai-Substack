"""Fetch the latest posts from the Substack / Medium writers in config.json
and write a small data/feed.json with titles, short previews and links.

Only short previews are stored (never full articles), so the public site
just points readers to the original post.
"""
import html
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config.json")
OUT = os.path.join(ROOT, "data", "feed.json")
UA = "PersonalReader/1.0 (+https://github.com)"
NS = {
    "content": "http://purl.org/rss/1.0/modules/content/",
    "dc": "http://purl.org/dc/elements/1.1/",
    "media": "http://search.yahoo.com/mrss/",
}


def feed_url(src):
    """Turn whatever the user typed into an RSS URL."""
    u = (src.get("url") or "").strip()
    if not u:
        return None
    if u.startswith("@"):
        return "https://medium.com/feed/" + u
    if not u.startswith("http"):
        u = "https://" + u
    u = u.rstrip("/")
    if "medium.com" in u:
        if "/feed/" in u:
            return u
        m = re.search(r"medium\.com/(@[^/?#]+)", u)
        if m:
            return "https://medium.com/feed/" + m.group(1)
        m = re.match(r"https?://([^.]+)\.medium\.com", u)
        if m:
            return "https://medium.com/feed/@" + m.group(1)
        return u
    if u.endswith("/feed") or "/feed/" in u:
        return u
    m = re.match(r"(https?://[^/]+)", u)
    return (m.group(1) if m else u) + "/feed"


def platform_of(url):
    return "Medium" if "medium.com" in url else "Substack"


def text_of(node):
    return (node.text or "").strip() if node is not None else ""


def clean_text(raw, limit):
    raw = re.sub(r"(?is)<(script|style|figure|figcaption).*?</\1>", " ", raw or "")
    txt = html.unescape(re.sub(r"<[^>]+>", " ", raw))
    txt = re.sub(r"\s+", " ", txt).strip()
    if len(txt) > limit:
        txt = txt[:limit].rsplit(" ", 1)[0].rstrip(",.;:") + "…"
    return txt


def first_image(item, raw):
    enc = item.find("enclosure")
    if enc is not None and (enc.get("type") or "").startswith("image"):
        return enc.get("url")
    for tag in ("media:content", "media:thumbnail"):
        mc = item.find(tag, NS)
        if mc is not None and mc.get("url"):
            return mc.get("url")
    m = re.search(r'<img[^>]+src="([^"]+)"', raw or "")
    return html.unescape(m.group(1)) if m else None


def parse_date(s):
    try:
        d = parsedate_to_datetime(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc).isoformat()
    except Exception:
        return None


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/xml, text/xml"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()


def read_feed(src, cfg, private=False):
    url = feed_url(src)
    data = fetch(url)
    root = ET.fromstring(data)
    ch = root.find("channel")
    if ch is None:
        raise ValueError("not an RSS feed")
    writer_name = src.get("name") or text_of(ch.find("title")) or url
    writer_name = re.sub(r"^Stories by (.+?) on Medium$", r"\1", writer_name)
    img = ch.find("image/url")
    writer = {
        "id": url,
        "name": writer_name,
        "platform": platform_of(url),
        "site": text_of(ch.find("link")),
        "avatar": text_of(img) or None,
    }
    posts = []
    for item in ch.findall("item")[: max(1, int(cfg.get("postsPerWriter", 1)))]:
        raw = text_of(item.find("content:encoded", NS)) or text_of(item.find("description"))
        desc = text_of(item.find("description"))
        # Substack's <description> is the subtitle; fall back to the body start
        excerpt = clean_text(desc if desc and len(desc) < 400 else raw, int(cfg.get("excerptLength", 220)))
        link = text_of(item.find("link"))
        if private:
            link = re.sub(r"\?.*$", "", link)  # never publish private tokens
        posts.append({
            "writer": url,
            "title": html.unescape(text_of(item.find("title"))),
            "link": link,
            "date": parse_date(text_of(item.find("pubDate"))),
            "author": text_of(item.find("dc:creator", NS)) or writer_name,
            "excerpt": excerpt,
            "image": first_image(item, raw) if cfg.get("showImages", True) else None,
        })
    if private:
        writer["id"] = writer["site"] or writer_name
        for p in posts:
            p["writer"] = writer["id"]
    return writer, posts


def main():
    with open(CONFIG, encoding="utf-8") as f:
        cfg = json.load(f)
    sources = [dict(s, private=False) for s in cfg.get("sources", [])]
    # Private (paid) Substack feed links live in a GitHub secret, one per line
    for line in (os.environ.get("PRIVATE_FEEDS") or "").splitlines():
        if line.strip():
            sources.append({"url": line.strip(), "private": True})

    writers, posts, errors = [], [], []
    seen = set()
    for src in sources:
        try:
            w, ps = read_feed(src, cfg, private=src["private"])
            if w["id"] in seen:
                continue
            seen.add(w["id"])
            writers.append(w)
            posts.extend(ps)
            print("ok  ", w["name"], len(ps))
        except Exception as e:  # keep going if one feed fails
            label = "a private feed" if src["private"] else (src.get("name") or src.get("url"))
            errors.append({"source": label, "error": str(e)[:160]})
            print("fail", label, e, file=sys.stderr)

    posts.sort(key=lambda p: p["date"] or "", reverse=True)
    out = {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "writers": writers,
        "posts": posts,
        "errors": errors,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"{len(posts)} posts from {len(writers)} writers, {len(errors)} errors")


if __name__ == "__main__":
    main()
