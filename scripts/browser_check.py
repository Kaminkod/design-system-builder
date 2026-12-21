"""
browser_check — look at a page in headless Chrome: screenshot it and/or run a test script in it.

    python3 browser_check.py <page.html> --shot out.png [--size 1512x900] [--dark] [--anchor item-id]
    python3 browser_check.py <page.html> --test test.js [--dark]

--shot     full-window screenshot. --anchor scrolls to an element id first (e.g. the item you just inserted).
--dark     adds the "dark" class to <html> (design system page) and clicks a [data-th=dark] toggle (review pages).
--test     runs test.js after load. The script must set  window.__out = <anything JSON-able>.
           It can be async: set window.__out when done. Results print as JSON.

Test script helpers available inside test.js:
  css(sel, prop)        computed style value of the first match
  all(sel)              array of matches
  click(sel)            dispatches a real click
  type(sel, text)       sets an input's value and fires input events
  wait(ms)              promise

Example test.js — check a hover colour and that send enables after typing:
  (async()=>{ type('.cp-live input','hi'); await wait(50);
    window.__out={sendDisabled: document.querySelector('.cp-send').disabled,
                  bg: css('.btn-primary','background-color')} })();

Then crop with:  sips -c <h> <w> --cropOffset <y> <x> out.png --out crop.png   (macOS)
"""
import json, os, re, shutil, subprocess, sys, tempfile

CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
]

HELPERS = r"""
window.css=(s,p)=>{const e=document.querySelector(s);return e?getComputedStyle(e).getPropertyValue(p):null};
window.all=s=>[...document.querySelectorAll(s)];
window.click=s=>{const e=document.querySelector(s);if(e)e.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,view:window}));return !!e};
window.type=(s,t)=>{const e=document.querySelector(s);if(!e)return false;e.focus();e.value=t;e.dispatchEvent(new Event('input',{bubbles:true}));return true};
window.wait=ms=>new Promise(r=>setTimeout(r,ms));
"""


def chrome():
    for c in CANDIDATES:
        if os.path.exists(c):
            return c
    for n in ("google-chrome", "chromium", "chromium-browser"):
        p = shutil.which(n)
        if p:
            return p
    sys.exit("No Chrome/Chromium found. Install Chrome or check the page by opening it.")


def staged(page, extra_js):
    """Copy the page next to itself with injected JS (keeps relative paths working)."""
    s = open(page, encoding="utf-8").read()
    inj = "<script>" + HELPERS + extra_js + "</script>"
    s = s.replace("</body>", inj + "</body>") if "</body>" in s else s + inj
    d = os.path.dirname(os.path.abspath(page))
    fd, tmp = tempfile.mkstemp(suffix=".html", prefix=".check-", dir=d)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(s)
    return tmp


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    page = a[0]
    size = a[a.index("--size") + 1] if "--size" in a else "1512x900"
    w, h = size.lower().split("x")
    js = ""
    if "--dark" in a:
        js += "document.documentElement.classList.add('dark');(document.querySelector('[data-th=dark]')||{click(){}}).click();"
    if "--anchor" in a:
        # Headless Chrome paints blank after a scroll, and very tall windows drop text far down the page.
        # So shift the anchor's top-level container up with a transform (a sticky sidebar next to it stays put).
        aid = json.dumps(a[a.index("--anchor") + 1])
        js += ("addEventListener('load',()=>setTimeout(()=>{const e=document.getElementById(" + aid + ");if(!e)return;"
               "let c=e;while(c.parentElement&&c.parentElement!==document.body)c=c.parentElement;"
               "const t=e.getBoundingClientRect().top-16;if(t>0){c.style.transform='translateY('+(-t)+'px)';}},300));")
    anchor_top = None
    test = None
    if "--test" in a:
        test = open(a[a.index("--test") + 1], encoding="utf-8").read()
        js += ("window.__out=undefined;" + test +
               ";(async()=>{for(let i=0;i<60&&window.__out===undefined;i++)await wait(50);"
               "const p=document.createElement('pre');p.id='__out';p.textContent=JSON.stringify(window.__out===undefined?'test did not set window.__out':window.__out);document.body.appendChild(p)})();")
    tmp = staged(page, js)
    base = [chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={w},{h}",
            "--virtual-time-budget=4000", "--allow-file-access-from-files"]
    try:
        if "--shot" in a:
            out = os.path.abspath(a[a.index("--shot") + 1])
            if anchor_top:
                tall = base[:4] + [f"--window-size={w},{anchor_top + int(h) + 200}"] + base[5:]
                subprocess.run(tall + [f"--screenshot={out}", "file://" + tmp], capture_output=True, timeout=180)
                if os.path.exists(out) and shutil.which("sips"):
                    crop = out + ".crop.png"
                    rc = subprocess.run(["sips", "-c", str(h), str(w), "--cropOffset", str(anchor_top), "0", out, "--out", crop],
                                        capture_output=True, text=True)
                    if rc.returncode:
                        print("crop failed:", rc.stderr[-200:])
                    if os.path.exists(crop):
                        os.replace(crop, out)
            else:
                subprocess.run(base + [f"--screenshot={out}", "file://" + tmp], capture_output=True, timeout=90)
            print(out if os.path.exists(out) else "screenshot failed")
        if test is not None:
            r = subprocess.run(base + ["--dump-dom", "file://" + tmp], capture_output=True, text=True, timeout=90)
            m = re.search(r'<pre id="__out">([\s\S]*?)</pre>', r.stdout)
            if not m:
                print("no result; stderr:", r.stderr[-500:]); sys.exit(1)
            import html
            print(json.dumps(json.loads(html.unescape(m.group(1))), indent=1))
    finally:
        os.remove(tmp)


if __name__ == "__main__":
    main()
