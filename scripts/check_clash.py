"""
check_clash — find class names in a new block that the design system page already styles.

    python3 check_clash.py <ds.html> <review.html | block.html | block.css> [--ignore <style-id>,...]

Lists every class used by the block (class="" attributes and .selectors in its CSS) that also
appears as a selector in the page's existing <style> blocks. Those existing rules will leak into the
block (a typical example: a utility like ".outline" or ".live" adding borders or animations).
Rename the clashing classes with ds_insert.py --rename name=prefix-name.

Review-page chrome classes (nb-*, rv-*, cm-btn, mk-*, targ, flag-new) are ignored.
Exit code 1 when clashes are found.
"""
import re, sys

KIT = re.compile(r"^(nb-|rv-|mk-|cm-|ds-|tgroup|tscroll|spec|tname|tnote|acts|val|targ|flag-new|ed-btn|opt|sec-head|dec|empty-dec|wrap|eyebrow|sub|steps|jump|changes|cs|dim|on|dk)")


def classes_in_css(css):
    css = re.sub(r"/\*[\s\S]*?\*/", "", css)
    sels = re.findall(r"([^{}]+)\{", css)
    out = set()
    for sel in sels:
        if sel.strip().startswith("@"):
            continue
        out.update(re.findall(r"\.(-?[_a-zA-Z][\w-]*)", sel))
    return out


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    page, block = open(a[0], encoding="utf-8").read(), open(a[1], encoding="utf-8").read()
    ignore = set(a[a.index("--ignore") + 1].split(",")) if "--ignore" in a else set()
    page_css = ""
    for m in re.finditer(r"<style([^>]*)>([\s\S]*?)</style>", page):
        sid = re.search(r'id="([^"]+)"', m.group(1))
        if sid and sid.group(1) in ignore:
            continue
        page_css += m.group(2)
    page_cls = classes_in_css(page_css)
    sels = re.findall(r"([^{}]+)\{", re.sub(r"/\*[\s\S]*?\*/", "", page_css))
    if a[1].endswith(".css"):
        used = classes_in_css(block)
    else:
        cm = re.search(r'<style id="component-css">([\s\S]*?)</style>', block)
        used = classes_in_css(cm.group(1)) if cm else set()
        body = re.sub(r"<style[\s\S]*?</style>|<script[\s\S]*?</script>", "", block)
        for c in re.findall(r'class="([^"]*)"', body):
            used.update(c.split())
    used = {c for c in used if not KIT.match(c)}
    clash = sorted(used & page_cls)
    if not clash:
        print(f"no clashes ({len(used)} classes checked)")
        return
    print(f"{len(clash)} clashing class(es):")
    for c in clash:
        pat = re.compile(r"\." + re.escape(c) + r"(?![\w-])")
        rules = [r.strip()[:90] for r in sels if pat.search(r)][:3]
        print(f"  .{c}   page rules: " + " | ".join(rules))
    print("suggested: --rename " + ",".join(f"{c}=PREFIX-{c}" for c in clash))
    sys.exit(1)


if __name__ == "__main__":
    main()
