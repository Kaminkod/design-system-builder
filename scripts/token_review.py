"""
token_review — the visual token review page (swatches in light and dark side by side,
type scale and weight matrix, spacing, radius, shadows, motion, layout), with Edit +
Comment on every token. Edits save to the artifact db collection named in the data
(`collection`, default "edits"): {token, kind: color|value, light, dark | value, comment, original}.

    python3 token_review.py <tokens.json> <out.html>

Data format: see assets/tokens-example.json. Colour item = [token, light, dark, status, note, base?]
where status is keep | rename | new | decide (shown as "changed"); base = [lightSurface, darkSurface]
to draw the swatch on (defaults to the group's base).
Decisions that need the person's call are best put on the review as separate questions, or as
"decide" rows plus a short list in `changes`.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui_font import font_face
HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(os.path.dirname(HERE), "assets", "token-review-template.html")

def build(d):
    t = open(TPL, encoding="utf-8").read()
    flag = f'<p class="flag" style="margin-top:12px">{d["flag"]}</p>' if d.get("flag") else ""
    title = f'{d.get("project", "")} Token Review'.strip()
    eyebrow = f'{d.get("project", "")} tokens · draft {d.get("draft", 1)}' + (f' · {d["date"]}' if d.get("date") else "")
    sub = d.get("subtitle") or ("Every colour is shown in light and dark side by side. Use <b>Edit</b> on any token to change its value or "
                                "leave a comment: changed tokens get an <span class=\"mk mk-ed\">Edited</span> mark and commented ones a "
                                "<span class=\"mk mk-cm\">Comment</span> mark. Everything saves, and Claude reads it from here.")
    return (t.replace("{{TITLE}}", title).replace("{{EYEBROW}}", eyebrow).replace("{{SUBTITLE}}", sub)
             .replace("{{FLAG}}", flag).replace("{{CHANGES_TITLE}}", d.get("changes_title", "What changed"))
             .replace("{{FONT}}", d.get("font", "Inter")).replace("{{UIFONT}}", font_face())
             .replace("/*DATA*/{}", json.dumps(d, ensure_ascii=False)))

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    open(sys.argv[2], "w", encoding="utf-8").write(build(d))
    print(sys.argv[2])
