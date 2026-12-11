import os, re, json, html, time, pathlib, requests
from bs4 import BeautifulSoup
CH = "qpwoeirutyalskdjfhf"
owner, repo = os.environ.get("GITHUB_REPOSITORY", "user/repo").split("/")
BASE = f"https://{owner.lower()}.github.io/" + ("" if repo.lower() == f"{owner.lower()}.github.io" else repo + "/")
CATS = {"vehicles": "ماشین|خودرو|car|drift|vehicle|موتور", "weapons": "سلاح|شمشیر|تفنگ|gun|sword|weapon",
        "animals": "حیوان|animal|pet|سگ|گربه", "horror": "ترسناک|وحشت|horror|scary", "furniture": "مبل|furniture|دکور",
        "shaders": "شیدر|shader", "maps": r"مپ|\bmap\b"}

def fetch():
    posts, before = {}, None
    while True:
        r = requests.get(f"https://t.me/s/{CH}", params={"before": before} if before else None, timeout=30)
        r.raise_for_status()
        ids = []
        for m in BeautifulSoup(r.text, "html.parser").select(".tgme_widget_message[data-post]"):
            i = int(m["data-post"].split("/")[-1]); ids.append(i)
            t = m.select_one(".js-message_text")
            links = [a.get("href", "") for a in t.select("a")] if t else []
            if t:
                for br in t.select("br"): br.replace_with("\n")
            ph = m.select_one(".tgme_widget_message_photo_wrap")
            u = re.search(r"url\('(.+?)'\)", ph.get("style", "")) if ph else None
            doc = m.select_one(".tgme_widget_message_document_title")
            rep = m.select_one("a.tgme_widget_message_reply")
            date = m.select_one(".tgme_widget_message_date time")
            posts[i] = dict(text=t.get_text() if t else "", links=links, photo=u.group(1) if u else None,
                            doc=doc.get_text() if doc else None, date=date["datetime"] if date else "",
                            reply=int(rep["href"].split("?")[0].split("/")[-1]) if rep else None)
        if not ids or min(ids) <= 1 or min(ids) == before: return posts
        before = min(ids); time.sleep(1)

def parse(p):
    mods, used, yt = [], set(), ""
    for i in sorted(p, reverse=True):
        x = p[i]; text = x["text"]; photo_id = None
        yt = yt or next((l for l in x["links"] if "youtu" in l), "")
        if i in used: continue
        if x["doc"] and re.search(r"\.(mc\w+|zip)$", x["doc"], re.I):
            near = [x["reply"], i - 1, i - 2]
            photo_id = next((j for j in near if j in p and p[j]["photo"]), None)
            title = re.sub(r"(-\d+)?(\(\d+\))?\.\w+$", "", x["doc"]).replace("_", " ").strip()
            dl = i
        elif x["photo"] and "توضیحات" in text:
            photo_id = i
            n = re.search(r"دانلود\s*:\s*(.+)", text)
            title = n.group(1).strip() if n else text.strip().split("\n")[0]
            dl = next((int(l.split("?")[0].split("/")[-1]) for l in x["links"] if re.search(CH + r"/\d+", l)), i)
            used.add(dl)
        if not photo_id: continue
        used.add(photo_id)
        full = text + "\n" + p[photo_id]["text"]
        src = text if "توضیحات" in text else p[photo_id]["text"]
        d = re.search(r"توضیحات[^=:\n]*[=:]\s*(.*?)(?=🎬|تماشا|$)", src, re.S)
        v = re.search(r"\b(1|2[6-9])\.\d+(\.\d+)?", full)
        desc = " ".join((d.group(1) if d else "").split())
        cat = next((c for c, k in CATS.items() if re.search(k, title + " " + desc, re.I)), "other")
        mods.append(dict(id=dl, title=title, desc=desc, ver=v.group(0) + "+" if v else "", cat=cat,
                         date=x["date"], photo=p[photo_id]["photo"], dl=f"https://t.me/{CH}/{dl}"))
    return sorted({m["id"]: m for m in mods}.values(), key=lambda m: -m["id"]), yt

FA = {"vehicles": "ماشین و وسایل نقلیه", "weapons": "سلاح و شمشیر", "animals": "حیوانات", "horror": "ترسناک",
      "furniture": "مبلمان", "shaders": "شیدر", "maps": "مپ", "other": "متفرقه"}

