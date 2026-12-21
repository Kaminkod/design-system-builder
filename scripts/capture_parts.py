"""
capture_parts — take real, rendered pieces of a prototype (HTML) so a review page can show them exactly as built.

    python3 capture_parts.py <page.html> <out.json> --part name=selector[@query][#n] [--part …] [--wait 2500] [--size 1512x900]

  name       your label for the piece (e.g. user-message)
  selector   a CSS selector; the first match is taken (or the n-th with #n, 0-based; #all takes every match)
  @query     a query string for that capture, e.g. @frame=3 (the page is loaded once per distinct query)

Opens the page in headless Chrome (scripts run, so pages that build themselves work), waits, then saves each
piece's outerHTML (form state written into attributes, scripts removed) and the page's CSS once, with
:root / html / body turned into :host so it works inside a shadow root (same as migrate_components.py).

out.json: {"parts": {name: [html, …]}, "css": "…", "fonts": "…"}
In a review page, render a piece inside <ds-legacy><template>…</template></ds-legacy> (the runtime is
legacy_runtime() below) so the prototype's CSS can't clash with the page. Live JavaScript doesn't come along:
pieces are static; CSS hover still works. Link to the prototype for behaviour.
"""
import html as H, json, os, re, subprocess, sys, tempfile
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from browser_check import chrome  # noqa: E402

COLLECT = r"""<script>setTimeout(()=>{
document.querySelectorAll('input').forEach(i=>{if(i.checked)i.setAttribute('checked','');else i.removeAttribute('checked');if(i.type!=='checkbox'&&i.type!=='radio'&&i.value)i.setAttribute('value',i.value)});
document.querySelectorAll('textarea').forEach(t=>{t.textContent=t.value});
const W=%s;const parts={};
const clean=e=>{const c=e.cloneNode(true);c.querySelectorAll('script').forEach(s=>s.remove());return c.outerHTML};
for(const [name,sel,n] of W){let els=[...document.querySelectorAll(sel)];
  if(n==='all'){parts[name]=els.map(clean)}else{const e=els[+n||0];parts[name]=e?[clean(e)]:[]}}
const mapSel=s=>s.split(',').map(x=>{x=x.trim();const m=x.match(/^((?::root|html|body)(?:[.#:\[][^\s>+~]*)?\s*)+/);
  if(!m)return x;const rest=x.slice(m[0].length).trim();const mods=(m[0].match(/(?:html|body|:root)((?:[.#\[][^\s>+~]*))/g)||[]).join('').replace(/html|body|:root/g,'');
  return ':host'+(mods?'('+mods+')':'')+(rest?' '+rest:'')}).join(', ');
const txt=r=>{if(r.type===CSSRule.IMPORT_RULE)return '';
  if(r.selectorText!==undefined&&r.style)return mapSel(r.selectorText)+'{'+r.style.cssText+'}';
  if(r.cssRules&&r.conditionText!==undefined){const k=r.type===CSSRule.MEDIA_RULE?'@media ':'@supports ';return k+r.conditionText+'{'+[...r.cssRules].map(txt).join('')+'}'}
  return r.cssText};
let css='',fonts='';for(const ss of document.styleSheets){let rules;try{rules=ss.cssRules}catch(e){continue}
  for(const r of rules){if(r.type===CSSRule.FONT_FACE_RULE)fonts+=r.cssText+'\n';else css+=txt(r)+'\n'}}
const p=document.createElement('pre');p.id='__out';p.textContent=JSON.stringify({parts,css,fonts});document.body.appendChild(p)},%d)</script>"""


def legacy_runtime(css, fonts):
    """<style>/<script> block that defines <ds-legacy> (shadow root + the captured CSS). Put it in the page once."""
    css = css.replace("</script", "<\\/script")
    return (f'<style id="ds-legacy-fonts">{fonts}</style>'
            '<style>ds-legacy{display:block;background:transparent!important}</style>'
            f'<script type="text/plain" id="ds-legacy-css">{css}</script>'
            "<script>(()=>{let sheet=null;const go=()=>{if(customElements.get('ds-legacy'))return;"
            "customElements.define('ds-legacy',class extends HTMLElement{connectedCallback(){if(this.shadowRoot)return;"
            "const t=this.querySelector('template');if(!t)return;if(!sheet){sheet=new CSSStyleSheet();"
            "try{sheet.replaceSync(document.getElementById('ds-legacy-css').textContent)}catch(e){}}"
            "const r=this.attachShadow({mode:'open'});r.adoptedStyleSheets=[sheet];r.append(t.content.cloneNode(true))}})};"
            "document.readyState==='loading'?document.addEventListener('DOMContentLoaded',go):go()})();</script>")


