"""
ds_skeleton — create the design system page (clean template).

    python3 ds_skeleton.py <structure.json> <out.html>

structure.json (write it from the intake answers, or generate it with import_existing_ds.py):
{
  "project": "Northwind",
  "subtitle": "Rebuilt from the prototype · started 17 Nov 2026",
  "intro": "One sentence on what this page is.",
  "reference": {"label": "Old design system", "href": "file:///…/old-ds.html"},   # optional
  "sections": [
    {"id": "color", "group": "Foundations", "title": "Color", "lede": "…",
     "items": [{"id": "color-surfaces", "title": "Surfaces", "status": "todo"}, …]},
    {"id": "buttons", "group": "Components", "title": "Buttons", "status": "todo"},   # no items = the section is one item
    …
  ]
}
Item status: todo (planned, not built) · old (exists in the reference design system, not redone yet;
add "ref": "#anchor" to link to it) · review (review page in progress) · updated (approved and rebuilt).

The page: sidebar navigation with a status count per section, a small tracker summary (updated / in review /
in Figma) linking to the built-in Tracker section (filterable table of every item: status, review page link,
Figma, notes; data in DS_STATUS, updated with ds_insert.py and ds_track.py),
Old / To do / Updated marks on every item, a light/dark switch (html.dark), and token-card styles
(nt-*) ready for the Foundations sections. Add approved content later with ds_insert.py.
"""
import html, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui_font import font_face

E = html.escape

