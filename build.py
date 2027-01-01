#!/usr/bin/env python3
"""袁民成的笔记 —— 极简静态站生成器（零依赖）
用法： python3 build.py
输入： content/posts/*.md, content/pages/*.md, site.json, static/style.css
输出： public/
"""
import json
import html
import re
import shutil
from datetime import date, timedelta
from pathlib import Path

SITE = Path(__file__).resolve().parent
OUT = SITE / "public"
TODAY = date.today()

TYPE_COLOR = {
    "方法论": "#2E5A78",
    "工具": "#8A5A2B",
    "田野": "#3E6B52",
    "复盘": "#5E4E8A",
    "随笔": "#8A4B3F",
}
DEFAULT_COLOR = "#2E5A78"


# ---------- 工具函数 ----------

def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def parse_front_matter(path: Path):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    meta, body_start = {}, 0
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            line = lines[i]
            if line.strip() == "---":
                body_start = i + 1
                break
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            k, v = k.strip(), v.strip()
            if v.startswith("[") and v.endswith("]"):
                inner = v[1:-1].strip()
                meta[k] = [x.strip().strip("'\"") for x in inner.split(",") if x.strip()] if inner else []
            elif v.lower() in ("true", "false"):
                meta[k] = v.lower() == "true"
            else:
                meta[k] = v.strip("'\"")
    body = "\n".join(lines[body_start:]).strip()
    return meta, body


def inline_md(text: str) -> str:
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    t = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', t)
    return t


def md_to_html(md: str) -> str:
    out, para, ul, ol, quote = [], [], [], [], []

    def flush():
        nonlocal para, ul, ol, quote
        if para:
            out.append("<p>" + inline_md(" ".join(para)) + "</p>")
            para = []
        if ul:
            out.append("<ul>" + "".join("<li>" + inline_md(x) + "</li>" for x in ul) + "</ul>")
            ul = []
        if ol:
            out.append("<ol>" + "".join("<li>" + inline_md(x) + "</li>" for x in ol) + "</ol>")
            ol = []
        if quote:
            out.append("<blockquote>" + "<br>".join(inline_md(x) for x in quote) + "</blockquote>")
            quote = []

    for raw in md.splitlines():
        line = raw.rstrip()
        s = line.strip()
        if not s:
            flush()
            continue
        if s.startswith("## "):
            flush()
            out.append("<h2>" + inline_md(s[3:]) + "</h2>")
        elif s.startswith("### "):
            flush()
            out.append("<h3>" + inline_md(s[4:]) + "</h3>")
        elif s.startswith("> "):
            quote.append(s[2:])
        elif s.startswith("- "):
            if para or ol or quote:
                flush()
            ul.append(s[2:])
        elif re.match(r"^\d+\.\s", s):
            if para or ul or quote:
                flush()
            ol.append(re.sub(r"^\d+\.\s", "", s))
        else:
            if ul or ol or quote:
                flush()
            para.append(s)
    flush()
    return "\n".join(out)


def _char_w(ch: str) -> float:
    if ch == " ":
        return 0.32
    if ord(ch) < 128:
        return 0.58
    return 1.0


def _units(text: str) -> float:
    return sum(_char_w(c) for c in text)


def wrap_title(text: str, budget: float = 12.6, max_lines: int = 3):
    """按宽度估算折行，尽量在标点后断行，行首不放标点。"""
    parts = re.split(r"(?<=[，。：；、？！])", text)
    parts = [p for p in parts if p]
    lines, cur = [], ""
    for part in parts:
        if cur and _units(cur + part) > budget:
            lines.append(cur)
            cur = ""
        while _units(part) > budget:
            seg = ""
            for ch in part:
                if _units(seg + ch) > budget:
                    break
                seg += ch
            if not seg:
                seg = part[0]
            lines.append(seg)
            part = part[len(seg):]
        cur += part
    if cur:
        lines.append(cur)
    lines = [l.lstrip(" ，。：；、？！") for l in lines if l.strip()]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip("，。：；、") + "…"
    return lines


