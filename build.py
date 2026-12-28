"""Build the Calabash wiki pages (GitHub Pages, served from /docs).

Content for each language lives in content/<lang>.html as a plain HTML fragment.
Every <h2 id="..."> becomes an entry in the table of contents. Section ids are
shared across languages, so switching language keeps you on the same section.

Run:  python docs/build.py
"""
import html
import re
from pathlib import Path

from recipes import decorate

ROOT = Path(__file__).resolve().parent

# (code, output file, <html lang>, label in switcher, page title, toc heading, footer)
LANGS = [
    ("en", "index.html", "en", "English", "Calabash Wiki", "Contents",
     "Calabash is All Rights Reserved. Feel free to use it in modpacks; please don't reupload the files."),
    ("zh-hans", "zh-hans.html", "zh-Hans", "简体中文", "葫芦神话 Wiki", "目录",
     "葫芦神话保留所有权利。欢迎加入整合包，请勿转载模组文件。"),
    ("zh-hant", "zh-hant.html", "zh-Hant", "繁體中文", "葫蘆神話 Wiki", "目錄",
     "葫蘆神話保留所有權利。歡迎加入模組包，請勿轉載模組檔案。"),
    ("ja", "ja.html", "ja", "日本語", "Calabash Wiki", "目次",
     "Calabash は All Rights Reserved です。Modpack への収録は自由ですが、ファイルの再配布はご遠慮ください。"),
]

SITE_ICON = "images/items/golden_calabash.png"