CSS = r"""
:root{--frame:#EDEDED;--canvas:#FAFAFA;--card:#FFFFFF;--band:#F3F3F3;--border:#E3E3E3;--border-strong:#CECECE;--foreground:#1F2329;--foreground-secondary:#3F444C;--muted-foreground:#6A6F78;--accent:#2563EB;--ok:#3D7A4B;--ok-soft:rgba(116,179,130,.16);--warn:#8A6514;--warn-soft:rgba(242,195,107,.28);--info:#2F5FBF;--info-soft:rgba(37,99,235,.10);--font-brand-sans:"General Sans","Inter",ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;--font-brand-mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;color-scheme:light}
html.dark{--frame:#0B0B0C;--canvas:#141518;--card:#1B1C20;--band:#24262B;--border:#2E3036;--border-strong:#3E4148;--foreground:#ECEDEF;--foreground-secondary:#C9CCD2;--muted-foreground:#9A9EA6;--accent:#7AA7FF;--ok:#8CCB9A;--ok-soft:rgba(116,179,130,.16);--warn:#E6C37A;--warn-soft:rgba(242,195,107,.16);--info:#9DBBFF;--info-soft:rgba(122,167,255,.14);color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:var(--canvas);color:var(--foreground);font:14px/1.5 var(--font-brand-sans);-webkit-font-smoothing:antialiased}
.ds{display:grid;grid-template-columns:260px minmax(0,1fr);min-height:100vh}
.ds-nav{position:sticky;top:0;align-self:start;height:100vh;overflow:auto;padding:28px 16px 24px 24px;border-right:1px solid var(--border);background:var(--card);display:flex;flex-direction:column;gap:6px}
.ds-brand{font-size:16px;font-weight:700}
.ds-sub{font-size:12px;color:var(--muted-foreground)}
.ds-nav>nav{display:flex;flex-direction:column;gap:1px;margin-top:8px}
.ds-nav>nav .grp{font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--muted-foreground);margin:14px 10px 4px}
.ds-nav>nav>a{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:6px 10px;border-radius:8px;color:var(--foreground-secondary);text-decoration:none;font-size:13px;font-weight:500}
.ds-nav>nav>a:hover{background:var(--band);color:var(--foreground)}
.ds-theme{margin-top:auto;border:1px solid var(--border);background:var(--card);color:var(--foreground);border-radius:8px;padding:8px 10px;font:inherit;font-size:12px;cursor:pointer}
.ds-main{padding:40px 48px 120px;min-width:0;max-width:1320px}
.ds-main>section{padding:36px 0 12px;border-top:1px solid var(--border)}
.ds-main>section:first-child{border-top:0;padding-top:0}
.ds-eyebrow{font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--muted-foreground);margin-bottom:6px}
.ds-main>section>h1{font-size:34px;line-height:1.15;font-weight:700;letter-spacing:-.03em;margin:0 0 12px}
.ds-main>section>h2{font-size:24px;line-height:1.2;font-weight:700;letter-spacing:-.02em;margin:0 0 8px}
.ds-main>section>h3{font-size:15px;font-weight:700;margin:28px 0 8px}
.ds-lede{font-size:15px;line-height:1.55;color:var(--foreground-secondary);max-width:74ch;margin:0 0 18px}
.ds-note{font-size:13px;color:var(--muted-foreground);max-width:78ch;margin:0 0 12px}
.ds-todo{border:1px dashed var(--border-strong);border-radius:12px;padding:18px 20px;color:var(--muted-foreground);font-size:13px;margin:0 0 12px}
.ds-todo a{color:var(--accent)}
.ds-ref{display:inline-flex;gap:6px;align-items:center;font-size:12px;color:var(--accent);text-decoration:none}
/* status marks */
.ds-mark{display:inline-flex;align-items:center;gap:5px;height:20px;padding:0 8px;border-radius:999px;font-size:11px;font-weight:600;letter-spacing:.02em;line-height:1;vertical-align:middle;white-space:nowrap;margin-left:10px;position:relative;top:-2px}
.ds-mark::before{content:"";width:6px;height:6px;border-radius:999px;background:currentColor}
.ds-mark[data-st="old"]{background:var(--band);color:var(--muted-foreground);box-shadow:inset 0 0 0 1px var(--border)}
.ds-mark[data-st="todo"]{background:transparent;color:var(--muted-foreground);box-shadow:inset 0 0 0 1px var(--border-strong);border:0}
.ds-mark[data-st="updated"]{background:var(--ok-soft);color:var(--ok)}
.ds-mark[data-st="progress"]{background:var(--warn-soft);color:var(--warn)}
.ds-status-box{margin:14px 0 6px;padding:12px;border:1px solid var(--border);border-radius:10px;background:var(--band);display:flex;flex-direction:column;gap:8px}
.ds-status-count{font-size:12px;color:var(--muted-foreground)}
.ds-status-count b{color:var(--foreground);font-size:14px}
.ds-status-bar{height:4px;border-radius:999px;background:var(--border);overflow:hidden}
.ds-status-bar span{display:block;height:100%;width:0;background:var(--ok);transition:width .3s}
.ds-legend{display:flex;gap:6px;flex-wrap:wrap}.ds-legend .ds-mark{margin-left:0;top:0}
.ds-nav-st{flex:none;font-size:10.5px;font-weight:600;color:var(--muted-foreground);display:inline-flex;align-items:center;gap:4px}
.ds-nav-st::before{content:"";width:6px;height:6px;border-radius:999px;background:var(--border-strong)}
.ds-nav-st[data-st="updated"]{color:var(--ok)}.ds-nav-st[data-st="updated"]::before{background:var(--ok)}
.ds-nav-st[data-st="progress"]{color:var(--warn)}.ds-nav-st[data-st="progress"]::before{background:var(--warn)}
.ds-mark[data-st="review"]{background:var(--info-soft);color:var(--info)}
.ds-nav-st[data-st="review"]{color:var(--info)}.ds-nav-st[data-st="review"]::before{background:var(--info)}
.ds-status-box{text-decoration:none;color:inherit}
a.ds-status-box:hover{border-color:var(--border-strong)}
.ds-status-sub{display:flex;justify-content:space-between;font-size:11.5px;color:var(--muted-foreground)}
.ds-status-sub b{color:var(--foreground);font-weight:600}
.ds-status-open{font-size:11.5px;font-weight:600;color:var(--accent)}
/* built-in tracker */
.tk-bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:4px 0 14px}
.tk-f{border:0;border-radius:999px;padding:6px 12px;font:inherit;font-size:12px;font-weight:600;background:var(--band);color:var(--foreground-secondary);cursor:pointer;box-shadow:inset 0 0 0 1px var(--border)}
.tk-f[aria-pressed="true"]{background:var(--foreground);color:var(--canvas);box-shadow:none}
.tk-f span{opacity:.65;margin-left:4px}
.tk-q{margin-left:auto;border:1px solid var(--border);background:var(--card);color:var(--foreground);border-radius:8px;padding:7px 10px;font:inherit;font-size:13px;min-width:200px}
.tk-wrap{border:1px solid var(--border);border-radius:12px;overflow-x:auto;background:var(--card)}
.tk{width:100%;border-collapse:collapse;font-size:13px;min-width:720px}
.tk th{text-align:left;font-size:11px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:var(--muted-foreground);padding:10px 14px;border-bottom:1px solid var(--border);background:var(--band)}
.tk td{padding:9px 14px;border-bottom:1px solid var(--border);vertical-align:middle}
.tk tr:last-child td{border-bottom:0}
.tk tr.tk-g td{background:var(--band);font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;color:var(--muted-foreground);padding:7px 14px}
.tk a{color:var(--foreground);text-decoration:none;font-weight:500}.tk a:hover{text-decoration:underline}
.tk .tk-sec{color:var(--muted-foreground);font-size:12px}
.tk .ds-mark{margin-left:0;top:0}
.tk .tk-rv{color:var(--accent);font-size:12px;font-weight:600}
.tk .tk-fg{font-size:12px;font-weight:600;color:var(--muted-foreground)}
.tk .tk-fg[data-f="done"]{color:var(--ok)}.tk .tk-fg[data-f="partial"]{color:var(--warn)}
.tk .tk-note{color:var(--foreground-secondary);font-size:12px;max-width:42ch}
.tk-empty{padding:18px;color:var(--muted-foreground);font-size:13px}
/* token cards (Foundations) */
.nt-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:12px;margin:0 0 8px}
.nt-tok{border:1px solid var(--border);border-radius:10px;overflow:hidden;background:var(--card)}
.nt-duo{display:flex;height:56px}.nt-duo div{flex:1;position:relative}.nt-duo span{position:absolute;inset:10px;border-radius:6px}
.nt-meta{padding:10px 12px;display:flex;flex-direction:column;gap:2px;font-size:12px;min-width:0}
.nt-meta b{font-size:13px}.nt-meta code{font-family:var(--font-brand-mono);font-size:11px;color:var(--muted-foreground)}
.nt-meta span{font-family:var(--font-brand-mono);font-size:11px;color:var(--foreground-secondary);overflow-wrap:anywhere}
.nt-meta em{font-style:normal;color:var(--muted-foreground)}
@media (max-width:900px){.ds{grid-template-columns:1fr}.ds-nav{position:static;height:auto;border-right:0;border-bottom:1px solid var(--border)}.ds-main{padding:24px 16px 80px}}
"""