def category_pages(mods):
    pathlib.Path("cat").mkdir(exist_ok=True)
    urls = []
    for c, fa in FA.items():
        items = [m for m in mods if m["cat"] == c]
        if not items: continue
        url = f"{BASE}cat/{c}.html"; urls.append(url)
        title = f"دانلود مود {fa} ماینکرافت بدراک (Minecraft {c} addons) | Pixel Mods"
        li = "".join(f'<li><a href="../mod/{m["id"]}.html">{html.escape(m["title"])}</a></li>' for m in items)
        pathlib.Path(f"cat/{c}.html").write_text(f'''<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title><meta name="description" content="{len(items)} مود {fa} رایگان برای ماینکرافت بدراک و پاکت ادیشن، با لینک دانلود از تلگرام."><link rel="canonical" href="{url}">
<body style="background:#090b1a;color:#f4f6ff;font:16px/2 Tahoma,sans-serif;max-width:680px;margin:auto;padding:18px">
<style>a{{color:#7fb0ff}}</style><a href="../">Pixel Mods</a><h1>مودهای {fa} ماینکرافت</h1><ul>{li}</ul></html>''', encoding="utf-8")
    return urls

def build(mods, yt):
    for d in ("img", "mod", "data"): pathlib.Path(d).mkdir(exist_ok=True)
    for m in mods:
        f = pathlib.Path(f"img/{m['id']}.jpg")
        url = m.pop("photo")
        if not f.exists():
            r = requests.get(url, timeout=30); r.raise_for_status(); f.write_bytes(r.content)
        m["img"] = str(f)
    e = html.escape
    for m in mods:
        name = e(m["title"]); desc = e(m["desc"]); url = f"{BASE}mod/{m['id']}.html"
        ld = json.dumps({"@context": "https://schema.org", "@type": "CreativeWork", "name": m["title"],
                         "description": m["desc"], "image": BASE + m["img"], "url": url}, ensure_ascii=False).replace("<", "\\u003c")
        rel = "".join(f'<li><a href="{o["id"]}.html">{e(o["title"])}</a></li>' for o in [o for o in mods if o["cat"] == m["cat"] and o != m][:6])
        pathlib.Path(f"mod/{m['id']}.html").write_text(f'''<!doctype html><html lang="fa" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>دانلود مود {name} ماینکرافت بدراک {m["ver"]} برای پاکت ادیشن (MCPE) | Pixel Mods</title><meta name="description" content="{e(("دانلود رایگان مود " + m["title"] + " برای ماینکرافت بدراک و پاکت ادیشن (MCPE). " + m["desc"])[:160])}"><meta name="twitter:card" content="summary_large_image"><link rel="canonical" href="{url}">
<meta property="og:title" content="{name}"><meta property="og:image" content="{BASE}{m["img"]}"><script type="application/ld+json">{ld}</script>
<style>body{{background:#090b1a;color:#f4f6ff;font:16px/1.9 Tahoma,sans-serif;max-width:680px;margin:auto;padding:18px}}a{{color:#7fb0ff}}img{{width:100%;border-radius:22px}}.get{{display:block;text-align:center;color:#fff;text-decoration:none;font-weight:bold;padding:14px;border-radius:99px;background:linear-gradient(135deg,#2f7bff,#8b5cf6)}}</style>
<a href="../" dir="ltr" style="color:#2f7bff;font-weight:bold">Pixel Mods</a><h1 dir="auto">{name}</h1><img src="../{m["img"]}" alt="دانلود مود {name}"><p>رایگان، بدراک <bdi>{m["ver"]}</bdi></p>
<p><a href="../cat/{m["cat"]}.html">مودهای {FA[m["cat"]]}</a></p><a class="get" href="{m["dl"]}">دانلود از تلگرام / Download</a><p>{desc}</p><p lang="en" dir="ltr">Download {name} addon for Minecraft Bedrock / MCPE for free.</p><h2>مودهای مشابه</h2><ul>{rel}</ul></html>''', encoding="utf-8")
    pathlib.Path("data/mods.json").write_text(json.dumps({"youtube": yt, "mods": mods}, ensure_ascii=False), encoding="utf-8")
    h = pathlib.Path("index.html").read_text(encoding="utf-8")
    if 'rel="canonical"' not in h:
        site = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": "Pixel Mods", "url": BASE})
        extra = f'<link rel="canonical" href="{BASE}"><meta property="og:url" content="{BASE}"><script type="application/ld+json">{site}</script>'
        if mods: extra += f'<meta property="og:image" content="{BASE}{mods[0]["img"]}">'
        h = h.replace("</head>", extra + "</head>", 1)
    links = "".join(f'<a class="row" href="mod/{m["id"]}.html">{e(m["title"])}</a>' for m in mods)
    h = re.sub(r'(id="list">).*?(</div>\s*<button class="more")', lambda x: x[1] + links + x[2], h, flags=re.S)
    pathlib.Path("index.html").write_text(h, encoding="utf-8")
    urls = [BASE] + category_pages(mods) + [f"{BASE}mod/{m['id']}.html" for m in mods]
    pathlib.Path("sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>")
    pathlib.Path("robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n")

if __name__ == "__main__":
    mods, yt = parse(fetch())
    if not mods: raise SystemExit("no mods found; keeping old data")
    build(mods, yt); print(len(mods), "mods")
