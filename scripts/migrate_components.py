"""
migrate_components — copy the components of an existing HTML design system into the default design system
structure (assets/starter-structure.json; new page with left panel and tracker), as they are.
Intake ds_start = "Default design system structure + copy my components into it".

    python3 migrate_components.py plan  <old-ds.html> <structure.json> --project "Northwind"
                                        [--into starter | --into other-structure.json | --own-structure] [--wait 1500]
    python3 migrate_components.py apply <structure.json> <ds.html>

plan   Opens the old page in headless Chrome (so pages that build themselves with JavaScript work too)
       and reads it: every h2 is a section, every h3 under it a part. Parts whose titles share the text
       before " — " (e.g. "Button — Variant=Default", "Button — Live") become ONE item ("Button").
       A section with no h3 becomes a single item. Headings inside an already captured block (product
       markup in specimens) are ignored.
       Then (default --into starter) every item is placed in the basic design system: it merges into the
       default item its title starts with (Button → Buttons / Button, Checkbox → Form controls / Checkbox,
       radio and switch), else it's added as a NEW item in the best-matching section, else in "More
       components". Default items that get nothing stay To do (= what the old system is missing).
       --own-structure keeps the old page's sections instead. Writes:
         structure.json          for ds_skeleton.py: sections + items, status "old", each item with
                                 "migrate": [part numbers]. Review it with the person: rename, regroup,
                                 move items between sections (the parts travel with the item).
         structure.parts.json    the parts' rendered HTML + the old page's CSS (fonts kept separately).
       Prints the list to show the person.

apply  After ds_skeleton.py has built ds.html from the reviewed structure.json: puts each item's parts
       into its slot with ds_insert.py (--no-mark, so it stays "Old"), under a short note "Moved from the
       existing design system as it was. Not reviewed yet." (items whose status is "updated" — approved
       as they are, e.g. already built from the source of truth — get "Approved as it is." instead).
       Isolation: each item renders inside <ds-legacy>, a shadow root that carries the old page's CSS
       (with :root / html / body turned into :host). Old styles can't leak into the new page and the new
       page's styles can't reach the old blocks. Fonts (@font-face) go in the page head.
       What doesn't come over: the old page's JavaScript (live demos turn static; CSS hover still works).
       They come back as each component goes through its review and is inserted for real (ds_insert
       replaces the block).

Run apply again after changing structure.json: blocks are replaced, not duplicated.
"""
import html as H, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from browser_check import chrome, staged  # noqa: E402

