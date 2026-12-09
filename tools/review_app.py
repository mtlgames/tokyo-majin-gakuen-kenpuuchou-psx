"""Local review app: python -X utf8 tools/review_app.py [PORT]  -> http://127.0.0.1:8766
Browse docs/, work/, script/, font/ (markdown rendered, images as a gallery, text inline) and the script JP/EN tables
(script/ja + script/en) with per-file progress and a search over all entries. Graphics: each script/bgtext.json screen
rendered original and English by tools/bgtext.py (newspaper: work/gfx/news sheets in Files). In-game: QA tour frames
(work/qa/warp) beside the Japanese build's (work/qa/tour_jp) with every visual-QA verdict, and the docs/boxes.tsv
shots. Writes only docs/review-notes.tsv (the "note" buttons). Binds 127.0.0.1; serves nothing outside ROOTS.
Shared with H:/translation/tokyo-majin-gakuen-gehouchou-en (same page; the data functions differ)."""
import functools
import http.server
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ROOTS = ("docs", "work", "script", "font", "glossary.md", "README.md", "AGENTS.md")
sys.path.insert(0, str(REPO / "tools"))
NOTES = REPO / "docs" / "review-notes.tsv"  # change requests from the app, for the agent to work through
JP = re.compile(r"[぀-ヿ一-鿿]")


def allowed(rel):
    p = (REPO / rel).resolve()
    return p.is_relative_to(REPO) and any(p.is_relative_to(REPO / r) for r in ROOTS) and p.exists()


@functools.cache  # shortcut: script read once, restart the app after editing it
def script_files():
    """script/ja/X.json (list of {id, text, speaker..}) joined with script/en/X.json ({id: English})."""
    out = {}
    for f in sorted((REPO / "script/ja").glob("*.json")):
        en_f = REPO / "script/en" / f.name
        en = json.loads(en_f.read_text(encoding="utf-8")) if en_f.exists() else {}
        out[f"script/en/{f.name}"] = [{"id": e["id"], "jp": (f"【{e['speaker']}】" if e.get("speaker") else "") + e.get("text", ""),
                                       "en": en.get(e["id"], "")} for e in json.loads(f.read_text(encoding="utf-8"))]
    return out


def summary():
    rows = []
    for path, es in script_files().items():
        left = sum(1 for e in es if not e.get("en") or JP.search(e["en"]))
        rows.append({"path": path, "n": len(es), "left": left})
    return rows


def search(q, limit=500):
    q = q.lower()
    hits = []
    for path, es in script_files().items():
        for e in es:
            if q in e.get("jp", "").lower() or q in (e.get("en") or "").lower() or q in str(e.get("id", "")).lower():
                hits.append({"path": path, "id": e.get("id"), "jp": e.get("jp"), "en": e.get("en")})
                if len(hits) >= limit:
                    return hits
    return hits


KINDS = ("poem", "card", "portrait", "banner", "photo", "ransom", "boxes", "lines")


@functools.cache  # shortcut: script/bgtext.json read once, restart the app after editing it
def spec():
    return json.loads((REPO / "script/bgtext.json").read_text(encoding="utf-8"))


def english(s, sp):
    """Readable English of one bgtext.json screen, and its boxes as 'x,y,w,h;..'."""
    out, rects = [], []
    for p in [s["poem"]] if isinstance(s.get("poem"), str) else s.get("poem", []):
        out += sp["poems"][p]["lines"]
    if "card" in s or "portrait" in s:
        c = sp["cards"][s.get("card", s.get("portrait"))]
        out.append(f"{c['head']}: {c['title']} ({c['reading']})")
    if "banner" in s:
        out += [" ".join(s["banner"].get("left", [])), " ".join(s["banner"].get("right", sp.get("banner_right", [])))]
    for b in s.get("boxes", []) + s.get("photo", []):
        out += b.get("lines", [])
        x0, y0, x1, y1 = b["box"]
        rects.append(f"{x0},{y0},{x1 - x0},{y1 - y0}")
    out += s.get("lines", []) + [re.sub(r"\{\w+:([^}]*)\}|\{rep:\w+\}", r"\1", t) for t in s.get("ransom", [])]
    return " / ".join(x for x in out if x), ";".join(rects)


@functools.cache
def gfx_rows():
    sp = spec()
    rows = []
    for i, s in enumerate(sp["screens"]):
        en, rects = english(s, sp)
        rows.append({"file": s["tim"], "tim": i, "group": next((k for k in KINDS if k in s), "other"), "en": en,
                     "note": s.get("ja", ""), "rects": rects, "png": f"/api/en?file={urllib.parse.quote(s['tim'])}&tim={i}",
                     "done": True})
    return rows