def cover_svg(post) -> str:
    color = TYPE_COLOR.get(post["type"], DEFAULT_COLOR)
    lines = wrap_title(post["title"])
    line_h, start_y = 62, 196
    tspans = "".join(
        f'<text x="56" y="{start_y + i * line_h}" font-size="46" font-weight="500" fill="#1D1C19">{esc(line)}</text>'
        for i, line in enumerate(lines)
    )
    d = post["date"]
    date_txt = f"{d.year} · {d.month:02d}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 450" width="800" height="450">
  <rect width="800" height="450" fill="#F7F3EA"/>
  <rect x="0" y="0" width="800" height="6" fill="{color}"/>
  <rect x="56" y="62" width="10" height="10" fill="{color}"/>
  <text x="78" y="73" font-family="PingFang SC, Hiragino Sans GB, Noto Sans SC, sans-serif" font-size="20" fill="{color}">{esc(post["type"])}</text>
  <g font-family="PingFang SC, Hiragino Sans GB, Noto Sans SC, sans-serif">{tspans}</g>
  <line x1="56" y1="372" x2="744" y2="372" stroke="#DCD4C3" stroke-width="1"/>
  <text x="56" y="406" font-family="PingFang SC, Hiragino Sans GB, Noto Sans SC, sans-serif" font-size="18" fill="#6E685C">{date_txt} · 袁民成的笔记</text>