EXTRACT = r"""
(async()=>{await wait(%d);
// form state set by script lives in properties, not attributes: write it down so the copy keeps it
document.querySelectorAll('input').forEach(i=>{if(i.checked)i.setAttribute('checked','');else i.removeAttribute('checked');
  if(i.indeterminate)i.setAttribute('data-indeterminate','');if(i.type!=='checkbox'&&i.type!=='radio'&&i.value)i.setAttribute('value',i.value);
  if(i.disabled)i.setAttribute('disabled','')});
document.querySelectorAll('textarea').forEach(t=>{t.textContent=t.value});
document.querySelectorAll('option').forEach(o=>{if(o.selected)o.setAttribute('selected','');else o.removeAttribute('selected')});
const ownText=h=>{let s='';for(const n of h.childNodes){if(n.nodeType===3)s+=n.textContent;
  else if(['B','STRONG','EM','I','CODE','SPAN'].includes(n.nodeName)&&!n.querySelector('div,p'))s+=n.textContent;else break}
  s=s.replace(/\s+/g,' ').trim();return s||h.textContent.replace(/\s+/g,' ').trim().slice(0,60)};
const stop=n=>/^H[12]$/.test(n.tagName)||n.tagName==='H3'||!!n.querySelector('h1,h2,h3');
const walk=start=>{let a=start;while(!a.nextElementSibling&&a.parentElement&&a.parentElement!==document.body)a=a.parentElement;
  const out=[];let n=a.nextElementSibling;while(n&&!stop(n)){out.push(n);n=n.nextElementSibling}return out};
const clean=el=>{const c=el.cloneNode(true);c.querySelectorAll('script').forEach(s=>s.remove());return c.outerHTML};
const captured=[];const inCaptured=h=>captured.some(e=>e.contains(h));
const out={sections:[],parts:[],css:'',fonts:''};let sec=null;
for(const h of document.querySelectorAll('h2,h3')){
  if(inCaptured(h)||h.closest('nav,aside,header'))continue;
  const blk=walk(h);
  if(h.tagName==='H2'){sec={title:ownText(h),intro:blk.map(clean).join(''),parts:[]};out.sections.push(sec);blk.forEach(e=>captured.push(e));continue}
  if(!sec){sec={title:'Components',intro:'',parts:[]};out.sections.push(sec)}
  out.parts.push({title:ownText(h),html:clean(h)+blk.map(clean).join('')});sec.parts.push(out.parts.length-1);blk.forEach(e=>captured.push(e))}
const mapSel=s=>s.split(',').map(x=>{x=x.trim();const m=x.match(/^((?::root|html|body)(?:[.#:\[][^\s>+~]*)?\s*)+/);
  if(!m)return x;const rest=x.slice(m[0].length).trim();const mods=(m[0].match(/(?:html|body|:root)((?:[.#\[][^\s>+~]*))/g)||[]).join('').replace(/html|body|:root/g,'');
  return ':host'+(mods?'('+mods+')':'')+(rest?' '+rest:'')}).join(', ');
const txt=r=>{if(r.type===CSSRule.IMPORT_RULE)return '';
  if(r.selectorText!==undefined&&r.style)return mapSel(r.selectorText)+'{'+r.style.cssText+'}';
  if(r.cssRules&&r.conditionText!==undefined){const k=r.type===CSSRule.MEDIA_RULE?'@media ':'@supports ';return k+r.conditionText+'{'+[...r.cssRules].map(txt).join('')+'}'}
  return r.cssText};
for(const ss of document.styleSheets){let rules;try{rules=ss.cssRules}catch(e){continue}
  for(const r of rules){if(r.type===CSSRule.FONT_FACE_RULE)out.fonts+=r.cssText+'\n';else out.css+=txt(r)+'\n'}}
window.__out=out})();
"""

RUNTIME = """<style id="ds-legacy-fonts">%s</style>
<style id="ds-legacy-style">ds-legacy{display:block;overflow-x:auto;margin-top:8px;padding:4px 20px 20px;border-radius:12px;box-shadow:inset 0 0 0 1px var(--border,rgba(0,0,0,.08))}
.ds-legacy-note{margin:0 0 8px;font-size:12px;color:var(--text-2,#666)}</style>
<script type="text/plain" id="ds-legacy-css">%s</script>
<script id="ds-legacy-js">(()=>{let sheet=null;
const go=()=>{if(customElements.get('ds-legacy'))return;
customElements.define('ds-legacy',class extends HTMLElement{connectedCallback(){if(this.shadowRoot)return;
const t=this.querySelector('template');if(!t)return;
if(!sheet){sheet=new CSSStyleSheet();try{sheet.replaceSync(document.getElementById('ds-legacy-css').textContent)}catch(e){}}
const r=this.attachShadow({mode:'open'});r.adoptedStyleSheets=[sheet];r.append(t.content.cloneNode(true))}})};
document.readyState==='loading'?document.addEventListener('DOMContentLoaded',go):go()})();</script>
"""


def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:40].strip("-") or "item"


FOUNDATION = re.compile(r"colou?r|typograph|type\b|font|radius|spacing|shadow|elevation|icon|motion|grid|token|shape", re.I)