@functools.lru_cache(maxsize=1024)
def render(i, which):
    """Original or English picture of bgtext.json screen i (tools/bgtext.py redraw, same as the build)."""
    import io
    import bgtext  # needs PIL and work/disc*/tree; imported on first use only
    import tim
    t, new = bgtext.redraw(spec()["screens"][i], spec())
    buf = io.BytesIO()
    tim.image(t if which == "orig" else dict(t, pix=new)).save(buf, "PNG")
    return buf.getvalue()


def tsv_rows(rel, cols):
    return [dict(zip(cols, l.rstrip("\n").split("\t"))) for l in (REPO / rel).read_text(encoding="utf-8").splitlines()
            if l.strip() and not l.startswith("#")]


def tour():
    """Tour scenes (work/qa/manifest.tsv = work/qa/warp/<scene>): frames, the Japanese build's frames at the same
    times (work/qa/tour_jp/<scene>) and every visual-QA verdict, oldest first (reruns append; the last one stands)."""
    hist = {}
    for f in sorted((REPO / "work/qa/verdicts").glob("*.tsv"), key=lambda p: p.stat().st_mtime):
        for r in tsv_rows(f.relative_to(REPO), ("id", "verdict", "note")):
            hist.setdefault(r["id"].split("/")[0], []).append(r)
    out = []
    for d in sorted((REPO / "work/qa/warp").iterdir()):
        frames = sorted(p.name for p in d.glob("f*.png")) if d.is_dir() else []
        if frames:
            out.append({"id": d.name, "frames": frames, "verdicts": hist.get(d.name, []),
                        "jp": sorted(p.name for p in (REPO / "work/qa/tour_jp" / d.name).glob("f*.png"))})
    return out


def ui_boxes():
    return {"inkbox": [], "boxes": tsv_rows("docs/boxes.tsv", ("group", "wrap", "line_max", "shot", "note"))}


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(REPO), **k)

    def send_json(self, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        qs = urllib.parse.parse_qs(u.query)
        if u.path == "/":
            b = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            return self.wfile.write(b)
        if u.path == "/api/ls":
            rel = qs.get("p", [""])[0].strip("/")
            if not rel:
                return self.send_json({"dirs": [r for r in ROOTS if (REPO / r).is_dir()],
                                       "files": [{"n": r, "size": (REPO / r).stat().st_size} for r in ROOTS if (REPO / r).is_file()]})
            if not allowed(rel) or not (REPO / rel).is_dir():
                return self.send_error(404)
            items = sorted((REPO / rel).iterdir(), key=lambda p: p.name.lower())
            return self.send_json({"dirs": [p.name for p in items if p.is_dir()],
                                   "files": [{"n": p.name, "size": p.stat().st_size, "t": p.stat().st_mtime} for p in items if p.is_file()]})
        if u.path == "/api/script":
            return self.send_json(summary())
        if u.path == "/api/search":
            return self.send_json(search(qs.get("q", [""])[0]))
        if u.path == "/api/gfx":
            return self.send_json(gfx_rows())
        if u.path == "/api/tour":
            return self.send_json(tour())
        if u.path == "/api/ui":
            return self.send_json(ui_boxes())
        if u.path == "/api/entries":
            es = script_files().get(qs.get("p", [""])[0].replace("script/ja/", "script/en/"))
            return self.send_json({"entries": es}) if es is not None else self.send_error(404)
        if u.path in ("/api/orig", "/api/en"):
            k = qs.get("tim", [""])[0]
            if not k.isdigit() or int(k) >= len(gfx_rows()):  # only screens of script/bgtext.json
                return self.send_error(404)
            b = render(int(k), u.path[5:])
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "max-age=3600")
            self.end_headers()
            return self.wfile.write(b)
        rel =urllib.parse.unquote(u.path).lstrip("/")
        if not allowed(rel):
            return self.send_error(404)
        return super().do_GET()

    def do_POST(self):
        # JSON content type forces a CORS preflight (never answered), so other web pages can't post here
        if self.path != "/api/note" or not self.headers.get("Content-Type", "").startswith("application/json"):
            return self.send_error(404)
        try:
            d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 20000)))
            ref, note = (" ".join(str(d[k]).split())[:2000] for k in ("ref", "note"))
        except (ValueError, KeyError, TypeError):
            return self.send_error(400)
        if not note or not ref:
            return self.send_error(400)
        new = not NOTES.exists()
        with NOTES.open("a", encoding="utf-8") as f:
            f.write("# date\tref\tchange requested (tools/review_app.py)\n" if new else "")
            f.write(f"{time.strftime('%Y-%m-%d %H:%M')}\t{ref}\t{note}\n")
        return self.send_json({"ok": True, "n": len(tsv_rows(NOTES.relative_to(REPO), ("d",)))})

    def guess_type(self, path):
        t = super().guess_type(path)
        return t + "; charset=utf-8" if t.startswith("text/") else ("text/plain; charset=utf-8" if t == "application/octet-stream" and Path(path).suffix in TEXT else t)

    def log_message(self, *a):
        pass