CSS = """
:root{
  --bg:#f3f4f5; --surface:#ffffff; --surface-2:#eceef0; --text:#24272b; --muted:#646a71;
  --border:#dcdfe3; --accent:#4f7a2a; --accent-2:#b8860b; --cord:#b3322b; --link:#3d6b1d;
  --code-bg:#e8eaed; --shadow:0 1px 2px rgba(20,25,30,.05),0 4px 16px rgba(20,25,30,.05);
}
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){
    --bg:#16181a; --surface:#1f2224; --surface-2:#282b2e; --text:#e6e8ea; --muted:#9ea3a8;
    --border:#363a3e; --accent:#9cc56a; --accent-2:#e2b54a; --cord:#e0675e; --link:#a9d277;
    --code-bg:#2c3033; --shadow:none;
  }
}
:root[data-theme="dark"]{
  --bg:#16181a; --surface:#1f2224; --surface-2:#282b2e; --text:#e6e8ea; --muted:#9ea3a8;
  --border:#363a3e; --accent:#9cc56a; --accent-2:#e2b54a; --cord:#e0675e; --link:#a9d277;
  --code-bg:#2c3033; --shadow:none;
}
*{box-sizing:border-box}
html{scroll-padding-top:72px}
@media (max-width:600px){html{scroll-padding-top:112px}}
body{margin:0;background:var(--bg);color:var(--text);
  font:16px/1.7 system-ui,-apple-system,"Segoe UI","PingFang SC","Hiragino Sans","Microsoft YaHei","Noto Sans CJK SC",sans-serif;}
a{color:var(--link)}
img{max-width:100%;height:auto}
code{background:var(--code-bg);padding:.1em .35em;border-radius:4px;font-size:.92em}
.topbar{position:sticky;top:0;z-index:10;background:color-mix(in srgb,var(--bg) 88%,transparent);
  backdrop-filter:blur(8px);border-bottom:1px solid var(--border)}
.topbar-inner{max-width:1180px;margin:0 auto;padding:10px 16px;display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.brand{font-weight:700;text-decoration:none;color:var(--text);display:flex;align-items:center;gap:8px;margin-right:auto}
.brand-icon{width:24px;height:24px;image-rendering:pixelated;display:block}
.langs{display:flex;gap:4px;flex-wrap:wrap}
.langs a{padding:4px 10px;border-radius:999px;text-decoration:none;color:var(--muted);font-size:14px;border:1px solid transparent}
.langs a:hover{color:var(--text);border-color:var(--border)}
.langs a[aria-current="page"]{background:var(--accent);color:var(--bg);font-weight:600}
.layout{max-width:1180px;margin:0 auto;padding:24px 16px 64px;display:grid;grid-template-columns:minmax(0,1fr);gap:32px}
@media (min-width:980px){.layout{grid-template-columns:240px minmax(0,1fr)}}
.toc{font-size:14px}
.toc ul{list-style:disc;margin:0;padding:0 0 0 1.2em}
.toc li{padding:3px 0}
.toc li::marker{color:var(--muted)}
.toc li:has(a.active)::marker{color:var(--accent)}
.toc li a{color:var(--muted);text-decoration:none}
.toc li a:hover,.toc li a.active{color:var(--text)}
.toc li a.active{font-weight:600}
.toc h2{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:0 0 8px}
@media (min-width:980px){.toc-inner{position:sticky;top:76px;max-height:calc(100vh - 96px);overflow:auto}}
.toc details summary{cursor:pointer;font-weight:600;padding:8px 0}
@media (min-width:980px){.toc details summary{display:none}}
@media (max-width:979px){.toc h2{display:none}.toc{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:4px 16px 10px}}
main{min-width:0}
.hero{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:24px;box-shadow:var(--shadow);
  display:grid;gap:16px;margin-bottom:24px}
.hero img{border-radius:10px;display:block;width:100%}
.hero p.tagline{font-size:1.15rem;margin:0;color:var(--muted)}
h1{font-size:2rem;line-height:1.2;margin:0}
section.card{background:var(--surface);border:1px solid var(--border);border-radius:14px;padding:8px 24px 20px;margin-bottom:20px;box-shadow:var(--shadow)}
h2{font-size:1.5rem;line-height:1.3;margin:20px 0 8px;padding-bottom:8px;border-bottom:2px solid var(--surface-2)}
h3{font-size:1.12rem;margin:22px 0 6px;color:var(--accent)}
figure{margin:12px 0}
figure img{border-radius:10px;border:1px solid var(--border);display:block}
blockquote{margin:12px 0;padding:10px 16px;border-left:4px solid var(--accent-2);background:var(--surface-2);border-radius:0 8px 8px 0}
.wiki-note{margin:14px 0;padding:10px 14px;border-inline-start:2px solid var(--accent-2);background:var(--surface-2);border-radius:4px;font-size:.94em}
.wiki-note strong{display:block;margin-bottom:3px;color:var(--accent-2);font-size:.9em}
.wiki-note p{margin:0}
.wiki-note p+p{margin-top:8px}
.wiki-item{display:inline-flex;align-items:center;gap:.35em;margin:.2em .85em .2em 0}
.wiki-icon{width:1.5em;height:1.5em;object-fit:contain;image-rendering:pixelated;flex:none}
.recipes{display:flex;flex-wrap:wrap;gap:.8rem;margin:.8rem 0}
.recipe-card{box-sizing:border-box;width:min(100%,16rem);display:flex;flex-direction:column;gap:.25rem;margin:0;padding:.65rem;border:1px solid var(--border);border-radius:8px;background:var(--surface-2)}
.recipe-card figcaption{display:flex;align-items:baseline;justify-content:space-between;flex-wrap:wrap;gap:.2rem .5rem;font-weight:600}
.recipe-card small{font-weight:400;color:var(--muted)}
.recipe-flow{position:relative;display:flex;align-items:center;justify-content:center;gap:.5rem;margin-top:auto;padding:.5rem .25rem;background:#c6c6c6;border:2px solid;border-color:#fff #555 #555 #fff}
.recipe-flow.crafting-flow{padding-top:1.4rem}
.recipe-flow .recipe-badge{position:absolute;inset:.3rem .3rem auto auto;padding:0 .3rem;border-radius:3px;background:#e5e5e5;color:#383838;font-size:.7rem;line-height:1.35;white-space:nowrap}
.recipe-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:1px}
.recipe-grid.smoking,.recipe-grid.talisman{grid-template-columns:1fr}
.recipe-grid .smoker-flame{width:1rem;height:1rem;justify-self:center;margin-top:.2rem;image-rendering:pixelated;border:0;border-radius:0}
.recipe-slot{width:clamp(1.55rem,7vw,2rem);aspect-ratio:1;display:grid;place-items:center;position:relative;background:#8b8b8b;border:2px solid;border-color:#555 #eee #eee #555}
.recipe-flow>.recipe-slot{width:clamp(1.9rem,8vw,2.45rem)}
.recipe-slot .wiki-icon{width:85%;height:85%;border:0;border-radius:0}
.recipe-slot b{position:absolute;right:1px;bottom:0;color:white;font:700 .8rem monospace;text-shadow:1px 1px #222}
.recipe-removed,.removed-items td{background:color-mix(in srgb,var(--surface-2) 86%,#a64c4c)}
.recipe-removed .recipe-flow{background:#b8a4a4;border-color:#e5d1d1 #735f5f #735f5f #e5d1d1}
.recipe-removed .recipe-slot{background:#9b7474;border-color:#694b4b #d6baba #d6baba #694b4b}
.recipe-removed .recipe-arrow{background:#705353}
.recipe-arrow{width:1.55rem;height:1rem;background:#666;clip-path:polygon(0 33%,60% 33%,60% 0,100% 50%,60% 100%,60% 67%,0 67%)}
.table-wrap{overflow-x:auto;margin:12px 0;border:1px solid var(--border);border-radius:10px}
table{border-collapse:collapse;width:100%;font-size:.95rem}
th,td{padding:8px 12px;text-align:left;vertical-align:top;border-bottom:1px solid var(--border)}
tr:last-child td{border-bottom:none}
th{background:var(--surface-2);font-weight:600;white-space:nowrap}
td:first-child{white-space:nowrap}
.options td:nth-child(2){white-space:nowrap}
.options td:nth-child(n+3){min-width:12em}
.outro{text-align:center;color:var(--muted);font-size:1.05rem;padding:8px 8px 0}
footer{border-top:1px solid var(--border);color:var(--muted);font-size:13px;text-align:center;padding:20px 16px}
"""

