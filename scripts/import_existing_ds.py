"""
import_existing_ds — read an existing HTML design system and turn its structure into
a structure.json for ds_skeleton.py (and an inventory for the tracker).

    python3 import_existing_ds.py <existing-ds.html> <structure.json> --project "Northwind" [--href file:///…/existing-ds.html]

What it reads: every <section> that has a heading (h1/h2) as a direct child becomes a section;
h3 headings that are direct children of that section become its items. A group label is taken
from a direct child whose class contains "eyebrow" / "kicker" / "overline", else from the nav
group, else "Components". Headings nested inside specimens (deeper than direct children) are
ignored, so product markup copied into the page doesn't pollute the structure.
If the page has no <section>s, it falls back to the h2/h3 outline of the whole document.

Every item gets status "old" and a "ref" anchor (its id, or the section id) so the new page can
link back to the original. Review the result with the person before building: rename, merge or
drop sections there, not in the HTML.
"""
import json, re, sys
from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Node:
    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.parent, self.children, self.text = tag, dict(attrs), parent, [], []

    def txt(self):
        out = list(self.text)
        for c in self.children:
            out.append(c.txt())
        return re.sub(r"\s+", " ", " ".join(out)).strip()


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("root", [], None); self.cur = self.root
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "svg"):
            self.skip += 1
        if self.skip:
            return
        n = Node(tag, attrs, self.cur); self.cur.children.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_endtag(self, tag):
        if tag in ("script", "style", "svg"):
            self.skip = max(0, self.skip - 1); return
        if self.skip:
            return
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.cur.text.append(data)


def walk(n):
    yield n
    for c in n.children:
        yield from walk(c)


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:60] or "item"


def parse(path):
    t = Tree(); t.feed(open(path, encoding="utf-8", errors="ignore").read())
    sections = []
    for n in walk(t.root):
        if n.tag != "section":
            continue
        anc, nested = n.parent, False
        while anc is not None:          # skip sections inside sections (product markup in specimens)
            if anc.tag == "section":
                nested = True; break
            anc = anc.parent
        if nested:
            continue
        heads = [c for c in n.children if c.tag in ("h1", "h2")]
        if not heads:
            continue
        title = heads[0].txt()
        group = "Components"
        for c in n.children:
            cls = c.attrs.get("class", "") or ""
            if re.search(r"eyebrow|kicker|overline", cls):
                group = c.txt() or group; break
        sid = n.attrs.get("id") or slug(title)
        items = []
        for c in n.children:
            if c.tag == "h3":
                it = c.txt()
                if it:
                    items.append({"id": f"{sid}-{slug(it)}", "title": it, "status": "old", "ref": "#" + (c.attrs.get("id") or sid)})
        sections.append({"id": sid, "group": group, "title": title, "status": "old", "ref": "#" + sid, "items": items})
    if not sections:   # fallback: document outline
        cur = None
        for n in walk(t.root):
            if n.tag == "h2":
                title = n.txt(); sid = n.attrs.get("id") or slug(title)
                cur = {"id": sid, "group": "Components", "title": title, "status": "old", "ref": "#" + sid, "items": []}
                sections.append(cur)
            elif n.tag == "h3" and cur is not None:
                it = n.txt()
                cur["items"].append({"id": f'{cur["id"]}-{slug(it)}', "title": it, "status": "old", "ref": "#" + (n.attrs.get("id") or cur["id"])})
    # drop an intro/about section: the skeleton has its own
    sections = [s for s in sections if not re.match(r"(about|intro)", s["id"], re.I)]
    for s in sections:
        if not s["items"]:
            s.pop("items")
    return sections


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    src, out = a[0], a[1]
    project = a[a.index("--project") + 1] if "--project" in a else "Project"
    href = a[a.index("--href") + 1] if "--href" in a else "file://" + src
    secs = parse(src)
    cfg = {"project": project, "subtitle": "Rebuilding from the existing design system",
           "reference": {"label": "the existing design system", "href": href}, "sections": secs}
    json.dump(cfg, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    n_items = sum(len(s.get("items", [])) or 1 for s in secs)
    print(f"{len(secs)} sections, {n_items} items -> {out}")
    for s in secs:
        print(f'  [{s["group"]}] {s["title"]}: ' + ", ".join(i["title"] for i in s.get("items", [])))