JS = r"""
/* Tracker data. Claude keeps this up to date (ds_insert.py, ds_track.py).
   "item-id": {"status": "todo|old|review|updated", "figma": "done|partial", "review": "<review page url>", "note": "..."}
   Items not listed use their heading's data-ds-default. */
var DS_STATUS = {
};
(function(){
  var label={old:'Old',todo:'To do',review:'In review',updated:'Updated'};
  function info(id,def){var v=DS_STATUS[id];if(typeof v==='string')v={status:v};v=v||{};return {status:v.status||def||'todo',figma:v.figma||'',review:v.review||'',note:v.note||''};}
  var items=[].slice.call(document.querySelectorAll('[data-ds-item]')).map(function(h){
    var sec=h.getAttribute('data-ds-sec'),secEl=document.getElementById(sec);
    var d=info(h.getAttribute('data-ds-item'),h.getAttribute('data-ds-default'));
    d.id=h.getAttribute('data-ds-item');d.sec=sec;d.el=h;
    d.title=h.textContent.trim();
    d.secTitle=secEl&&secEl.querySelector('h2')?secEl.querySelector('h2').textContent.trim():sec;
    d.group=secEl&&secEl.querySelector('.ds-eyebrow')?secEl.querySelector('.ds-eyebrow').textContent.trim():'';
    return d;
  });
  var bySec={};
  items.forEach(function(d){
    var h=d.el;h.setAttribute('data-ds-st',d.status);
    var m=document.createElement('span');m.className='ds-mark';m.setAttribute('data-st',d.status);m.textContent=label[d.status]||d.status;h.appendChild(m);
    (bySec[d.sec]=bySec[d.sec]||[]).push(d.status);
    if(d.status==='review'&&d.review){var t=h.nextElementSibling;
      if(t&&t.classList.contains('ds-todo')){t.innerHTML='In review. <a href="'+encodeURI(d.review)+'" target="_blank" rel="noopener">Open the review page &rarr;</a>';}}
  });
  function secState(l){var u=l.filter(function(x){return x==='updated'}).length,r=l.indexOf('review')>-1;
    return {u:u,n:l.length,st:u===l.length&&l.length?'updated':(u>0?'progress':(r?'review':(l.indexOf('old')>-1?'old':'todo')))};}
  document.querySelectorAll('[data-ds-group]').forEach(function(h){
    var r=secState(bySec[h.getAttribute('data-ds-group')]||[]);
    var m=document.createElement('span');m.className='ds-mark';m.setAttribute('data-st',r.st);
    m.textContent=r.st==='progress'?(r.u+' of '+r.n+' updated'):(label[r.st]||r.st);h.appendChild(m);
  });
  document.querySelectorAll('[data-nav-sec]').forEach(function(a){
    var l=bySec[a.getAttribute('data-nav-sec')];if(!l)return;var r=secState(l),el=a.querySelector('.ds-nav-st');
    el.setAttribute('data-st',r.st);el.textContent=l.length>1?(r.u+'/'+r.n):(label[r.st]||r.st);
  });
  var n=items.length,cnt=function(f){return items.filter(f).length};
  var u=cnt(function(d){return d.status==='updated'}),rv=cnt(function(d){return d.status==='review'}),fg=cnt(function(d){return d.figma==='done'});
  function set(id,v){var e=document.getElementById(id);if(e)e.textContent=v;}
  set('ds-upd-n',u);set('ds-all-n',n);set('ds-rev-n',rv);set('ds-fig-n',fg);
  var bar=document.getElementById('ds-upd-bar');if(bar)bar.style.width=(n?u/n*100:0)+'%';

  /* tracker table */
  var box=document.getElementById('tk-body');if(!box)return;
  var filters=[['all','All',function(){return true}],['todo','To do',function(d){return d.status==='todo'}],['old','Old',function(d){return d.status==='old'}],
    ['review','In review',function(d){return d.status==='review'}],['updated','Updated',function(d){return d.status==='updated'}],
    ['nofigma','Not in Figma',function(d){return d.figma!=='done'}]].filter(function(f){return f[0]!=='old'||cnt(f[2])>0});
  var cur='all',q='';
  var fb=document.getElementById('tk-filters');
  fb.innerHTML=filters.map(function(f){return '<button type="button" class="tk-f" data-f="'+f[0]+'" aria-pressed="'+(f[0]===cur)+'">'+f[1]+'<span>'+cnt(f[2])+'</span></button>'}).join('');
  fb.addEventListener('click',function(e){var b=e.target.closest('.tk-f');if(!b)return;cur=b.getAttribute('data-f');
    [].forEach.call(fb.children,function(x){x.setAttribute('aria-pressed',x===b)});draw();});
  document.getElementById('tk-q').addEventListener('input',function(e){q=e.target.value.toLowerCase();draw();});
  function esc(t){var d=document.createElement('div');d.textContent=t;return d.innerHTML;}
  function draw(){
    var f=filters.filter(function(x){return x[0]===cur})[0][2],rows=[],g=null;
    items.filter(f).filter(function(d){return !q||(d.title+' '+d.secTitle+' '+d.note).toLowerCase().indexOf(q)>-1}).forEach(function(d){
      if(d.group!==g){g=d.group;rows.push('<tr class="tk-g"><td colspan="5">'+esc(g)+'</td></tr>');}
      rows.push('<tr><td><a href="#'+esc(d.id)+'">'+esc(d.title)+'</a>'+(d.secTitle!==d.title?' <span class="tk-sec">· '+esc(d.secTitle)+'</span>':'')+'</td>'
        +'<td><span class="ds-mark" data-st="'+d.status+'">'+(label[d.status]||d.status)+'</span></td>'
        +'<td>'+(d.review?'<a class="tk-rv" href="'+encodeURI(d.review)+'" target="_blank" rel="noopener">Review page &#8599;</a>':'<span class="tk-sec">–</span>')+'</td>'
        +'<td><span class="tk-fg" data-f="'+d.figma+'">'+(d.figma==='done'?'✓ In Figma':d.figma==='partial'?'Partly':'–')+'</span></td>'
        +'<td class="tk-note">'+esc(d.note)+'</td></tr>');
    });
    box.innerHTML=rows.length?rows.join(''):'<tr><td colspan="5" class="tk-empty">Nothing here.</td></tr>';
  }
  draw();
})();
"""