TEXT = {".tsv", ".log", ".out", ".txt", ".md", ".lua", ".asm", ".tbl", ".py", ".xml", ".sh", ".cue"}

PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TMGG review</title><style>
:root{color-scheme:light dark;--bg:#fff;--fg:#1d1d1f;--mut:#6b6b70;--line:#e3e3e6;--acc:#2f5bd3;--side:#f6f6f8}
@media(prefers-color-scheme:dark){:root{--bg:#18181b;--fg:#e8e8ea;--mut:#9a9aa2;--line:#2e2e33;--acc:#7da2ff;--side:#1f1f23}}
*{box-sizing:border-box}body{margin:0;font:14px/1.5 system-ui,sans-serif;background:var(--bg);color:var(--fg);display:flex;height:100vh}
nav{width:300px;flex:none;overflow:auto;background:var(--side);border-right:1px solid var(--line);padding:8px}
main{flex:1;overflow:auto;padding:16px 24px}
.tabs{display:flex;gap:4px;margin-bottom:8px}.tabs button{flex:1}
button,input{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:4px 8px;cursor:pointer}
button.on{border-color:var(--acc);color:var(--acc)}
.it{padding:2px 6px;border-radius:4px;cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.it:hover{background:var(--line)}.it.d::before{content:"▸ "}.it.d.open::before{content:"▾ "}
.kids{margin-left:12px}.mut{color:var(--mut);font-size:12px}
table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}
th{position:sticky;top:0;background:var(--bg)}td.id{font:12px monospace;color:var(--mut);white-space:nowrap}
pre{white-space:pre-wrap;word-break:break-word;font:12px/1.45 ui-monospace,monospace}
code{font:12px ui-monospace,monospace;background:var(--side);padding:1px 3px;border-radius:3px}
.md pre{background:var(--side);padding:8px;border-radius:6px}.md table{width:auto}
.gal{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px}
.gal figure{margin:0;border:1px solid var(--line);border-radius:6px;padding:4px;cursor:pointer}
.gal img{width:100%;image-rendering:pixelated}.gal figcaption{font-size:11px;word-break:break-all}
img.full{max-width:100%;image-rendering:pixelated}
.bar{height:6px;background:var(--line);border-radius:3px;overflow:hidden;width:120px;display:inline-block;vertical-align:middle}
.bar i{display:block;height:100%;background:var(--acc)}
.left{background:color-mix(in srgb,orange 18%,transparent)}
.sticky{position:sticky;top:-16px;background:var(--bg);padding:8px 0;z-index:1}
.tabs button{padding:4px 2px;font-size:12px}select{font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:4px}
.px{position:relative;display:inline-block;zoom:var(--z,2);line-height:0;vertical-align:top}.px img{image-rendering:pixelated}
.px .r{position:absolute;outline:1px solid #ff3b8d;background:#ff3b8d22;pointer-events:none}body.norects .px .r{display:none}
.gcard{display:flex;gap:14px;align-items:flex-start;border-bottom:1px solid var(--line);padding:10px 0;flex-wrap:wrap}
.gcard .meta{min-width:220px;flex:1}.gcard .lbl{font-size:11px;color:var(--mut);margin-bottom:2px}
.badge{display:inline-block;font-size:11px;padding:0 6px;border-radius:8px;background:var(--line)}.badge.issue{background:#d9483b;color:#fff}.badge.ok{background:#2e9d5b;color:#fff}
.frames{display:flex;flex-wrap:wrap;gap:8px}.frames figure{margin:0}.frames figcaption{font-size:11px;color:var(--mut)}
.tag button{font-size:11px;padding:0 5px}
@media(max-width:800px){body{flex-direction:column}nav{width:auto;max-height:38vh;border-right:0;border-bottom:1px solid var(--line)}main{padding:10px}#np{width:auto;left:8px;right:8px}}
#lb{position:fixed;inset:0;background:#000c;display:none;align-items:center;justify-content:center;z-index:9;cursor:zoom-out}#lb img{max-width:96vw;max-height:94vh;image-rendering:pixelated;min-height:60vh}
</style></head><body>
<nav><div class="tabs"><button id="tf" class="on">Files</button><button id="ts">Script</button><button id="tg">Graphics</button><button id="tu">In-game</button></div>
<div class="mut" style="margin-bottom:6px">zoom <select id="zoom"><option>1</option><option selected>2</option><option>3</option><option>4</option></select>
 <label><input type="checkbox" id="rects" checked> boxes</label> · <a href="#f:docs/review-notes.tsv">notes</a></div>
<div id="np" style="display:none;position:fixed;right:16px;bottom:16px;width:420px;background:var(--side);border:1px solid var(--acc);border-radius:8px;padding:10px;z-index:8">
 <div class="mut">change request for <b id="npr"></b></div><textarea id="npt" rows="4" style="width:100%;font:inherit;color:inherit;background:var(--bg);border:1px solid var(--line);border-radius:6px;margin:6px 0"></textarea>
 <button id="nps">Save (Ctrl+Enter)</button> <button onclick="$('#np').style.display='none'">Cancel</button> <span class="mut" id="npm"></span></div><div id="side"></div></nav>
<main id="main"></main>
<script>
const $=s=>document.querySelector(s), main=$('#main'), side=$('#side');
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const IMG=/\.(png|jpe?g|gif|bmp|webp)$/i, TXT=/\.(md|txt|tsv|log|out|json|lua|asm|tbl|py|xml|sh|cue|csv)$/i;
const kb=n=>n>1e6?(n/1e6).toFixed(1)+' MB':(n/1e3).toFixed(1)+' KB';
const url=p=>'/'+p.split('/').map(encodeURIComponent).join('/');

// minimal markdown: headings, fenced code, tables, lists, paragraphs, inline code/bold/italic/links
function inl(s){return esc(s).replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\*\*(.+?)\*\*/g,'<b>$1</b>')
 .replace(/(^|\W)\*([^*\s][^*]*?)\*(?=\W|$)/g,'$1<i>$2</i>').replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,(m,t,h)=>`<a href="${/^https?:/.test(h)?h:'#f:'+rel(h)}">${t}</a>`)}
let CUR='docs';  // dir of the open file, for relative md links
function rel(h){const out=CUR.split('/').filter(Boolean);for(const s of h.split('#')[0].split('/')){if(s==='..')out.pop();else if(s&&s!=='.')out.push(s)}return out.join('/')}
function md(src){const L=src.split('\n'),o=[];let i=0;
 while(i<L.length){let l=L[i];
  if(/^```/.test(l)){const b=[];i++;while(i<L.length&&!/^```/.test(L[i]))b.push(L[i++]);i++;o.push('<pre>'+esc(b.join('\n'))+'</pre>');continue}
  let h=l.match(/^(#{1,6})\s+(.*)/);if(h){o.push(`<h${h[1].length}>${inl(h[2])}</h${h[1].length}>`);i++;continue}
  if(/^\|/.test(l)){const r=[];while(i<L.length&&/^\|/.test(L[i]))r.push(L[i++]);
   const cells=x=>x.replace(/^\||\|$/g,'').split('|').map(c=>c.trim());
   o.push('<table><tr>'+cells(r[0]).map(c=>'<th>'+inl(c)+'</th>').join('')+'</tr>'+r.slice(/^\|[\s:|-]+\|$/.test(r[1]||'')?2:1).map(x=>'<tr>'+cells(x).map(c=>'<td>'+inl(c)+'</td>').join('')+'</tr>').join('')+'</table>');continue}
  if(/^\s*([-*]|\d+\.)\s/.test(l)){const r=[];while(i<L.length&&(/^\s*([-*]|\d+\.)\s/.test(L[i])||(/^\s+\S/.test(L[i])&&r.length))){
    const m=L[i].match(/^(\s*)([-*]|\d+\.)\s(.*)/);if(m)r.push([m[1].length,m[3]]);else r[r.length-1][1]+=' '+L[i].trim();i++}
   o.push('<ul style="padding-left:18px">'+r.map(([d,t])=>`<li style="margin-left:${d*8}px">${inl(t)}</li>`).join('')+'</ul>');continue}
  if(!l.trim()){i++;continue}
  const p=[];while(i<L.length&&L[i].trim()&&!/^(#|```|\||\s*([-*]|\d+\.)\s)/.test(L[i]))p.push(L[i++]);o.push('<p>'+inl(p.join(' '))+'</p>')}
 return '<div class="md">'+o.join('\n')+'</div>'}

// ---------- files ----------
async function ls(p){return (await fetch('/api/ls?p='+encodeURIComponent(p))).json()}
async function tree(el,p){const d=await ls(p);el.innerHTML='';
 for(const n of d.dirs){const it=document.createElement('div');it.className='it d';it.textContent=n;const k=document.createElement('div');k.className='kids';
  it.onclick=async()=>{const fp=p?p+'/'+n:n;if(it.classList.toggle('open')){await tree(k,fp)}else k.innerHTML='';showDir(fp)};el.append(it,k)}
 for(const f of d.files){const it=document.createElement('div');it.className='it';it.innerHTML=esc(f.n)+' <span class="mut">'+kb(f.size)+'</span>';
  it.onclick=()=>showFile(p?p+'/'+f.n:f.n,f.size);el.append(it)}}
async function showDir(p){location.hash='d:'+p;const d=await ls(p),imgs=d.files.filter(f=>IMG.test(f.n)),rest=d.files.filter(f=>!IMG.test(f.n));
 main.innerHTML=`<h2>${esc(p)}</h2><p class="mut">${d.dirs.length} folders · ${d.files.length} files</p>`+
  (rest.length?'<table><tr><th>file</th><th>size</th><th>modified</th></tr>'+rest.map(f=>`<tr><td><a href="#f:${esc(p+'/'+f.n)}">${esc(f.n)}</a></td><td>${kb(f.size)}</td><td class="mut">${new Date(f.t*1e3).toLocaleString()}</td></tr>`).join('')+'</table>':'')+
  (imgs.length?`<h3>Images (${imgs.length})</h3><div class="gal">`+imgs.map(f=>`<figure onclick="location.hash='f:${esc(p+'/'+f.n)}'"><img loading="lazy" src="${url(p+'/'+f.n)}"><figcaption>${esc(f.n)}</figcaption></figure>`).join('')+'</div>':'')+
  (d.dirs.length?'<h3>Folders</h3>'+d.dirs.map(n=>`<div><a href="#d:${esc(p+'/'+n)}">${esc(n)}/</a></div>`).join(''):'')}
async function showFile(p,size){location.hash='f:'+p;const head=`<p class="mut"><a href="#d:${esc(p.replace(/\/[^/]*$/,''))}">${esc(p.replace(/\/[^/]*$/,''))}</a> / <a href="${url(p)}" target="_blank">raw</a></p><h2>${esc(p.split('/').pop())}</h2>`;
 if(IMG.test(p))return main.innerHTML=head+`<img class="full" src="${url(p)}">`;
 if(/^script\/(ja|en)\/[^/]+\.json$/.test(p))return showScript(p.replace('script/ja/','script/en/'));
 if(!TXT.test(p)&&!/^[^.]+$/.test(p.split('/').pop()))return main.innerHTML=head+'<p>Binary file.</p>';
 if(size>5e6)return main.innerHTML=head+'<p>Large file; open raw.</p>';
 const t=await (await fetch(url(p))).text();CUR=p.replace(/\/?[^/]*$/,'');
 main.innerHTML=head+(p.endsWith('.md')?md(t):p.endsWith('.tsv')?tsv(t):'<pre>'+esc(t)+'</pre>')}
function tsv(t){const r=t.replace(/\n$/,'').split('\n').slice(0,5000);return '<table>'+r.map(x=>'<tr>'+x.split('\t').map(c=>'<td>'+esc(c)+'</td>').join('')+'</tr>').join('')+'</table>'+(t.split('\n').length>5000?'<p class="mut">first 5000 rows</p>':'')}

// ---------- script ----------
let SUM=null;
async function scriptSide(){SUM=SUM||await (await fetch('/api/script')).json();
 const n=SUM.reduce((a,r)=>a+r.n,0),left=SUM.reduce((a,r)=>a+r.left,0);
 side.innerHTML=`<input id="q" placeholder="search jp / en / id…" style="width:100%;margin-bottom:6px"><p class="mut">${n} entries · ${left} keep Japanese (empty en, or kana/kanji in en)</p><div id="sl"></div>`;
 $('#q').onkeydown=e=>{if(e.key==='Enter')location.hash='q:'+$('#q').value};
 $('#sl').innerHTML=SUM.map(r=>`<div class="it" onclick="location.hash='f:${r.path}'" title="${r.path}">${r.left?'<b>':''}${esc(r.path.replace(/^script\//,''))}${r.left?'</b>':''} <span class="mut">${r.n}${r.left?' · '+r.left+' JP kept':''}</span></div>`).join('')}
function scriptHome(){const n=SUM.reduce((a,r)=>a+r.n,0),left=SUM.reduce((a,r)=>a+r.left,0);
 main.innerHTML=`<h2>Script</h2><p>${SUM.length} files · ${n} entries · ${n-left} with English (${(100*(n-left)/n).toFixed(1)}%). "JP kept" = id with no English in script/en (or kana/kanji in it).</p><table><tr><th>file</th><th>entries</th><th>JP kept</th><th></th></tr>`+
  SUM.map(r=>`<tr><td><a href="#f:${r.path}">${esc(r.path)}</a></td><td>${r.n}</td><td>${r.left||''}</td><td><span class="bar"><i style="width:${r.n?100*(r.n-r.left)/r.n:100}%"></i></span></td></tr>`).join('')+'</table>'}
const JPR=/[぀-ヿ一-鿿]/;
async function showScript(p){const d=await (await fetch('/api/entries?p='+encodeURIComponent(p))).json(),es=d.entries||[];
 main.innerHTML=`<p class="mut"><a href="#d:${esc(p.replace(/\/[^/]*$/,''))}">${esc(p.replace(/\/[^/]*$/,''))}</a> / <a href="${url(p)}" target="_blank">raw</a></p><h2>${esc(p.split('/').pop())}</h2>
 <div class="sticky"><input id="flt" placeholder="filter…" style="width:300px"> <label><input type="checkbox" id="onlyleft"> only JP kept</label> <span class="mut" id="cnt"></span></div><div id="rows"></div>`;
 const draw=()=>{const f=$('#flt').value.toLowerCase(),ol=$('#onlyleft').checked;
  const r=es.filter(e=>(!ol||!e.en||JPR.test(e.en))&&(!f||(e.jp+'\n'+(e.en||'')+'\n'+e.id).toLowerCase().includes(f)));
  $('#cnt').textContent=r.length+' / '+es.length;
  $('#rows').innerHTML='<table><tr><th>id</th><th>Japanese</th><th>English</th></tr>'+r.slice(0,3000).map(e=>`<tr class="${!e.en||JPR.test(e.en)?'left':''}" data-ref="${esc(e.id)}"><td class="id">${esc(e.id)}${e.max?'<br>max '+e.max:''}<br>${tag(e.id)}</td><td><pre>${esc(e.jp)}</pre></td><td><pre>${esc(e.en)}</pre>${e.tl&&e.tl!==e.en?'<div class="mut">tl: '+esc(e.tl)+'</div>':''}</td></tr>`).join('')+'</table>'+(r.length>3000?'<p class="mut">first 3000 shown; filter to narrow</p>':'')};
 $('#flt').oninput=draw;$('#onlyleft').onchange=draw;draw()}
async function showSearch(q){main.innerHTML='<p>searching…</p>';const h=await (await fetch('/api/search?q='+encodeURIComponent(q))).json();
 main.innerHTML=`<h2>Search: ${esc(q)}</h2><p class="mut">${h.length}${h.length>=500?'+ (capped)':''} hits</p><table><tr><th>file / id</th><th>Japanese</th><th>English</th></tr>`+
  h.map(e=>`<tr><td class="id"><a href="#f:${esc(e.path)}">${esc(e.path.replace(/^script\//,''))}</a><br>${esc(e.id)}<br>${tag(e.id)}</td><td><pre>${esc(e.jp)}</pre></td><td><pre>${esc(e.en)}</pre></td></tr>`).join('')+'</table>'}

// ---------- copy reference / leave a change request ----------
const tag=r=>`<span class="tag" data-r="${esc(r)}"><button onclick="cp(this)" title="copy reference">copy</button> <button onclick="noteFor(this)" title="request a change">note</button></span>`;
function cp(b){navigator.clipboard.writeText(b.parentNode.dataset.r);b.textContent='copied';setTimeout(()=>b.textContent='copy',1200)}
function noteFor(b){$('#npr').textContent=b.parentNode.dataset.r;$('#npt').value='';$('#npm').textContent='';$('#np').style.display='block';$('#npt').focus()}
async function saveNote(){const r=await fetch('/api/note',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ref:$('#npr').textContent,note:$('#npt').value})});
 if(r.ok){$('#np').style.display='none'}else $('#npm').textContent='not saved ('+r.status+')'}
$('#nps').onclick=saveNote;$('#npt').onkeydown=e=>{if(e.key==='Enter'&&e.ctrlKey)saveNote()};

// ---------- pixel images with box overlays ----------
// rects: "x,y,w,h;x,y,w,h" (gfx/*.tsv) or space-separated (docs/inkbox.tsv), in the image's own pixels
// ref goes in alt/data-ref so an Orca browser note on the image names the item
function px(src,rects,ref){return `<span class="px" onclick="lb('${src}')" data-ref="${esc(ref)}"><img loading="lazy" src="${src}" alt="${esc(ref)}" title="${esc(ref)}">`+
 String(rects||'').split(/[;\s]+/).filter(Boolean).map(r=>{const [x,y,w,h]=r.split(',');return `<i class="r" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px"></i>`}).join('')+'</span>'}
const lbx=document.createElement('div');lbx.id='lb';lbx.onclick=()=>lbx.style.display='none';document.body.append(lbx);
function lb(src){lbx.innerHTML=`<img src="${src}">`;lbx.style.display='flex';event.stopPropagation()}
$('#zoom').onchange=()=>document.body.style.setProperty('--z',$('#zoom').value);
if(innerWidth<800){$('#zoom').value='1';$('#zoom').onchange()}  // narrow Orca split pane
$('#rects').onchange=()=>document.body.classList.toggle('norects',!$('#rects').checked);

// ---------- graphics: original TIM vs English redraw (gfx/*.tsv, gfx/out/) ----------
let GFX=null;
async function gfxSide(){GFX=GFX||await (await fetch('/api/gfx')).json();const g={};
 for(const r of GFX){g[r.group]=g[r.group]||[0,0];g[r.group][0]++;if(r.done)g[r.group][1]++}
 const done=GFX.filter(r=>r.done).length;
 side.innerHTML=`<p class="mut">${GFX.length} rows · ${done} drawn · pink = areas the English may change</p><input id="gq" placeholder="filter en / jp note / file…" style="width:100%;margin-bottom:6px">
 <label class="mut"><input type="checkbox" id="gnd"> only not drawn</label>`+
 Object.entries(g).map(([k,[n,d]])=>`<div class="it" onclick="location.hash='g:${k}'">${d<n?'<b>':''}${k}${d<n?'</b>':''} <span class="mut">${d}/${n}</span></div>`).join('')+
 `<div class="it" onclick="location.hash='g:'">all</div>`;
 $('#gq').oninput=$('#gnd').onchange=()=>showGfx(GROUP)}
let GROUP='';
function showGfx(group){GROUP=group;const q=($('#gq')?.value||'').toLowerCase(),nd=$('#gnd')?.checked;
 const r=GFX.filter(x=>(!group||x.group===group)&&(!nd||!x.done)&&(!q||(x.en+'\n'+x.note+'\n'+x.file).toLowerCase().includes(q)));
 main.innerHTML=`<h2>Graphics${group?': '+esc(group):''}</h2><p class="mut">${r.length} images · click an image to enlarge · rendered live by tools/bgtext.py from script/bgtext.json (ref = TIM @offset, # = screens index) · newspaper sheets: <a href="#d:work/gfx/news">work/gfx/news</a></p>`+
 r.slice(0,400).map(x=>`<div class="gcard"><div><div class="lbl">original</div>${px(`/api/orig?file=${encodeURIComponent(x.file)}&tim=${x.tim}`,x.rects,'original '+x.file+' #'+x.tim)}</div>
  <div><div class="lbl">English</div>${x.done?px(x.png,'',x.file+' #'+x.tim):'<span class="badge issue">not drawn</span>'}</div>
  <div class="meta"><div class="id mut" style="font:12px monospace">${esc(x.file)} #${esc(x.tim)} · ${esc(x.group)} ${tag(x.file+' #'+x.tim)}</div><div><b>${esc(x.en)}</b></div><div class="mut">${esc(x.note)}</div></div></div>`).join('')+
 (r.length>400?'<p class="mut">first 400; filter to narrow</p>':'')}
const GFX_V=Date.now();

// ---------- in-game: QA tour frames + verdicts, centred-box checks, box references ----------
let TOUR=null;
async function tourSide(){TOUR=TOUR||await (await fetch('/api/tour')).json();
 const had=TOUR.filter(t=>t.verdicts.some(v=>v.verdict==='issue')).length,last=TOUR.filter(t=>t.verdicts.at(-1)?.verdict==='issue').length;
 side.innerHTML=`<div class="it" onclick="location.hash='u:boxes'"><b>UI boxes &amp; centring checks</b></div>
 <p class="mut">${TOUR.length} tour scenes · ${last} open issues · ${had} had an issue (fixed later)</p>
 <input id="uq" placeholder="filter scene…" style="width:100%;margin-bottom:6px"><label class="mut"><input type="checkbox" id="uhad"> only scenes that had issues</label><div id="ul"></div>`;
 const draw=()=>{const q=$('#uq').value.toLowerCase(),h=$('#uhad').checked;
  $('#ul').innerHTML=TOUR.filter(t=>(!q||t.id.toLowerCase().includes(q))&&(!h||t.verdicts.some(v=>v.verdict==='issue'))).map(t=>{const lv=t.verdicts.at(-1)?.verdict||'';
   return `<div class="it" onclick="location.hash='u:${t.id}'">${esc(t.id)} <span class="badge ${lv}">${lv||'no verdict'}</span>${t.verdicts.some(v=>v.verdict==='issue')&&lv!=='issue'?' <span class="mut">fixed</span>':''}</div>`}).join('')};
 $('#uq').oninput=$('#uhad').onchange=draw;draw()}
function showScene(id){const t=TOUR.find(x=>x.id===id);if(!t)return main.innerHTML='<p>No such scene.</p>';
 main.innerHTML=`<h2>${esc(id)}</h2><p class="mut"><a href="#d:work/qa/warp/${esc(id)}">folder</a> · <a href="#d:work/qa/tour_jp/${esc(id)}">Japanese</a> · warp tour frames, dialogue advanced with R1 (tools/debug/warp.py)</p>
 <table><tr><th>verdict (oldest first; last stands)</th><th>note</th></tr>`+t.verdicts.map(v=>`<tr><td><span class="badge ${v.verdict}">${esc(v.verdict)}</span> <span class="mut">${esc(v.id)}</span></td><td>${esc(v.note)}</td></tr>`).join('')+'</table>'+
 `<h3>Frames (${t.frames.length})</h3><div class="frames">`+t.frames.map(f=>`<figure>${px(url(`work/qa/warp/${id}/${f}`),'','tour '+id+' '+f)}${t.jp.includes(f)?' '+px(url(`work/qa/tour_jp/${id}/${f}`),'','Japanese '+id+' '+f):''}<figcaption>${f}${t.jp.includes(f)?' · English | Japanese':''} ${tag('tour '+id+' '+f)}</figcaption></figure>`).join('')+'</div>'}
async function showBoxes(){const d=await (await fetch('/api/ui')).json();
 main.innerHTML=`<h2>UI boxes</h2>`+(d.inkbox.length?`<h3>Centred-box checks (docs/inkbox.tsv)</h3><p class="mut">pink = rects the ink must centre in</p>`:'')+
 d.inkbox.map(r=>`<div class="gcard"><div>${px(url(r.shot),r.rects,'inkbox '+r.name)}</div><div class="meta"><b>${esc(r.name)}</b> ${tag('inkbox '+r.name)}<div class="mut">${esc(r.shot)}</div><div>${esc(r.note)}</div><div class="mut" style="font:12px monospace">${esc(r.opts)}</div></div></div>`).join('')+
 `<h3>Text groups and their boxes (docs/boxes.tsv)</h3>`+
 d.boxes.map(r=>`<div class="gcard"><div>${r.shot?px(url(r.shot),'','box '+r.group):''}</div><div class="meta"><b>${esc(r.group)}</b> ${tag('box '+r.group)} <span class="mut">wrap ${esc(r.wrap)} · line max ${esc(r.line_max)}</span><div>${esc(r.note)}</div></div></div>`).join('')}

// ---------- routing ----------
let tab='';
async function setTab(t){if(tab===t)return;tab=t;for(const k of 'fsgu')$('#t'+k).classList.toggle('on',t===k);
 if(t==='f'){side.innerHTML='';await tree(side,'')}else if(t==='s')await scriptSide();else if(t==='g')await gfxSide();else await tourSide()}
$('#tf').onclick=()=>{location.hash='f:docs/status.md'};$('#ts').onclick=()=>{location.hash='s:'};$('#tg').onclick=()=>{location.hash='g:'};$('#tu').onclick=()=>{location.hash='u:boxes'};
async function route(){const h=decodeURIComponent(location.hash.slice(1))||'f:docs/status.md',k=h.slice(0,2),v=h.slice(2);
 if(k==='g:'){await setTab('g');return showGfx(v)}
 if(k==='u:'){await setTab('u');return v==='boxes'?showBoxes():showScene(v)}
 if(k==='s:'){await setTab('s');return scriptHome()} if(k==='q:'){await setTab('s');return showSearch(v)}
 if(/^script\/(ja|en)\/[^/]+\.json$/.test(v)){await setTab('s');return showScript(v.replace('script/ja/','script/en/'))}
 await setTab('f');return k==='d:'?showDir(v):showFile(v)}
window.onhashchange=route;route();
</script></body></html>"""

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8766  # gehouchou's app uses 8765
    assert allowed("docs/status.md") and not allowed("rom") and not allowed("../x") and not allowed("tools/release.py")
    print(f"review app: http://127.0.0.1:{port}  (Ctrl+C to stop)")
    http.server.ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
