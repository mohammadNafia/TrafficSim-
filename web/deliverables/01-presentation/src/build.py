"""Build the self-contained presentation: inline images (base64) and verbatim code excerpts."""
import base64, html, io, re, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]  # repository root
DEL = ROOT / "web/deliverables"
OUT = DEL / "01-presentation/TrafficSim-Presentation.html"
TPL = Path(__file__).with_name("template.html")


def jpg(path, width=1200, q=80, crop=None):
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(crop)
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def png(path, width=None):
    im = Image.open(path)
    if width and im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def svg(path, crop=None):
    s = path.read_text(encoding="utf-8")
    if crop:  # (x, y, w, h) new viewBox; drop fixed width/height so it scales
        x, y, w, h = crop
        s = re.sub(r"width='\d+' height='\d+' viewBox='[^']*'",
                   f"viewBox='{x} {y} {w} {h}' preserveAspectRatio='xMidYMid meet'", s, count=1)
    return "data:image/svg+xml;base64," + base64.b64encode(s.encode("utf-8")).decode()


D = DEL / "assets/diagrams"
S2 = ROOT / "web/docs/screenshots/v2"
IMG = {
    "fig1": svg(D / "fig1-uml-engine.svg", (0, 56, 1180, 704)),
    "fig2": svg(D / "fig2-architecture.svg", (0, 56, 1180, 564)),
    "fig3": svg(D / "fig3-light-state-machine.svg", (0, 44, 900, 336)),
    "fig4": svg(D / "fig4-tick.svg", (160, 56, 580, 466)),
    "fig5": svg(D / "fig5-live-sequence.svg", (0, 50, 1100, 590)),
    "qr": svg(DEL / "assets/qr/trafficsim-live-qr.svg"),
    "e1": png(DEL / "assets/data/chart-e1-load.png"),
    "e3": png(DEL / "assets/data/chart-e3-roadworks.png"),
    "e4": png(DEL / "assets/data/chart-e4-dijkstra.png"),
    "prod_desktop": jpg(DEL / "assets/screenshots/prod-live-desktop-ar.jpg", 922),
    "prod_phone": jpg(DEL / "assets/screenshots/prod-live-phone-ar.jpg", 830, crop=(0, 0, 830, 770)),
    "prod_drawer": jpg(DEL / "assets/screenshots/prod-live-drawer-ar.jpg", 1200),
    "v2_city": jpg(S2 / "02-city.jpg"),
    "v2_amb": jpg(S2 / "05-presentation-ambulance.jpg"),
    "v2_dij": jpg(S2 / "07-dijkstra-trace.jpg"),
    "v2_ar": jpg(S2 / "11-arabic-rtl.jpg"),
    "v2_heat": jpg(S2 / "03-heat-layer.jpg"),
    "v2_lite": jpg(S2 / "10-lite-2d.jpg"),
}


def code(rel, ranges):
    """Verbatim lines from a source file, with their real line numbers; '…' between ranges."""
    lines = (ROOT / rel).read_text(encoding="utf-8").splitlines()
    out = []
    parts = [tuple(map(int, r.split("-"))) for r in ranges.split(",")]
    for i, (a, b) in enumerate(parts):
        if i:
            out.append('<span class="ln">…</span><span class="cl">…</span>')
        for n in range(a, b + 1):
            out.append(f'<span class="ln">{n}</span><span class="cl">{html.escape(lines[n - 1])}</span>')
    first, last = parts[0][0], parts[-1][1]
    label = f"{rel.split('/')[-1]} : {first}–{last}"
    return (f'<figure class="code" dir="ltr"><figcaption>{html.escape(label)}</figcaption>'
            f'<pre>{chr(10).join(out)}</pre></figure>')


t = TPL.read_text(encoding="utf-8")
t = re.sub(r"\{\{IMG:(\w+)\}\}", lambda m: IMG[m.group(1)], t)
t = re.sub(r"\{\{CODE:([^:]+):([\d,\-]+)\}\}", lambda m: code(m.group(1), m.group(2)), t)
left = re.findall(r"\{\{[^}]*\}\}", t)
if left:
    sys.exit(f"unresolved placeholders: {left}")
OUT.write_text(t, encoding="utf-8")
print(OUT, round(OUT.stat().st_size / 1024), "KB")
