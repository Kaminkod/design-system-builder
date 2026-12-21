"""
ds_search — the search box in the design system page's left panel (above the navigation).

    python3 ds_search.py <ds.html>          add it, or update it in place (idempotent)

Typing searches every section and item title on the page (h2 / h3 with data-ds-item or data-ds-group),
case-insensitive, and shows the matches as links in place of the navigation (section name under each).
Enter jumps to the first match; Esc or clearing the box brings the navigation back. "/" focuses the box
when you're not typing elsewhere. ds_skeleton.py adds it to new pages.
"""
import re, sys

CSS = """
.ds-search{position:relative;margin:10px 0 2px}
.ds-search input{width:100%;box-sizing:border-box;height:34px;padding:0 30px 0 32px;border:1px solid var(--border);border-radius:8px;background:var(--band,transparent);
  font:inherit;font-size:13px;color:var(--foreground)}
.ds-search input::placeholder{color:var(--muted-foreground)}
.ds-search input:focus{outline:none;border-color:var(--border-strong);box-shadow:0 0 0 3px color-mix(in srgb,var(--border-strong) 30%,transparent)}
.ds-search input::-webkit-search-cancel-button{display:none}
.ds-search svg{position:absolute;left:10px;top:50%;translate:0 -50%;width:14px;height:14px;fill:none;stroke:var(--muted-foreground);stroke-width:2;stroke-linecap:round;pointer-events:none}
.ds-search kbd{position:absolute;right:8px;top:50%;translate:0 -50%;font:11px ui-monospace,Menlo,monospace;color:var(--muted-foreground);border:1px solid var(--border);border-radius:4px;padding:0 5px;line-height:16px}
.ds-search input:not(:placeholder-shown)+kbd,.ds-search input:focus+kbd{display:none}
.ds-results{display:flex;flex-direction:column;gap:1px;margin-top:8px}
.ds-results[hidden]{display:none}
.ds-results a{display:flex;flex-direction:column;gap:1px;padding:6px 10px;border-radius:8px;color:var(--foreground-secondary);text-decoration:none;font-size:13px;font-weight:500}
.ds-results a:hover,.ds-results a.is-first{background:var(--band);color:var(--foreground)}
.ds-results a small{font-size:11px;font-weight:400;color:var(--muted-foreground)}
.ds-results mark{background:none;color:var(--foreground);text-decoration:underline;text-underline-offset:2px}
.ds-results .ds-noresult{padding:6px 10px;font-size:13px;color:var(--muted-foreground)}
"""

HTML = ('<div class="ds-search" role="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
        '<input id="ds-q" type="search" placeholder="Search the design system" aria-label="Search the design system" autocomplete="off">'
        '<kbd>/</kbd></div><div class="ds-results" id="ds-results" hidden aria-live="polite"></div>')

JS = r"""(()=>{
const q=document.getElementById('ds-q'),out=document.getElementById('ds-results'),nav=document.querySelector('.ds-nav>nav');if(!q||!out||!nav)return;
const txt=el=>{const c=el.cloneNode(true);c.querySelectorAll('.ds-mark,.ds-st,.ds-badge,[data-st]').forEach(x=>x.remove());return c.textContent.replace(/\s+/g,' ').trim()};
const idx=[];
document.querySelectorAll('section[id]').forEach(s=>{const h=s.querySelector('h2');if(!h)return;const sec=txt(h);
  idx.push({t:sec,sub:'Section',href:'#'+s.id});
  s.querySelectorAll('h3[data-ds-item]').forEach(h3=>idx.push({t:txt(h3),sub:sec,href:'#'+(h3.id||h3.getAttribute('data-ds-item'))}))});
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function run(){const v=q.value.trim().toLowerCase();
  if(!v){out.hidden=true;nav.hidden=false;out.innerHTML='';return}
  const hits=idx.filter(i=>i.t.toLowerCase().includes(v)||i.sub.toLowerCase().includes(v)).slice(0,40);
  nav.hidden=true;out.hidden=false;
  out.innerHTML=hits.length?hits.map((h,k)=>{const i=h.t.toLowerCase().indexOf(v);const name=i<0?esc(h.t):esc(h.t.slice(0,i))+'<mark>'+esc(h.t.slice(i,i+v.length))+'</mark>'+esc(h.t.slice(i+v.length));
    return '<a href="'+h.href+'"'+(k?'':' class="is-first"')+'>'+name+'<small>'+esc(h.sub)+'</small></a>'}).join(''):'<div class="ds-noresult">Nothing matches “'+esc(q.value.trim())+'”</div>'}
q.addEventListener('input',run);
q.addEventListener('keydown',e=>{if(e.key==='Enter'){const a=out.querySelector('a');if(a){location.hash=a.getAttribute('href');}}
  if(e.key==='Escape'){q.value='';run();q.blur()}});
document.addEventListener('keydown',e=>{if(e.key==='/'&&!/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName)&&!document.activeElement.isContentEditable){e.preventDefault();q.focus()}});
})();"""


def add(html):
    html = re.sub(r'<style id="ds-search-css">[\s\S]*?</style>\n?', "", html)
    html = re.sub(r'<script id="ds-search-js">[\s\S]*?</script>\n?', "", html)
    html = re.sub(r'<div class="ds-search" role="search">[\s\S]*?</div><div class="ds-results" id="ds-results" hidden aria-live="polite"></div>', "", html)
    html = html.replace("</head>", f'<style id="ds-search-css">{CSS}</style>\n</head>', 1)
    i = html.find('<aside class="ds-nav">')
    j = html.find("<nav>", i)
    if i < 0 or j < 0:
        sys.exit("no .ds-nav > nav found")
    html = html[:j] + HTML + html[j:]
    k = html.rfind("</body>")
    tag = f'<script id="ds-search-js">{JS}</script>\n'
    html = html[:k] + tag + html[k:] if k >= 0 else html + tag
    return html


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    p = sys.argv[1]
    s = open(p, encoding="utf-8").read()
    open(p, "w", encoding="utf-8").write(add(s))
    print(p)