def plan(old, out, project, wait, into="starter"):
    js = EXTRACT % wait
    js_full = ("window.__out=undefined;" + js +
               ";(async()=>{for(let i=0;i<200&&window.__out===undefined;i++)await wait(50);"
               "const p=document.createElement('pre');p.id='__out';p.textContent=JSON.stringify(window.__out||null);document.body.appendChild(p)})();")
    tmp = staged(old, js_full)  # injects the browser_check helpers (wait) + our script
    try:
        r = subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--virtual-time-budget=15000",
                            "--allow-file-access-from-files", "--dump-dom", "file://" + tmp],
                           capture_output=True, text=True, timeout=180)
    finally:
        os.remove(tmp)
    m = re.search(r'<pre id="__out">([\s\S]*?)</pre>', r.stdout)
    if not m:
        sys.exit("Could not read the page. stderr: " + r.stderr[-400:])
    data = json.loads(H.unescape(m.group(1)))
    if not data:
        sys.exit("The page gave no result.")
    used, sections = set(), []

    def uid(s):
        b = slug(s)
        i, u = 2, b
        while u in used:
            u = f"{b}-{i}"; i += 1
        used.add(u)
        return u

    parts = data["parts"]
    for s in data["sections"]:
        sid = uid(s["title"])
        group = "Foundations" if FOUNDATION.search(s["title"]) else "Components"
        sec = {"id": sid, "group": group, "title": s["title"]}
        if s["intro"].strip():
            parts.append({"title": s["title"] + " (intro)", "html": s["intro"]})
            intro_idx = len(parts) - 1
        else:
            intro_idx = None
        groups = {}
        for i in s["parts"]:
            key = re.split(r"\s+[—–]\s+", parts[i]["title"])[0].strip() or parts[i]["title"]
            key = re.sub(r"\s*\((?:live|static)\b[^)]*\)\s*$", "", key, flags=re.I) or key
            groups.setdefault(key, []).append(i)
        if not groups:
            sec["status"] = "old"
            sec["migrate"] = [intro_idx] if intro_idx is not None else []
        else:
            items = []
            for k, idx in groups.items():
                items.append({"id": uid(sid + "-" + k), "title": k, "status": "old", "migrate": idx})
            if intro_idx is not None:
                items.insert(0, {"id": uid(sid + "-overview"), "title": "Overview", "status": "old", "migrate": [intro_idx]})
            sec["items"] = items
        sections.append(sec)
    if into:
        sections = map_into(sections, into, used)
    structure = {"project": project, "subtitle": "Design system · components moved from the existing page",
                 "intro": "Everything from the existing design system, in the new structure. Items marked Old are shown as they were; each becomes Updated after its review.",
                 "reference": {"label": "the existing design system", "href": "file://" + os.path.abspath(old)},
                 "sections": sections}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(structure, f, ensure_ascii=False, indent=1)
    side = re.sub(r"\.json$", "", out) + ".parts.json"
    with open(side, "w", encoding="utf-8") as f:
        json.dump({"parts": parts, "css": data["css"], "fonts": data["fonts"]}, f, ensure_ascii=False)
    n_items = 0
    for s in sections:
        its = s.get("items") or []
        n_items += len(its) or 1
        def lab(i):
            if not i.get("migrate"):
                return f"{i['title']} (to do)"
            src = i.get("from") or []
            got = f" ← {', '.join(src)}" if src and src != [i["title"]] else ""
            return f"{i['title']}{' NEW' if i.get('added') else ''}{got}"
        body = ", ".join(lab(i) for i in its) if its else lab(s)
        print(f"  [{s['group']}] {s['title']}: {body}")
    print(f"{len(sections)} sections, {n_items} items, {len(parts)} parts -> {out} (+ {os.path.basename(side)})")


def _best(title, cands):
    """The candidate whose `match` hits earliest in the title (then longest). None if nothing hits."""
    best, key = None, None
    for c in cands:
        if not c.get("match"):
            continue
        m = re.search(c["match"], title, re.I)
        if m:
            k = (m.start(), -len(m.group(0)))
            if key is None or k < key:
                best, key = c, k
    return best, (key[0] if key else None)


