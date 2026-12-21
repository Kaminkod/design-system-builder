"""
ds_insert — put an approved component into the design system page (step 4).

    python3 ds_insert.py <ds.html> --item <item-id> --prefix bb [options]

Content sources (combine as needed):
  --from-review <review.html> --sections states,live   take these <section id>s from a review page
                                                        (comment buttons, marks, "new" flags and data-t are stripped)
  --html <block.html>        extra HTML placed before the review sections (spec note, usage text)
  --css <file.css>           CSS for the block (if --from-review is given, the review's component CSS is taken too)
  --js <file.js>             behaviour for live examples

Renaming (avoids clashes with the page's existing styles):
  --rename live=bb-live,q=bb-q   rename classes in the block's HTML, CSS and JS
  Run check_clash.py first to see which names clash.

Structure (when the page has no slot for the item yet):
  --new-section <id> --group "Components" --title "Chat" [--after <section-id>]
  --new-item --section <section-id> --title "Composer" [--after-item <item-id>]

Other:
  --no-mark        don't add the item to DS_STATUS as "updated"
  --dry-run        print what would change, don't write

What it does:
  * The block is wrapped in <div class="ds-block" data-ds-block="<item-id>">. Running again for the same
    item replaces that block, so step 3 → step 4 round trips are safe.
  * On first insert it removes the item's ".ds-todo" placeholder.
  * CSS goes in <style id="<prefix>-css"> in <head>; JS in <script id="<prefix>-js"> before the status script.
    Specimen dark mode: ".nb-scope.dk" in review CSS becomes "html.dark .nb-scope".
  * The tracker (DS_STATUS) marks the item "updated", keeping its review link, Figma state and note.
  * Makes a backup next to the file (<name>.bak.html) before writing.

After inserting: search the page for other placeholders of this component (in patterns and full screens)
and replace them with the approved one, then screenshot with browser_check.py.
"""
import re, sys, shutil, html as _html
from ds_status import load, set_item

# Layout classes that review-page specimens use. Added once to the DS page so moved blocks keep their grid.
# Scoped to .ds-block so they never restyle older content that happens to use the same class names, and wrapped
# in :where() so they carry no extra weight: a component's own padding/overflow (e.g. room for tooltips) wins.
SPECIMEN_KIT = """
:where(.ds-block) .nb-stage{background:var(--stage,transparent);border:1px solid var(--b-default,var(--border));border-radius:12px;padding:20px;overflow-x:auto;margin:0 0 16px}
:where(.ds-block) .rv-grid{display:grid;gap:16px;align-items:center}
:where(.ds-block) .rv-fig{display:flex;flex-direction:column;gap:10px;align-items:flex-start}
:where(.ds-block) .rv-cap{font-size:11px;color:var(--t-tertiary,var(--muted-foreground));line-height:1.45}
:where(.ds-block) .nb-h{font-size:11px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;color:var(--t-tertiary,var(--muted-foreground));display:flex;align-items:center;gap:6px;flex-wrap:wrap}
:where(.ds-block) .nb-rl{font-size:12px;font-weight:600;color:var(--t-primary,var(--foreground));display:flex;flex-direction:column;gap:4px;align-items:flex-start}
:where(.ds-block) .nb-rl small{font-weight:400;color:var(--t-tertiary,var(--muted-foreground))}
:where(.ds-block) :where(button,input,textarea,select){font:inherit;color:inherit}
"""

E = _html.escape


def arg(a, name, default=None):
    return a[a.index(name) + 1] if name in a else default


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def renamer(spec):
    ren = dict(x.split("=", 1) for x in spec.split(",") if "=" in x) if spec else {}

    def css(c):
        for a, b in ren.items():
            c = re.sub(r"\." + re.escape(a) + r"(?![\w-])", "." + b, c)
        return c

    def htm(h):
        def fix(m):
            return 'class="' + " ".join(ren.get(t, t) for t in m.group(1).split()) + '"'
        return re.sub(r'class="([^"]*)"', fix, h)

    def js(j):
        # only touch class names inside string literals, never identifiers (a class called "open" must
        # not rename a variable called open)
        def in_str(m):
            q, body = m.group(1), m.group(2)
            for a, b in ren.items():
                body = re.sub(r"(?<![\w-])" + re.escape(a) + r"(?![\w-])", b, body)
            return q + body + q
        return re.sub(r"(['\"`])((?:\\.|(?!\1).)*)\1", in_str, j)
    return css, htm, js