JS = """
// keep the current section when switching language
document.querySelectorAll('.langs a').forEach(a=>{
  a.addEventListener('click',()=>{ if(location.hash) a.href=a.getAttribute('href').split('#')[0]+location.hash; });
});
// highlight the section in view
const links=[...document.querySelectorAll('.toc a')];
const map=new Map(links.map(l=>[l.getAttribute('href').slice(1),l]));
const obs=new IntersectionObserver(es=>{es.forEach(e=>{if(e.isIntersecting){links.forEach(l=>l.classList.remove('active'));
  const l=map.get(e.target.id); if(l) l.classList.add('active');}})},{rootMargin:'-80px 0px -70% 0px'});
document.querySelectorAll('h2[id]').forEach(h=>obs.observe(h));
"""

H2 = re.compile(r'<h2 id="([^"]+)">(.*?)</h2>', re.S)
TAG = re.compile(r"<[^>]+>")


NUM = re.compile(r'<span class="num">(.*?)</span>')


def toc_label(h):
    """Heading text for the TOC, without the section number."""
    return TAG.sub("", NUM.sub("", h)).strip()


def build(code, out, lang, label, title, toc_title, footer):
    body = decorate((ROOT / "content" / f"{code}.html").read_text(encoding="utf-8"), code)
    toc = "\n".join(
        f'<li><a href="#{i}">{toc_label(t)}</a></li>' for i, t in H2.findall(body)
    )
    nav = "".join(
        f'<a href="{o}" hreflang="{lg}" lang="{lg}"'
        + (' aria-current="page"' if c == code else "")
        + f">{html.escape(lb)}</a>"
        for c, o, lg, lb, *_ in LANGS
    )
    alt = "\n".join(f'<link rel="alternate" hreflang="{lg}" href="{o}">' for _, o, lg, *_ in LANGS)
    page = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="icon" type="image/png" href="{SITE_ICON}">
{alt}
<style>{CSS}</style>
</head>
<body>
<header class="topbar"><div class="topbar-inner">
<a class="brand" href="#top"><img class="brand-icon" src="{SITE_ICON}" alt="" width="24" height="24">{html.escape(title)}</a>
<nav class="langs" aria-label="Language">{nav}</nav>
</div></header>
<div class="layout" id="top">
<aside class="toc"><div class="toc-inner"><details open><summary>{html.escape(toc_title)}</summary>
<h2>{html.escape(toc_title)}</h2>
<ul>
{toc}
</ul></details></div></aside>
<main>
{body}
</main>
</div>
<footer>{html.escape(footer)}</footer>
<script>{JS}</script>
</body>
</html>
"""
    (ROOT / out).write_text(page, encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    for spec in LANGS:
        build(*spec)
