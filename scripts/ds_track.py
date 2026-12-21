"""
ds_track — update the built-in tracker of a design system page.

    python3 ds_track.py <ds.html> <item-id> [--status todo|old|review|updated] [--review <url>]
                        [--figma done|partial|none] [--note "text" | --note ""]
    python3 ds_track.py <ds.html> --add <item-id> --section <section-id> --title "Tooltip" [--status todo]
    python3 ds_track.py <ds.html> --list

Typical moments:
  step 1 (review page published)   --status review --review <artifact url>
  step 4 (DS page)                 ds_insert.py sets status updated (keeps the review link)
  step 4 (Figma built and checked) --figma done          (partial = some variants still missing)
  anything to remember             --note "needs Space/2-5 token"
--add puts a new item (found in the sources but missing from the page) into a section with a To do placeholder.
"""
import re, sys, html
from ds_status import load, set_item

E = html.escape


def arg(a, n):
    return a[a.index(n) + 1] if n in a else None


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    path = a[0]
    s = open(path, encoding="utf-8").read()
    if "--list" in a:
        data, _ = load(s)
        for m in re.finditer(r'data-ds-item="([^"]+)"[^>]*data-ds-default="([^"]+)"[^>]*>([^<]*)', s):
            d = (data or {}).get(m.group(1), {})
            print(f'{m.group(1):32} {d.get("status", m.group(2)):8} figma:{d.get("figma", "-"):8} {d.get("note", "")}')
        return
    if "--add" in a:
        item, sec, title = arg(a, "--add"), arg(a, "--section"), arg(a, "--title") or arg(a, "--add")
        if f'data-ds-item="{item}"' in s:
            sys.exit(f"{item} already exists")
        i = s.find(f'<section id="{sec}"')
        if i < 0:
            sys.exit(f"section #{sec} not found")
        k = s.find("</section>", i)
        h2 = re.search(r'<h2([^>]*)>', s[i:k])
        if h2 and "data-ds-item" in h2.group(1):   # the section was a single item: turn it into a group
            old_id = re.search(r'data-ds-item="([^"]+)"', h2.group(1)).group(1)
            sys.exit(f"#{sec} is a single item ({old_id}); split it by hand or add items to another section")
        s = s[:k] + (f'<h3 id="{E(item)}" data-ds-item="{E(item)}" data-ds-sec="{E(sec)}" data-ds-default="todo">{E(title)}</h3>'
                     '<div class="ds-todo">Not built yet. It appears here once its review is approved.</div>') + s[k:]
        target = item
    else:
        target = a[1]
        if f'data-ds-item="{target}"' not in s:
            sys.exit(f'item "{target}" not found; use --add')
    figma = arg(a, "--figma")
    s, data = set_item(s, target, status=arg(a, "--status"), review=arg(a, "--review"),
                       figma=("" if figma == "none" else figma), note=arg(a, "--note"))
    open(path, "w", encoding="utf-8").write(s)
    print(target, data[target])


if __name__ == "__main__":
    main()