def runtime_js(css, fonts, tag="cap-part"):
    """Pure JavaScript version of legacy_runtime(): defines <tag> (shadow root + the captured CSS) and adds the
    @font-face rules to the page. Use it with review_kit's r.js(), so ds_insert.py carries it into the DS page.
    Give each capture its own tag so two prototypes' CSS never mix."""
    return ("(()=>{if(customElements.get(%s))return;const css=%s,fonts=%s;"
            "if(fonts){const f=document.createElement('style');f.textContent=fonts;document.head.appendChild(f)}"
            "const st=document.createElement('style');st.textContent=%s+'{display:block;background:transparent!important}';document.head.appendChild(st);"
            "let sheet=null;customElements.define(%s,class extends HTMLElement{connectedCallback(){if(this.shadowRoot)return;"
            "const t=this.querySelector('template');if(!t){requestAnimationFrame(()=>this.connectedCallback());return}"
            "if(!sheet){sheet=new CSSStyleSheet();try{sheet.replaceSync(css)}catch(e){}}"
            "const r=this.attachShadow({mode:'open'});r.adoptedStyleSheets=[sheet];r.append(t.content.cloneNode(true))}})})();"
            ) % (json.dumps(tag), json.dumps(css).replace("</", "<\\/"), json.dumps(fonts).replace("</", "<\\/"), json.dumps(tag), json.dumps(tag))


def piece(inner, bg="transparent", width=None, pad=24, tag="ds-legacy"):
    """A captured piece inside <ds-legacy>, on a background, with pinned pieces (position absolute/fixed in the
    prototype) put back into normal flow so they show inside their box."""
    style = f"background:{bg};padding:{pad}px;border-radius:12px;" + (f"width:{width}px;" if width else "")
    unpin = ("<style>.cap-wrap>*{position:relative!important;inset:auto!important;left:auto!important;right:auto!important;"
             "top:auto!important;bottom:auto!important;transform:none!important;translate:none!important}</style>")
    return f'<{tag}><template>{unpin}<div class="cap-wrap" style="{style}">{inner}</div></template></{tag}>'


def capture(page, wants, wait=2500, size="1512x900"):
    """wants: list of (name, selector, n, query). Returns {parts, css, fonts}."""
    by_q = OrderedDict()
    for name, sel, n, q in wants:
        by_q.setdefault(q, []).append([name, sel, n])
    src = open(page, encoding="utf-8").read()
    w, h = size.split("x")
    result = {"parts": {}, "css": "", "fonts": ""}
    for q, ws in by_q.items():
        inj = COLLECT % (json.dumps(ws), wait)
        staged = src.replace("</body>", inj + "</body>") if "</body>" in src else src + inj
        fd, tmp = tempfile.mkstemp(suffix=".html", prefix=".capture-", dir=os.path.dirname(os.path.abspath(page)))
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(staged)
        try:
            url = "file://" + tmp + (("?" + q) if q else "")
            r = subprocess.run([chrome(), "--headless=new", "--disable-gpu", f"--window-size={w},{h}",
                                f"--virtual-time-budget={wait + 4000}", "--allow-file-access-from-files", "--dump-dom", url],
                               capture_output=True, text=True, timeout=180)
        finally:
            os.remove(tmp)
        m = re.search(r'<pre id="__out">([\s\S]*?)</pre>', r.stdout)
        if not m:
            sys.exit(f"capture failed for ?{q}: {r.stderr[-300:]}")
        d = json.loads(H.unescape(m.group(1)))
        result["parts"].update(d["parts"])
        if not result["css"]:
            result["css"], result["fonts"] = d["css"], d["fonts"]
    return result


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 3 or "--part" not in a:
        sys.exit(__doc__)
    page, out = a[0], a[1]
    wants = []
    for i, x in enumerate(a):
        if x == "--part":
            name, rest = a[i + 1].split("=", 1)
            q = ""
            if "@" in rest:
                rest, q = rest.rsplit("@", 1)
            n = "0"
            if re.search(r"#(\d+|all)$", rest):
                rest, n = rest.rsplit("#", 1)
            wants.append((name, rest, n, q))
    wait = int(a[a.index("--wait") + 1]) if "--wait" in a else 2500
    size = a[a.index("--size") + 1] if "--size" in a else "1512x900"
    res = capture(page, wants, wait, size)
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    for k, v in res["parts"].items():
        print(f"  {k}: {len(v)} piece(s){'' if v else '  ← NOT FOUND'}")
    print(out)
