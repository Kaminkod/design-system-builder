"""
review_kit — build a component (or token) review page.

A review page has: header with the 5-step bar, a "Your changes" bar, a Decisions
section (filled later by Claude through the artifact database), a Spec table whose
values the reviewer can Edit, and specimen sections where any element can get a
Comment. Comments/edits are saved to the artifact db collection `notes`;
decisions are read from the collection `decisions` (written by Claude with
ArtifactData: {order, title, detail, status: done|open, statusLabel}).

Usage (from a per-component generator script):

    import sys; sys.path.insert(0, "<skill>/scripts")
    from review_kit import Review, icon
    r = Review(title="Button", project="Acme", round=1, date="17 Nov 2026",
               subtitle="Built from the prototype ...", step=1)
    r.scope_vars(light={"--s-primary": "#fff", ...}, dark={"--s-primary": "#1c1d21", ...})
    r.css(".btn{...}")                       # component CSS, scoped under .nb-scope
    r.spec("spec:height", "Height", "36px", "from the prototype")
    head = r.state_head(["Default", "Hover", "Focus"], new={"Focus"})
    rows = r.row("row:primary", "Primary", "label", [cell1, cell2, cell3])
    r.section("states", "States", "Focus is new.", r.grid(head + rows, cols=3))
    r.write("/path/to/<name>-review.html")

Then publish the file with the Artifact tool and capabilities {"db": {}, "user": {}, "comments": {}}.
The "Review" button in the changes bar sends a comment to Claude (comments.sendToClaude), which
reaches the Claude session watching the artifact, so the reviewer doesn't have to go back to the chat.
"""
import html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui_font import font_face

E = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(os.path.dirname(HERE), "assets")


def _asset(name):
    with open(os.path.join(ASSETS, name), encoding="utf-8") as f:
        return f.read()


CM = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 5h14v10H9l-4 4z"/></svg>'

KIT_CSS = """
.nb-stage{background:var(--stage,#F4F4F4);border:1px solid var(--b-default,#E5E5E5);border-radius:12px;padding:20px;overflow-x:auto}
.rv-grid{display:grid;gap:16px;align-items:center}
.rv-cap{font-size:11px;color:var(--t-tertiary,#72767E);line-height:1.45}
.rv-fig{display:flex;flex-direction:column;gap:10px;align-items:flex-start}
.rv-figlab{font-size:13px;font-weight:600;line-height:18px;color:var(--t-primary,#282B31)}
.flag-new{font-size:10px;font-weight:600;color:#7D5A12;background:rgba(242,195,107,.28);padding:1px 6px;border-radius:999px;letter-spacing:0;text-transform:none}
.nb-scope.dk .flag-new{color:#E6C37A;background:rgba(242,195,107,.16)}
"""


def icon(paths, cls="", stroke=1.5, fill=False, size=None):
    """Inline Lucide-style icon. `paths` is the inner SVG markup."""
    st = f' style="width:{size}px;height:{size}px"' if size else ""
    if fill:
        return f'<svg class="{cls}"{st} viewBox="0 0 24 24" fill="currentColor" stroke="none" aria-hidden="true">{paths}</svg>'
    return (f'<svg class="{cls}"{st} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="{stroke}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths}</svg>')


RESERVED_IDS = set(['decisions', 'dr-cancel', 'dr-comment', 'dr-err', 'dr-fields', 'dr-group', 'dr-reset', 'dr-save', 'dr-title', 'drawer', 'drawer-bg', 'spec'])