def placeholder(item, ref):
    if item.get("status") == "old":
        link = ""
        if ref and item.get("ref"):
            link = f' <a href="{E(ref["href"] + item["ref"])}" target="_blank" rel="noopener">See it in {E(ref["label"])} →</a>'
        return f'<div class="ds-todo">The existing version has not been redone yet.{link}</div>'
    return '<div class="ds-todo">Not built yet. It appears here once its review is approved.</div>'


def build(cfg):
    ref = cfg.get("reference")
    nav, main, grp_prev = [], [], None
    for s in cfg["sections"]:
        if s["group"] != grp_prev:
            nav.append(f'<div class="grp">{E(s["group"])}</div>'); grp_prev = s["group"]
        nav.append(f'<a href="#{E(s["id"])}" data-nav-sec="{E(s["id"])}"><span class="ds-nav-label">{E(s.get("nav", s["title"]))}</span><span class="ds-nav-st"></span></a>')
        lede = f'<p class="ds-lede">{E(s["lede"])}</p>' if s.get("lede") else ""
        if s.get("items"):
            body = "".join(
                f'<h3 id="{E(i["id"])}" data-ds-item="{E(i["id"])}" data-ds-sec="{E(s["id"])}" data-ds-default="{E(i.get("status", "todo"))}">{E(i["title"])}</h3>'
                + placeholder(i, ref) for i in s["items"])
            main.append(f'<section id="{E(s["id"])}"><div class="ds-eyebrow">{E(s["group"])}</div><h2 data-ds-group="{E(s["id"])}">{E(s["title"])}</h2>{lede}{body}</section>')
        else:
            main.append(f'<section id="{E(s["id"])}"><div class="ds-eyebrow">{E(s["group"])}</div>'
                        f'<h2 data-ds-item="{E(s["id"])}" data-ds-sec="{E(s["id"])}" data-ds-default="{E(s.get("status", "todo"))}">{E(s["title"])}</h2>{lede}{placeholder(s, ref)}</section>')
    ref_html = f'<p class="ds-note">Reference: <a class="ds-ref" href="{E(ref["href"])}" target="_blank" rel="noopener">{E(ref["label"])}</a></p>' if ref else ""
    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(cfg["project"])} Design System</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@200..800&family=JetBrains+Mono:wght@400&display=swap">
{font_face()}
<style id="ds-base">{CSS}</style>
</head>
<body>
<div class="ds">
<aside class="ds-nav"><div class="ds-brand">{E(cfg["project"])} design system</div><div class="ds-sub">{E(cfg.get("subtitle", ""))}</div>
<a class="ds-status-box" href="#tracker"><div class="ds-status-count"><b id="ds-upd-n">0</b> of <span id="ds-all-n">0</span> updated</div><div class="ds-status-bar"><span id="ds-upd-bar"></span></div>
<div class="ds-status-sub"><span>In review <b id="ds-rev-n">0</b></span><span>In Figma <b id="ds-fig-n">0</b></span></div>
<div class="ds-legend"><span class="ds-mark" data-st="todo">To do</span>{'<span class="ds-mark" data-st="old">Old</span>' if ref else ''}<span class="ds-mark" data-st="review">In review</span><span class="ds-mark" data-st="updated">Updated</span></div>
<span class="ds-status-open">Open the tracker →</span></a>
<nav><a href="#intro">About this page</a><a href="#tracker">Tracker</a>{"".join(nav)}</nav>
<button type="button" class="ds-theme" onclick="document.documentElement.classList.toggle('dark')">Switch light / dark</button></aside>
<main class="ds-main">
<section id="intro"><div class="ds-eyebrow">{E(cfg["project"])}</div><h1>Design system</h1><p class="ds-lede">{E(cfg.get("intro", "Tokens, components and patterns, each added here once its review is approved."))}</p>{ref_html}</section>
<section id="tracker"><div class="ds-eyebrow">Progress</div><h2>Tracker</h2><p class="ds-lede">Everything the design system needs, where each piece stands, and whether it is in Figma. Claude updates this as each step happens.</p>
<div class="tk-bar"><div id="tk-filters" style="display:contents"></div><input id="tk-q" class="tk-q" type="search" placeholder="Search items or notes" aria-label="Search the tracker"></div>
<div class="tk-wrap"><table class="tk"><thead><tr><th>Item</th><th>Status</th><th>Review</th><th>Figma</th><th>Notes</th></tr></thead><tbody id="tk-body"></tbody></table></div></section>
{"".join(main)}
</main>
</div>
<script id="ds-status">{JS}</script>
</body>
</html>
"""


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cfg = json.load(open(sys.argv[1], encoding="utf-8"))
    from ds_search import add as add_search  # search box in the left panel
    open(sys.argv[2], "w", encoding="utf-8").write(add_search(build(cfg)))
    print(sys.argv[2])