def from_review(review, sec_ids):
    r = read(review)
    parts = []
    for sid in sec_ids:
        m = re.search(rf'<section id="{re.escape(sid)}"[^>]*>', r)
        if not m:
            sys.exit(f"section #{sid} not found in {review}")
        # match the section's own </section> by depth: specimens often contain <section> elements themselves
        depth, end = 1, None
        for tk in re.finditer(r"<section\b[^>]*>|</section>", r[m.end():]):
            depth += -1 if tk.group(0) == "</section>" else 1
            if depth == 0:
                end = m.end() + tk.start(); break
        if end is None:
            sys.exit(f"section #{sid} in {review} is not closed")
        inner = r[m.end():end]
        body = re.sub(r'<div class="sec-head">[\s\S]*?</div>', "", inner, count=1)
        body = re.sub(r'<button class="cm-btn"[\s\S]*?</button><span class="mk-slot"[^>]*></span>', "", body)
        body = body.replace(' <span class="flag-new">new</span>', "")
        body = re.sub(r"<b>New\.</b> ", "", body)
        # strip review markers only from review targets (class "targ"), so a component's own data-* survive
        def _untarget(m):
            tag = re.sub(r' data-t="[^"]*"', "", m.group(0))
            return tag.replace(" targ\"", "\"").replace('class="targ" ', "").replace('class="targ"', "")
        body = re.sub(r'<[a-z][^>]*\btarg\b[^>]*>', _untarget, body)
        parts.append(body)
    # component CSS / JS live in their own tagged blocks (review_kit writes them that way)
    cm = re.search(r'<style id="component-css">([\s\S]*?)</style>', r)
    comp_css = cm.group(1) if cm else ""
    extra_js = "\n".join(re.findall(r'<script class="component-js">([\s\S]*?)</script>', r))
    # carry the specimen colour variables over too, so the block renders the same
    sv = re.search(r'<style id="scope-vars">([\s\S]*?)</style>', r)
    if sv and sv.group(1).strip():
        comp_css = sv.group(1) + "\n" + comp_css
    return "".join(parts), comp_css, extra_js


