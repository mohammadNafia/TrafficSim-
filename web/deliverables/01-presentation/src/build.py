"""Build the self-contained presentation (one offline HTML file).

Placeholders in template.html:
  {{FILE:name}}                 contents of a file next to this script (styles.css, engine.js, deck.js, demos.js)
  {{IMG:key}}                   image embedded as a data: URI (see IMG below)
  {{JSON:repo/relative/path}}   a JSON file embedded verbatim (results.json)
  {{CODE:path:ranges|classes}}  verbatim source lines with their real line numbers, syntax-highlighted
  {{FONTS:site}}                @font-face rules with the website's own fonts embedded (woff2, from
                                web/frontend/node_modules/@fontsource — the same packages the site imports)
"""
import base64, html, io, json, re, sys
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]  # repository root (…/traffic)
DEL = ROOT / "web/deliverables"
OUT = DEL / "01-presentation/TrafficSim-Presentation.html"
TPL = HERE / "template.html"


def jpg(path, width=1200, q=82, crop=None):
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(crop)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def raw_svg(path):
    """The SVG file byte-for-byte as a data: URI (used for the QR code)."""
    return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode()


S2 = ROOT / "web/docs/screenshots/v2"
IMG = {
    "qr": raw_svg(DEL / "assets/qr/trafficsim-live-qr.svg"),
    "prod_phone": jpg(DEL / "assets/screenshots/prod-live-phone-ar.jpg", 830, crop=(0, 0, 830, 770)),
    "v2_city": jpg(S2 / "02-city.jpg"),
    "v2_amb": jpg(S2 / "05-presentation-ambulance.jpg"),
    "v2_dij": jpg(S2 / "07-dijkstra-trace.jpg"),
    "v2_ar": jpg(S2 / "11-arabic-rtl.jpg"),
    "v2_heat": jpg(S2 / "03-heat-layer.jpg"),
}

# ---------------------------------------------------------------- the website's fonts, embedded
FS = ROOT / "web/frontend/node_modules/@fontsource"
FONTS = [  # (family, style, weight, file) — subsets the deck needs
    ("Instrument Sans", "normal", w, f"instrument-sans/files/instrument-sans-latin-{w}-normal.woff2") for w in (400, 500, 600, 700)
] + [
    ("Instrument Serif", "italic", 400, "instrument-serif/files/instrument-serif-latin-400-italic.woff2"),
] + [
    ("IBM Plex Mono", "normal", w, f"ibm-plex-mono/files/ibm-plex-mono-latin-{w}-normal.woff2") for w in (400, 500)
] + [
    ("IBM Plex Sans Arabic", "normal", w, f"ibm-plex-sans-arabic/files/ibm-plex-sans-arabic-arabic-{w}-normal.woff2") for w in (400, 500, 600, 700)
]


def fonts():
    out = []
    for fam, style, w, f in FONTS:
        b64 = base64.b64encode((FS / f).read_bytes()).decode()
        out.append(f'@font-face{{font-family:"{fam}";font-style:{style};font-weight:{w};font-display:block;'
                   f'src:url(data:font/woff2;base64,{b64}) format("woff2")}}')
    return "\n".join(out)


# ---------------------------------------------------------------- Python syntax highlighting
KW = set("""False None True and as assert async await break class continue def del elif else except finally
for from global if import in is lambda nonlocal not or pass raise return try while with yield""".split())
BUILTIN = set("len str int float list dict set tuple print range enumerate isinstance sum min max any all sorted".split())
TOKEN = re.compile(r"""(?P<c>\#.*$)|(?P<s>[rbfu]{0,2}("[^"\\]*(?:\\.[^"\\]*)*"|'[^'\\]*(?:\\.[^'\\]*)*'))|(?P<n>\b\d+(?:\.\d+)?\b)|(?P<w>[A-Za-z_]\w*)|(?P<o>[^\sA-Za-z_\d])""")