</svg>
'''


def iso_week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())


def fmt_md(d: date) -> str:
    return f"{d.month} 月 {d.day} 日"


# ---------- 数据装载 ----------

def load_posts():
    posts = []
    for p in sorted((SITE / "content" / "posts").glob("*.md")):
        meta, body = parse_front_matter(p)
        if not meta.get("slug"):
            meta["slug"] = p.stem
        meta["date"] = date.fromisoformat(meta["date"])
        meta["updated"] = date.fromisoformat(meta["updated"]) if meta.get("updated") else meta["date"]
        meta["draft"] = bool(meta.get("draft", False))
        meta.setdefault("version", "v1.0")
        meta.setdefault("status", "新发")
        meta.setdefault("type", "随笔")
        meta.setdefault("tags", [])
        meta.setdefault("summary", "")
        meta["body"] = body
        meta["_file"] = p
        posts.append(meta)
    posts.sort(key=lambda x: x["date"], reverse=True)
    return posts


def load_page(slug):
    p = SITE / "content" / "pages" / f"{slug}.md"
    if not p.exists():
        return None
    meta, body = parse_front_matter(p)
    meta["body"] = body
    return meta


# ---------- 页面组件 ----------

def head(title: str, desc: str, prefix: str = "") -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="stylesheet" href="{prefix}style.css">
</head>
<body>
"""


def header(cfg, active: str, prefix: str = "") -> str:
    links = "".join(
        f'<a href="{prefix}{esc(n["href"])}" class="{"on" if n["label"] == active else ""}">{esc(n["label"])}</a>'
        for n in cfg.get("nav", [])
    )
    return f"""<header class="site"><div class="wrap">
  <a class="brand" href="{prefix}index.html">{esc(cfg["name"])}</a>
  <nav class="top">{links}</nav>
</div></header>
"""


def footer(cfg, prefix: str = "") -> str:
    links = " · ".join(f'<a href="{esc(x["href"])}">{esc(x["label"])}</a>' for x in cfg.get("links", []))
    return f"""<footer class="site"><div class="wrap">
  <span>© 2027 {esc(cfg["owner"])}</span>
  <span>{links}</span>
</div></footer>
</body>
</html>
"""


def week_cells(posts):
    cur = iso_week_start(TODAY)
    weeks = [cur - timedelta(weeks=i) for i in range(51, -1, -1)]
    filled, scheduled = set(), set()
    for p in posts:
        dates = {p["date"], p["updated"]}
        for c in p.get("changelog", []) or []:
            m = re.match(r"(\d{4}-\d{2}-\d{2})", str(c))
            if m:
                dates.add(date.fromisoformat(m.group(1)))
        for d in dates:
            wk = iso_week_start(d)
            if p["draft"]:
                scheduled.add(wk)
            else:
                filled.add(wk)
    cells = []
    last = cur
    for w in scheduled:
        if w > last:
            last = w
    weeks = [cur - timedelta(weeks=i) for i in range(51, -1, -1)]
    while weeks[-1] < last:
        weeks.append(weeks[-1] + timedelta(weeks=1))
    for w in weeks:
        cls = "f" if w in filled else ("p" if w in scheduled else "")
        dow = w.strftime("%m/%d")
        cells.append(f'<i class="{cls}" title="{w.year} 年 {w.month} 月 {w.day} 日当周（{dow}）"></i>')
    streak = 0
    for w in reversed([x for x in weeks if x in filled] or []):
        if (cur - w).days // 7 == streak:
            streak += 1
        else:
            break
    return "".join(cells), streak


def card(post, prefix=""):
    state = "排期" if post["draft"] else post["status"]
    custom = post.get("cover") not in ("auto", "", None)
    src = f'{prefix}{post["cover"]}' if custom else f'{prefix}covers/{esc(post["slug"])}.svg'
    pill = f'<span class="tag">{esc(post["type"])}</span>' if custom else ""
    return f"""<a class="card" data-type="{esc(post["type"])}" href="{prefix}posts/{esc(post["slug"])}.html">
  <img class="cover" src="{esc(src)}" alt="{esc(post.get("cover_alt") or post["title"])}">
  <div class="body">
    {pill}
    <h3>{esc(post["title"])}</h3>
    <p class="sum">{esc(post["summary"])}</p>
    <div class="meta"><span>{fmt_md(post["date"])}</span><span class="state">{esc(state)}{"" if post["draft"] else " · " + esc(post["version"])}</span></div>
  </div>
</a>"""


# ---------- 各页构建 ----------

def build_home(cfg, posts):
    published = [p for p in posts if not p["draft"]]
    grid, streak = week_cells(posts)
    stats = [
        ("连续更新", f"{streak} 周" if streak else "—"),
        ("公开作品", f"{len(published)} 篇"),
        ("工具", f'{len([p for p in published if p["type"] == "工具"])} 个'),
        ("最近更新", fmt_md(max(p["date"] for p in published)) if published else "—"),
    ]
    stats_html = "".join(
        f'<div class="stat"><div class="k">{k}</div><div class="v">{v}</div></div>' for k, v in stats
    )
    types = []
    for p in posts:
        if p["type"] not in types:
            types.append(p["type"])
    filters = '<button class="filter on" data-f="all">全部</button>' + "".join(
        f'<button class="filter" data-f="{esc(t)}">{esc(t)}</button>' for t in types
    )
    filters_html = f'<button class="filter on" data-f="all">全部</button>' + "".join(
        f'<button class="filter" data-f="{esc(t)}">{esc(t)}</button>' for t in types
    )
    year = date.today().year
    year_n = len([p for p in published if p["date"].year == year])
    bar_items = [{"label": f"{year} 年 · 周更", "value": year_n, "total": 52, "display": f"已发 {year_n} / 52"}]
    bar_items += cfg.get("progress", [])
    bars = "".join(
        f'<div class="bar"><div class="row"><span>{esc(b["label"])}</span><span>{esc(b.get("display", ""))}</span></div>'
        f'<div class="track"><span style="width:{min(100, b["value"] / b["total"] * 100):.0f}%"></span></div></div>'
        for b in bar_items
    )
    cards = "".join(card(p) for p in posts)
    count_note = f'{len(posts)} 篇 · 公开 {len(published)}'
    works_body = (
        f'<div class="filters">{filters_html}</div>\n    <div class="cards">{cards}</div>'
        if posts
        else '<p class="empty">第一篇正在写，写好后发布在这里。</p>'
    )
    js = """<script>
document.querySelectorAll('.filter').forEach(function(b){b.addEventListener('click',function(){
  document.querySelectorAll('.filter').forEach(function(x){x.classList.remove('on')});
  b.classList.add('on');
  var f=b.dataset.f;
  document.querySelectorAll('.card').forEach(function(c){c.style.display=(f==='all'||c.dataset.type===f)?'':'none'});
});});
</script>"""
    return head(cfg["name"] + " · " + cfg["tagline"], cfg["tagline"]) + header(cfg, "笔记") + f"""
<main class="wrap">
  <section class="hero">
    <h1>{esc(cfg["tagline"])}</h1>
    <p class="sub">{esc(cfg["sub"])}</p>
    <div class="rule"></div>
  </section>
  <section class="stats">{stats_html}</section>
  <section id="works">
    <div class="section-head"><h2>作品</h2><span class="count">{esc(count_note)}</span></div>
    {works_body}
  </section>
  <section class="rhythm">
    <div class="section-head"><h2>更新节奏</h2><span class="count">近一年</span></div>
    <div class="weekgrid">{grid}</div>
    <div class="legend">每格＝一周。实心为已发布，空心为排期，空白为未写。</div>
    <div class="bars">{bars}</div>
  </section>
</main>
{footer(cfg)}""" + js


def build_notes(cfg, posts):
    items = "".join(
        f'<a class="item" href="posts/{esc(p["slug"])}.html"><span class="d">{p["date"].strftime("%Y-%m-%d")}</span>'
        f'<span class="t">{esc(p["title"])}</span><span class="ty">{esc(p["type"])}{" · 排期" if p["draft"] else ""}</span></a>'
        for p in posts
    )
    return head("笔记 · " + cfg["name"], cfg["tagline"]) + header(cfg, "笔记") + f"""
<main class="wrap">
  <section class="hero" style="padding-bottom:8px"><h1>笔记</h1></section>
  <section class="list"><div class="year">2027</div>{items}</section>
</main>
{footer(cfg)}"""


def build_about(cfg, page):
    if not page:
        return ""
    return head("关于 · " + cfg["name"], cfg["tagline"]) + header(cfg, "关于") + f"""
<main class="wrap">
  <section class="hero" style="padding-bottom:0"><h1>关于</h1></section>
  <section class="prose">
    {md_to_html(page["body"])}
  </section>
</main>
{footer(cfg)}"""


def build_post(cfg, post):
    meta_line = f'{fmt_md(post["date"])} · {post["type"]} · {post["version"]}'
    if post["draft"]:
        meta_line += " · 草稿，排期上线"
    custom = post.get("cover") not in ("auto", "", None)
    cover_src = f'../{post["cover"]}' if custom else f'../covers/{post["slug"]}.svg'
    body = md_to_html(post["body"])
    body = body.replace("<p>【", '<p class="todo">【').replace("】</p>", "】</p>")
    return head(post["title"] + " · " + cfg["name"], post["summary"], "../") + header(cfg, "笔记", "../") + f"""
<main class="wrap">
  <article class="post">
    <div class="kicker">{esc(post["type"]).upper()}</div>
    <h1>{esc(post["title"])}</h1>
    <div class="meta">{esc(meta_line)}</div>
    <img class="cover" src="{esc(cover_src)}" alt="{esc(post.get("cover_alt") or post["title"])}">
    {body}
  </article>
</main>
{footer(cfg, "../")}"""


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    cfg = json.loads((SITE / "site.json").read_text(encoding="utf-8"))
    posts = load_posts()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()

    shutil.copyfile(SITE / "static" / "style.css", OUT / "style.css")
    if (SITE / "static" / "media").exists():
        shutil.copytree(SITE / "static" / "media", OUT / "media")

    write(OUT / "index.html", build_home(cfg, posts))
    write(OUT / "notes.html", build_notes(cfg, posts))
    about = load_page("about")
    if about:
        write(OUT / "about.html", build_about(cfg, about))
    for p in posts:
        write(OUT / "covers" / f'{p["slug"]}.svg', cover_svg(p))
        write(OUT / "posts" / f'{p["slug"]}.html', build_post(cfg, p))

    base = cfg.get("url", "https://dean266.github.io").rstrip("/")
    write(OUT / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")
    urls = ["", "notes.html", "about.html"] + [f'posts/{p["slug"]}.html' for p in posts]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for u in urls:
        sitemap += f"  <url><loc>{base}/{u}</loc></url>\n"
    sitemap += "</urlset>\n"
    write(OUT / "sitemap.xml", sitemap)

    lines = [f'# {cfg["name"]}', f'# {cfg["tagline"]}', ""]
    for p in posts:
        lines.append(f'- {p["title"]} | {p["type"]} | {p["date"].isoformat()} | posts/{p["slug"]}.html')
    write(OUT / "llms.txt", "\n".join(lines) + "\n")

    print(f"built: {len(posts)} posts -> {OUT}")
    for p in posts:
        print("  ", p["date"], p["draft"] and "[draft]" or "[pub]  ", p["title"])


if __name__ == "__main__":
    main()