def map_into(old_sections, into, used):
    """Place the old page's items into a target structure (default: the skill's basic design system).
    An old item merges into the target item its title STARTS with (Button → Buttons/Button); otherwise it
    is added as a new item in the best-matching section; with no match at all it goes to "More components".
    Target items that get nothing stay To do, which shows what the old system is missing."""
    path = os.path.join(os.path.dirname(HERE), "assets", "starter-structure.json") if into == "starter" else into
    st = json.load(open(path, encoding="utf-8"))
    tgt = st["sections"]
    for s in tgt:
        used.add(s["id"])
        for i in s.get("items", []):
            used.add(i["id"])

    def uid(s):
        b = slug(s)
        n, u = 2, b
        while u in used:
            u = f"{b}-{n}"; n += 1
        used.add(u)
        return u

    more = None

    def put(sec, title, mig):
        if not sec.get("items"):
            m = re.search(sec.get("match", "$^"), title, re.I)
            if m and m.start() == 0 and not sec.get("migrate"):
                sec["migrate"] = list(mig); sec["status"] = "old"; sec.setdefault("from", []).append(title)
                return
            sec["items"] = []
            if sec.get("migrate"):  # the section was one item; make that its first item
                src = sec.pop("from", [])
                name = src[0] if len(src) == 1 else sec["title"]
                sec["items"].append({"id": uid(sec["id"] + "-" + name), "title": name, "status": "old",
                                     "migrate": sec.pop("migrate"), "from": src})
                sec.pop("status", None)
        it, pos = _best(title, sec["items"])
        if it and pos == 0:
            it.setdefault("migrate", []).extend(mig); it["status"] = "old"; it.setdefault("from", []).append(title)
        else:
            sec["items"].append({"id": uid(sec["id"] + "-" + title), "title": title, "status": "old",
                                 "migrate": list(mig), "from": [title], "added": True})

    for os_ in old_sections:
        smatch, _ = _best(os_["title"], tgt)
        entries = [(i["title"], i["migrate"]) for i in os_.get("items", [])] or [(os_["title"], os_.get("migrate", []))]
        for title, mig in entries:
            if not mig:
                continue
            sec = smatch or _best(title, tgt)[0]
            if sec is None:
                if more is None:
                    more = {"id": uid("more-components"), "group": "Components", "title": "More components", "items": []}
                    tgt.append(more)
                sec = more
            put(sec, title, mig)
    for s in tgt:  # keep the files tidy: matching rules aren't needed after mapping
        s.pop("match", None)
        for i in s.get("items", []):
            i.pop("match", None)
            i.setdefault("status", "todo")
        if not s.get("items"):
            s.setdefault("status", "todo")
    return tgt


def apply(structure_path, ds):
    st = json.load(open(structure_path, encoding="utf-8"))
    side = re.sub(r"\.json$", "", structure_path) + ".parts.json"
    pk = json.load(open(side, encoding="utf-8"))
    parts = pk["parts"]
    page = open(ds, encoding="utf-8").read()
    page = re.sub(r'<style id="ds-legacy-fonts">[\s\S]*?<script id="ds-legacy-js">[\s\S]*?</script>\n?', "", page)
    css = pk["css"].replace("</script", "<\\/script")
    fonts = pk["fonts"].replace("</style", "<\\/style")
    page = page.replace("</head>", RUNTIME % (fonts, css) + "</head>", 1)
    with open(ds, "w", encoding="utf-8") as f:
        f.write(page)
    todo = []
    for s in st["sections"]:
        if s.get("items"):
            todo += [(i["id"], i.get("migrate", []), i.get("status")) for i in s["items"]]
        else:
            todo.append((s["id"], s.get("migrate", []), s.get("status")))
    done = 0
    with tempfile.TemporaryDirectory() as d:
        for item, idx, status in todo:
            if not idx:
                continue
            body = "".join(parts[i]["html"] for i in idx if 0 <= i < len(parts))
            note = ("Approved as it is. Copied from the existing design system." if status == "updated"
                    else "Moved from the existing design system as it was. Not reviewed yet.")
            block = (f'<p class="ds-legacy-note">{note}</p>'
                     f'<ds-legacy><template>{body}</template></ds-legacy>')
            p = os.path.join(d, item + ".html")
            open(p, "w", encoding="utf-8").write(block)
            r = subprocess.run([sys.executable, os.path.join(HERE, "ds_insert.py"), ds, "--item", item,
                                "--prefix", "lg", "--html", p, "--no-mark"], capture_output=True, text=True)
            if r.returncode != 0:
                print(f"  ! {item}: {(r.stderr or r.stdout).strip()[-300:]}")
            else:
                done += 1
    bak = re.sub(r"\.html$", ".bak.html", ds)
    print(f"Moved {done} items into {ds}. Screenshot it with browser_check.py and check a few items against the old page.")
    if os.path.exists(bak):
        print(f"(ds_insert left a backup: {bak})")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 3 or a[0] not in ("plan", "apply"):
        sys.exit(__doc__)
    if a[0] == "plan":
        proj = a[a.index("--project") + 1] if "--project" in a else "Design system"
        w = int(a[a.index("--wait") + 1]) if "--wait" in a else 1500
        into = None if "--own-structure" in a else (a[a.index("--into") + 1] if "--into" in a else "starter")
        plan(a[1], a[2], proj, w, into)
    else:
        apply(a[1], a[2])