def highlight(line, state):
    """Return highlighted HTML for one line; state['doc'] tracks open triple-quoted strings."""
    out, i = [], 0
    if state.get("doc"):
        end = line.find('"""')
        if end < 0:
            return f'<span class="tk-s">{html.escape(line)}</span>'
        out.append(f'<span class="tk-s">{html.escape(line[:end + 3])}</span>')
        i = end + 3
        state["doc"] = False
    rest = line[i:]
    j = rest.find('"""')
    if j >= 0 and rest.count('"""') % 2 == 1:      # a docstring opens on this line and stays open
        out.append(_tok(rest[:j], prev_def=False))
        out.append(f'<span class="tk-s">{html.escape(rest[j:])}</span>')
        state["doc"] = True
        return "".join(out)
    if j >= 0:                                       # a one-line docstring
        k = rest.find('"""', j + 3)
        out.append(_tok(rest[:j]))
        out.append(f'<span class="tk-s">{html.escape(rest[j:k + 3])}</span>')
        out.append(_tok(rest[k + 3:]))
        return "".join(out)
    out.append(_tok(rest))
    return "".join(out)


def _tok(s, prev_def=False):
    out, pos, prev = [], 0, None
    for m in TOKEN.finditer(s):
        out.append(html.escape(s[pos:m.start()]))
        t, kind = m.group(0), m.lastgroup
        e = html.escape(t)
        if kind == "c":
            out.append(f'<span class="tk-c">{e}</span>')
        elif kind == "s":
            out.append(f'<span class="tk-s">{e}</span>')
        elif kind == "n":
            out.append(f'<span class="tk-n">{e}</span>')
        elif kind == "w":
            if t in KW:
                out.append(f'<span class="tk-k">{e}</span>')
            elif t == "self":
                out.append(f'<span class="tk-self">{e}</span>')
            elif prev in ("def", "class"):
                out.append(f'<span class="tk-f">{e}</span>')
            elif t in BUILTIN or t[:1].isupper() and t.isupper() and len(t) > 1:
                out.append(f'<span class="tk-b">{e}</span>')
            elif s[m.end():m.end() + 1] == "(":
                out.append(f'<span class="tk-f">{e}</span>')
            else:
                out.append(e)
            prev = t
            pos = m.end()
            continue
        else:
            out.append(f'<span class="tk-o">{e}</span>' if t in "=+-*/<>!%:" else e)
        prev = None
        pos = m.end()
    out.append(html.escape(s[pos:]))
    return "".join(out)


def code(rel, ranges, classes=""):
    """Verbatim lines from a source file with their real line numbers; '…' between ranges."""
    lines = (ROOT / rel).read_text(encoding="utf-8").splitlines()
    parts = [tuple(map(int, r.split("-"))) for r in ranges.split(",")]
    out, idx = [], 0
    for pi, (a, b) in enumerate(parts):
        state = {"doc": False}
        # find whether line a starts inside an open docstring
        opened = False
        for prior in lines[:a - 1]:
            if prior.count('"""') % 2 == 1:
                opened = not opened
        state["doc"] = opened
        if pi:
            out.append('<span class="L gap"><span class="n">…</span></span>')
        for n in range(a, b + 1):
            out.append(f'<span class="L" data-l="{n}" style="--i:{idx}"><span class="n">{n}</span>{highlight(lines[n - 1], state)}</span>')
            idx += 1
    first, last = parts[0][0], parts[-1][1]
    name = rel.split("/")[-1]
    cls = ("code " + classes.replace("|", " ")).strip()
    return (f'<figure class="{cls}" dir="ltr"><figcaption><span class="dots"><i></i><i></i><i></i></span>'
            f'<span class="fn">{html.escape(rel)}</span><span class="rg">{first}–{last}</span></figcaption>'
            f'<pre>{"".join(out)}</pre></figure>')


t = TPL.read_text(encoding="utf-8")
t = re.sub(r"\{\{FILE:([\w.\-]+)\}\}", lambda m: (HERE / m.group(1)).read_text(encoding="utf-8"), t)
t = t.replace("{{FONTS:site}}", fonts())
t = re.sub(r"\{\{JSON:([^}]+)\}\}", lambda m: json.dumps(json.loads((ROOT / m.group(1)).read_text(encoding="utf-8")), ensure_ascii=False), t)
t = re.sub(r"\{\{IMG:(\w+)\}\}", lambda m: IMG[m.group(1)], t)
t = re.sub(r"\{\{CODE:([^:}]+):([\d,\-]+)(?:\|([\w |]+))?\}\}", lambda m: code(m.group(1), m.group(2), m.group(3) or ""), t)
left = re.findall(r"\{\{[A-Z]+:[^}]*\}\}", t)
if left:
    sys.exit(f"unresolved placeholders: {left}")
OUT.write_text(t, encoding="utf-8")
print(OUT, round(OUT.stat().st_size / 1024), "KB")
