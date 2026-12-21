"""
ds_status — read and write the tracker data (DS_STATUS) inside a design system page.

DS_STATUS is plain JSON inside  <script id="ds-status">var DS_STATUS = {...};
Each entry:  "item-id": {"status": "todo|old|review|updated", "figma": "done|partial|", "review": "<url>", "note": "…"}
(a bare string such as "updated" is also accepted and means {"status": "updated"}).
Items not listed fall back to their heading's data-ds-default (todo or old).
"""
import json, re

PAT = re.compile(r"var DS_STATUS = (\{[\s\S]*?\});\s*\n")


def load(s):
    m = PAT.search(s)
    if not m:
        return None, None
    raw = re.sub(r",(\s*[}\]])", r"\1", re.sub(r"/\*[\s\S]*?\*/", "", m.group(1)))
    data = json.loads(raw)
    return {k: (v if isinstance(v, dict) else {"status": v}) for k, v in data.items()}, m


def dump(s, data, m):
    body = json.dumps(data, indent=1, ensure_ascii=False)
    return s[:m.start()] + "var DS_STATUS = " + body + ";\n" + s[m.end():]


def set_item(s, item, **fields):
    data, m = load(s)
    if data is None:
        raise SystemExit("no DS_STATUS in this page (see references/ds-page.md, 'In place')")
    cur = data.get(item, {})
    for k, v in fields.items():
        if v is None:
            continue
        if v == "":
            cur.pop(k, None)
        else:
            cur[k] = v
    data[item] = cur
    return dump(s, data, m), data