class Review:
    def __init__(self, title, project, round=1, date="", subtitle="", step=1,
                 fonts="family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400",
                 brand_font="Inter", brand_mono="JetBrains Mono", icon_word="component"):
        self.title, self.project, self.round, self.date = title, project, round, date
        self.subtitle, self.step, self.fonts = subtitle, step, fonts
        self.brand_font, self.brand_mono = brand_font, brand_mono
        self.targets, self.specs, self.sections, self._css, self._js = {}, [], [], [], []
        self._light, self._dark = {}, {}
        self.jump = [("decisions", "Decisions"), ("general", "General comments"), ("spec", "Spec")]

    # ---------- registry ----------
    def target(self, tid, group, label, kind="comment", value=None):
        self.targets[tid] = {"group": group, "label": label, "kind": kind, "value": value}
        return tid

    def comment(self, tid):
        """Comment button + mark slot for a registered target."""
        return (f'<button class="cm-btn" data-edit="{E(tid)}">{CM}<span>Comment</span></button>'
                f'<span class="mk-slot" data-for="{E(tid)}"></span>')

    def new(self):
        return ' <span class="flag-new">new</span>'

    # ---------- content ----------
    def scope_vars(self, light, dark):
        self._light, self._dark = light, dark

    def css(self, text):
        self._css.append(text)

    def js(self, text):
        self._js.append(text)

    def spec(self, tid, label, value, note=""):
        self.target(tid, "Spec", label, "value", value)
        self.specs.append((tid, label, value, note))

    def state_head(self, states, new=(), group="States", comment=True):
        cells = ['<div></div>']
        for n in states:
            tid = self.target("state:" + n, group, f"{n} state")
            cells.append(f'<div class="nb-h targ" data-t="{tid}">{E(n)}{self.new() if n in new else ""} '
                         f'{self.comment(tid) if comment else ""}</div>')
        return "".join(cells)

    def row(self, tid, label, sub, cells, is_new=False, group="Rows"):
        self.target(tid, group, f"{label} · {sub}" if sub else label)
        return (f'<div class="nb-rl targ" data-t="{tid}">{E(label)}{self.new() if is_new else ""}'
                f'<small>{E(sub)}</small>{self.comment(tid)}</div>' + "".join(f"<div>{c}</div>" for c in cells))

    def grid(self, inner, cols, label_w=170, col_min=160):
        return (f'<div class="nb-stage"><div class="rv-grid" style="grid-template-columns:{label_w}px repeat({cols},minmax({col_min}px,1fr));'
                f'min-width:{label_w + cols * col_min + cols * 16}px">{inner}</div></div>')

    def figure(self, tid, label, inner, caption, is_new=False, group="Examples"):
        self.target(tid, group, label)
        return (f'<div class="rv-fig targ" data-t="{tid}"><span class="rv-figlab">{E(label)}</span>{inner}<span class="rv-cap">'
                f'{"<b>New.</b> " if is_new else ""}{caption}</span>{self.comment(tid)}</div>')

    def section(self, sid, title, sub, body, in_scope=True):
        # these ids belong to the review page itself (comment editor, Decisions, Spec): a section with one of them breaks the Comment buttons
        if sid in RESERVED_IDS:
            raise ValueError(f"section id {sid!r} is reserved by the review page; pick another (reserved: {sorted(RESERVED_IDS)})")
        self.sections.append((sid, title, sub, body, in_scope))
        self.jump.append((sid, title))

    # ---------- output ----------
    def _steps(self):
        names = ["1 · Review page", "2 · Your comments + decisions", "3 · Fixes", "4 · Approved → DS page + Figma", "5 · Final check"]
        return "".join(f'<span class="{"on" if i + 1 == self.step else ""}">{n}</span>' for i, n in enumerate(names))

    def html(self):
        chrome, generic = _asset("review-chrome.css"), _asset("review-generic.css")
        drawer, app = _asset("review-drawer.html"), _asset("review-app.js")
        app = app.replace("/*TARGETS*/{}", json.dumps(self.targets))
        light = ";".join(f"{k}:{v}" for k, v in self._light.items())
        dark = ";".join(f"{k}:{v}" for k, v in self._dark.items())
        brand = f'--font:"{self.brand_font}", ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif'
        scope_css = (f".nb-scope{{{brand};{light};color:var(--t-primary,#282B31);font-family:var(--font)}}\n.nb-scope.dk{{{dark}}}" if light
                     else f".nb-scope{{{brand};font-family:var(--font)}}")
        spec_rows = "".join(
            f'<tr class="targ" data-t="{E(t)}"><td><div class="tname">{E(l)}</div></td><td class="val" data-val="{E(t)}">{E(v)}</td>'
            f'<td class="tnote">{E(n)}</td><td><div class="acts"><span class="mk-slot" data-for="{E(t)}"></span>'
            f'<button class="ed-btn" data-edit="{E(t)}">Edit</button></div></td></tr>' for t, l, v, n in self.specs)
        jump = "".join(f'<a href="#{E(s)}">{E(t)}</a>' for s, t in self.jump)
        scoped = [s for s in self.sections if s[4]]
        unscoped = [s for s in self.sections if not s[4]]
        gap_style = ' style="margin-top:40px"'
        sec = lambda s, first: (f'<section id="{E(s[0])}"{"" if first else gap_style}><div class="sec-head"><h2>{E(s[1])}</h2>'
                                f'<p>{s[2]}</p></div>{s[3]}</section>')
        scoped_html = "".join(sec(s, i == 0) for i, s in enumerate(scoped))
        unscoped_html = "".join(sec(s, False) for s in unscoped)
        return f"""<meta charset="utf-8"><title>{E(self.project)} {E(self.title)} Review</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{self.fonts}&display=swap">
{font_face()}
<style>:root{{--brand-font:"{self.brand_font}";--brand-mono:"{self.brand_mono}"}}</style>
<style>{chrome}</style>
<style>{generic}
{KIT_CSS}</style>
<style id="scope-vars">{scope_css}</style>
<style id="component-css">{chr(10).join(self._css)}</style>
<div class="wrap">
  <header>
    <div class="eyebrow"><i></i>{E(self.project)} components · {E(self.title)} · review {self.round}{" · " + E(self.date) if self.date else ""}</div>
    <h1>{E(self.title)} review</h1>
    <p class="sub">{self.subtitle} Leave a <b>Comment</b> on any element, and use <b>Edit</b> on any spec value. Commented items get a <span class="mk mk-cm">Comment</span> mark, edited specs an <span class="mk mk-ed">Edited</span> mark. Everything saves, and Claude reads it from here.</p>
    <div class="steps">{self._steps()}</div>
    <nav class="jump" aria-label="Sections">{jump}</nav>
  </header>
  <div class="changes" role="region" aria-label="Your changes">
    <div class="cs"><b>Your changes</b><span id="cs-ed" class="dim">No edits yet</span><span id="cs-cm" class="dim"></span></div>
    <div class="rv-right"><span id="sync" style="font-size:12px;opacity:.7">Connecting…</span>
      <button id="gen-add-bar" class="rv-gen" type="button" data-gen-add title="Ask a question or leave a note about the whole page">General comment</button>
      <button id="rv-send" class="rv-send" type="button" disabled title="Tell Claude your comments are ready">Review</button></div>
  </div>
  <section id="decisions"><div class="sec-head"><h2>Decisions</h2><p>Filled in by Claude after your review</p></div><div class="dec" id="declist"><div class="empty-dec">No decisions yet. Once you've left your comments, Claude lists each decision here with what changes.</div></div></section>
  <section id="general"><div class="sec-head"><h2>General comments</h2><p>Questions or notes about the whole page. Claude answers under each one.</p></div>
    <div class="dec" id="genlist"><div class="empty-dec">No general comments yet. Use <b>Add a general comment</b> for anything that isn't about one element.</div></div>
    <button class="cm-btn gen-add" type="button" data-gen-add><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M5 12h14"/></svg><span>Add a general comment</span></button></section>
  <section id="spec"><div class="sec-head"><h2>Spec</h2><p>Sizes, tokens and states. Edit a value to propose a change.</p></div>
    <div class="tgroup"><div class="tscroll"><table class="spec"><thead><tr><th>Property</th><th>Value</th><th>Tokens / note</th><th style="text-align:right">Your changes</th></tr></thead><tbody>{spec_rows}</tbody></table></div></div>
  </section>
  <div class="nb-scope" id="scope">
    <div class="nb-tools"><span style="font-size:13px;color:var(--text-2)">Specimens follow the toggle, not your page theme.</span>
      <div role="group" aria-label="Specimen theme" style="display:inline-flex;background:var(--border);border-radius:8px;padding:2px;gap:2px"><button class="opt" aria-pressed="true" data-th="light">Light</button><button class="opt" aria-pressed="false" data-th="dark">Dark</button></div></div>
    {scoped_html}
  </div>
  {unscoped_html}
</div>
{drawer}
<script>
{app}
</script>
{"".join(f'<script class="component-js">{j}</script>' for j in self._js)}
"""

    def write(self, path):
        out = self.html()
        with open(path, "w", encoding="utf-8") as f:
            f.write(out)
        # syntax check the main script if node is available
        return path


if __name__ == "__main__":
    # tiny smoke test
    r = Review(title="Example", project="Demo", subtitle="Smoke test.")
    r.scope_vars({"--t-primary": "#222", "--stage": "#f4f4f4", "--b-default": "#e5e5e5"},
                 {"--t-primary": "#eee", "--stage": "#111", "--b-default": "#333"})
    r.spec("spec:h", "Height", "36px", "")
    head = r.state_head(["Default", "Hover"], new={"Hover"})
    rows = r.row("row:a", "Primary", "label", ['<span>A</span>', '<span>B</span>'])
    r.section("states", "States", "Example.", r.grid(head + rows, cols=2))
    import tempfile
    print(r.write(os.path.join(tempfile.gettempdir(), "review_kit_smoke.html")))