def main():
    a = sys.argv[1:]
    if len(a) < 1 or "--item" not in a:
        sys.exit(__doc__)
    path, item = a[0], arg(a, "--item")
    prefix = arg(a, "--prefix", re.sub(r"[^a-z0-9]", "", item.split("-")[-1])[:3] or "blk")
    s = read(path)
    css_fn, htm_fn, js_fn = renamer(arg(a, "--rename"))

    block_html, block_css, block_js = "", "", ""
    if "--html" in a:
        block_html += read(arg(a, "--html"))
    if "--from-review" in a:
        h, c, j = from_review(arg(a, "--from-review"), arg(a, "--sections", "").split(","))
        block_html += f'<div class="nb-scope">{h}</div>'; block_css += c; block_js += j
    if "--css" in a:
        block_css += "\n" + read(arg(a, "--css"))
    if "--js" in a:
        block_js += "\n" + read(arg(a, "--js"))
    block_css = css_fn(block_css.replace(".nb-scope.dk", "html.dark .nb-scope"))
    # keyframe names are global: prefix them so two blocks can't override each other's animation
    for k in set(re.findall(r"@keyframes\s+([\w-]+)", block_css)):
        nk = f"{prefix}-{k}"
        block_css = re.sub(r"@keyframes\s+" + re.escape(k) + r"\b", "@keyframes " + nk, block_css)
        block_css = re.sub(r"(animation(?:-name)?\s*:[^;}]*?)\b" + re.escape(k) + r"\b", lambda m: m.group(1) + nk, block_css)
    block_html, block_js = htm_fn(block_html), js_fn(block_js)
    changes = []

    # ---- structure: new section ----
    if "--new-section" in a:
        sid = arg(a, "--new-section"); title = arg(a, "--title", sid.title()); group = arg(a, "--group", "Components")
        if f'<section id="{sid}"' not in s:
            sec = (f'<section id="{E(sid)}"><div class="ds-eyebrow">{E(group)}</div><h2 data-ds-group="{E(sid)}">{E(title)}</h2></section>')
            after = arg(a, "--after")
            if after:
                i = s.find(f'<section id="{after}"'); e = s.find("</section>", i) + len("</section>")
                s = s[:e] + sec + s[e:]
                nav_m = re.search(rf'<a href="#{re.escape(after)}"[^>]*>[\s\S]*?</a>', s)
                nav = f'<a href="#{E(sid)}" data-nav-sec="{E(sid)}"><span class="ds-nav-label">{E(title)}</span><span class="ds-nav-st"></span></a>'
                if nav_m:
                    s = s[:nav_m.end()] + nav + s[nav_m.end():]
            else:
                k = s.rfind("</main>"); s = s[:k] + sec + s[k:]
                k = s.find("</nav>")
                s = s[:k] + f'<a href="#{E(sid)}" data-nav-sec="{E(sid)}"><span class="ds-nav-label">{E(title)}</span><span class="ds-nav-st"></span></a>' + s[k:]
            changes.append(f"new section #{sid}")

    # ---- structure: new item ----
    if "--new-item" in a and f'data-ds-item="{item}"' not in s:
        sid = arg(a, "--section") or arg(a, "--new-section")
        title = arg(a, "--item-title", arg(a, "--title", item))
        h3 = (f'<h3 id="{E(item)}" data-ds-item="{E(item)}" data-ds-sec="{E(sid)}" data-ds-default="todo">{E(title)}</h3>'
              '<div class="ds-todo">Not built yet. It appears here once its review is approved.</div>')
        after_item = arg(a, "--after-item")
        if after_item:
            m = re.search(rf'<h3[^>]*data-ds-item="{re.escape(after_item)}"', s)
            nxt = re.search(r"<h3[^>]*data-ds-item=|</section>", s[m.end():])
            k = m.end() + nxt.start()
        else:
            i = s.find(f'<section id="{sid}"')
            if i < 0:
                sys.exit(f"section #{sid} not found; add --new-section")
            k = s.find("</section>", i)
        s = s[:k] + h3 + s[k:]
        changes.append(f"new item {item} in #{sid}")

    # ---- the block ----
    m = re.search(rf'<h[23][^>]*data-ds-item="{re.escape(item)}"[^>]*>[\s\S]*?</h[23]>', s)
    if not m:
        sys.exit(f'item "{item}" not found (no data-ds-item). Use --new-item --section <id>.')
    block = f'<div class="ds-block" data-ds-block="{E(item)}">{block_html}</div>'
    old = re.search(rf'<div class="ds-block" data-ds-block="{re.escape(item)}">', s)
    if old:
        # find the matching </div> for the old block
        depth, k = 0, old.start()
        for t in re.finditer(r"<div\b|</div>", s[old.start():]):
            depth += 1 if t.group(0) == "<div" else -1
            if depth == 0:
                k = old.start() + t.end(); break
        s = s[:old.start()] + block + s[k:]
        changes.append("replaced existing block")
    else:
        tail = s[m.end():]
        lede = re.match(r"\s*<p class=\"ds-lede\">[\s\S]*?</p>", tail)
        pos = m.end() + (lede.end() if lede else 0)
        todo = re.match(r'\s*<div class="ds-todo">[\s\S]*?</div>', s[pos:])
        if todo:
            s = s[:pos] + block + s[pos + todo.end():]
            changes.append("replaced placeholder")
        else:
            s = s[:pos] + block + s[pos:]
            changes.append("inserted block (no placeholder found: remove the old content under this heading by hand)")

    # ---- css / js ----
    if "--from-review" in a and '<style id="ds-specimen-kit">' not in s:
        s = s.replace("</head>", f'<style id="ds-specimen-kit">{SPECIMEN_KIT}</style>\n</head>', 1)
        changes.append("specimen kit css")
    if block_css.strip():
        tag = f'<style id="{prefix}-css">{block_css}\n</style>'
        if f'<style id="{prefix}-css">' in s:
            s = re.sub(rf'<style id="{re.escape(prefix)}-css">[\s\S]*?</style>', lambda _: tag, s, count=1)
        else:
            s = s.replace("</head>", tag + "\n</head>", 1)
        changes.append(f"css #{prefix}-css")
    if block_js.strip():
        tag = f'<script id="{prefix}-js">{block_js}\n</script>'
        if f'<script id="{prefix}-js">' in s:
            s = re.sub(rf'<script id="{re.escape(prefix)}-js">[\s\S]*?</script>', lambda _: tag, s, count=1)
        else:
            k = s.find('<script id="ds-status">')
            k = k if k >= 0 else s.rfind("</body>")
            s = s[:k] + tag + "\n" + s[k:]
        changes.append(f"js #{prefix}-js")

    # ---- status ----
    if "--no-mark" not in a:
        if "var DS_STATUS" in s:
            s, _ = set_item(s, item, status="updated")
            changes.append("tracker: updated")
        else:
            changes.append("no DS_STATUS found: mark the item by hand")

    if "--dry-run" in a:
        print("dry run:", "; ".join(changes)); return
    shutil.copyfile(path, re.sub(r"\.html?$", "", path) + ".bak.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(s)
    print(f"{item}: " + "; ".join(changes))
    data, _ = load(s)
    n_upd = sum(1 for v in (data or {}).values() if v.get("status") == "updated")
    print(f"items: {s.count('data-ds-item=')}, updated: {n_upd}")


if __name__ == "__main__":
    main()
