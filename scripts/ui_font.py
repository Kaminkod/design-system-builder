"""
ui_font — the font for the builder's own page chrome (intake, review pages, token review, DS page frame).

General Sans (Fontshare, not on Google Fonts), embedded as a data URI from assets/fonts so pages work
locally and when published (published pages may only load stylesheets from Google Fonts).
Product specimens keep the project's brand font; only the forms and frames use this.
To change it: drop another variable font in assets/fonts and edit FILE / FAMILY / WEIGHTS.
"""
import base64, os

FAMILY = "General Sans"
FILE = "GeneralSans-Variable.ttf"
WEIGHTS = "200 700"
_HERE = os.path.dirname(os.path.abspath(__file__))
_PATH = os.path.join(os.path.dirname(_HERE), "assets", "fonts", FILE)


def font_face():
    with open(_PATH, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    fmt = "woff2" if FILE.endswith(".woff2") else "truetype"
    mime = "font/woff2" if fmt == "woff2" else "font/ttf"
    return (f'<style id="ui-font">@font-face{{font-family:"{FAMILY}";src:url(data:{mime};base64,{b64}) format("{fmt}");'
            f'font-weight:{WEIGHTS};font-style:normal;font-display:swap}}'
            f':root{{--ui-font:"{FAMILY}"}}</style>')
