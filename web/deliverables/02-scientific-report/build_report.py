"""Build the TrafficSim scientific report as PDF (HTML + headless Chrome) and DOCX (python-docx).

Run from anywhere:  python web/deliverables/02-scientific-report/build_report.py

Both outputs come from the same content source (report_content.py). Code listings are read from
TrafficSim/ by line range, so they are verbatim and keep their real line numbers. The figures,
charts and worked examples are produced by the scripts in src/ (run them first if they changed):

    python src/make_examples.py     # runs the original engine -> src/examples.json
    python src/make_charts.py       # results.json -> figures/chart-*.png
    python src/make_flowcharts.py   # figures/flow-*.png, figures/grid-dijkstra.png
"""
from __future__ import annotations

import copy
import html
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                       # repository root (…/traffic)
DELIV = HERE.parent                          # web/deliverables
FIGDIR = HERE / "figures"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
PDF_OUT = HERE / "TrafficSim-Scientific-Report.pdf"
DOCX_OUT = HERE / "TrafficSim-Scientific-Report.docx"
HTML_OUT = HERE / "report.html"
MAX_PAGES = 15

sys.path.insert(0, str(HERE))
import report_content as C  # noqa: E402

# ----- figures from the shared diagram folder (titles baked into the PNGs are cropped off) ---------

FIG_SOURCES = {
    "fig1-uml-engine.png": (DELIV / "assets/diagrams/fig1-uml-engine.png", 92),
    "fig3-light-state-machine.png": (DELIV / "assets/diagrams/fig3-light-state-machine.png", 88),
}


def prepare_figures():
    FIGDIR.mkdir(exist_ok=True)
    for name, (src, crop_top) in FIG_SOURCES.items():
        img = Image.open(src)
        img.crop((0, crop_top, img.width, img.height)).save(FIGDIR / name)


# ----- special blocks generated from repository data ----------------------------------------------

TEST_TOPICS = {
    "TrafficLightTests": "cycle G3/Y1/R5, flow on green and yellow, priority at the front, queue capacity",
    "CrossroadLightsTests": "four separate lights, per-axis alternation, streets only to neighbours",
    "DirectionTests": "entry light opposite the first move, arrival side, independent queues",
    "FlowInCityTests": "green + yellow release 7 vehicles per cycle",
    "CapacityTests": "full street, full queue, waiting on the street, blocked queue",
    "PriorityTests": "priority passes red but respects street capacity",
    "RoadworksTests": "closing both directions, avoiding closed roads, re-routing, waiting without a route",
    "ShortestPathTests": "Manhattan distance, same start and goal, travel time as weight",
    "StatisticsTests": "travel, driving and waiting time; vehicle register",
    "CommandLineTests": "every command runs, friendly errors, exit",
    "TranslationTests": "every text in both languages, translated errors, statuses and events",
    "StartupTests": "language question, program arguments",
    "MenuTests": "menus: add with confirmation, cancel, roadworks, time, settings, demos, Arabic",
    "ArabicDisplayTests": "letter joining, right-to-left order, numbers and English kept, options",
}


def engine_tests_table():
    src = (ROOT / "TrafficSim/tests/test_traffic_sim.py").read_text(encoding="utf-8").splitlines()
    rows, current, total = [], None, 0
    for line in src:
        m = re.match(r"class (\w+)\(", line)
        if m:
            current = [m.group(1), 0]
            rows.append(current)
            continue
        if re.match(r"    def (test_\w+)\(", line) and current:
            current[1] += 1
            total += 1
    assert total == 59, total
    body = [[f"`{name}`", str(n), TEST_TOPICS[name]] for name, n in rows if n]
    body.append(["**Total**", f"**{total}**", "all pass (`python -m unittest discover -s tests -t .`)"])
    return C.TABLE("tab:tests", "Unit tests by class (`TrafficSim/tests/test_traffic_sim.py`), counted from the file.",
                   ["Test class", "Tests", "What is checked"], body, widths=[0.25, 0.07, 0.68], small=True)


def expand(blocks):
    out = []
    for b in blocks:
        out.append({"engine_tests_table": engine_tests_table}[b["kind"]]() if b["t"] == "special" else b)
    return out


# ----- pre-pass: numbering, cross-references, citations -------------------------------------------

class Doc:
    def __init__(self):
        self.body = expand(copy.deepcopy(C.BODY))
        self.labels, self.cites, self.headings = {}, {}, []
        self.figures, self.tables, self.listings = [], [], []
        ch = sec = nf = nt = nl = ne = 0
        for b in self.body:
            t = b["t"]
            if t == "h":
                if b["level"] == 1:
                    ch += 1
                    sec = 0
                    b["num"] = str(ch)
                    label = f"Section {ch}"
                else:
                    sec += 1
                    b["num"] = f"{ch}.{sec}"
                    label = f"Section {b['num']}"
                b["anchor"] = (b["id"] or f"h{len(self.headings)}").replace(":", "-")
                if b["id"]:
                    self.labels[b["id"]] = label
                self.headings.append(b)
            elif t in ("fig", "figs"):
                nf += 1
                b["num"], b["anchor"] = nf, b["id"].replace(":", "-")
                self.labels[b["id"]] = f"Fig. {nf}"
                self.figures.append(b)
            elif t == "table":
                nt += 1
                b["num"], b["anchor"] = nt, b["id"].replace(":", "-")
                self.labels[b["id"]] = f"Table {nt}"
                self.tables.append(b)
            elif t in ("code", "console"):
                nl += 1
                b["num"], b["anchor"] = nl, b["id"].replace(":", "-")
                self.labels[b["id"]] = f"Listing {nl}"
                self.listings.append(b)
                if t == "code":
                    b["lines"] = read_code(b)
            elif t == "eq":
                ne += 1
                b["num"] = ne
                self.labels[b["id"]] = f"({ne})"
        for text in self._texts():
            for group in re.findall(r"\[@([^\]]+)\]", text):
                for key in [k.strip().lstrip("@") for k in group.split(";")]:
                    if key not in C.REFERENCES:
                        raise KeyError(key)
                    self.cites.setdefault(key, len(self.cites) + 1)
        unused = set(C.REFERENCES) - set(self.cites)
        if unused:
            raise ValueError(f"references never cited: {unused}")

    def _texts(self):
        for b in self.body:
            t = b["t"]
            if t in ("p", "h"):
                yield b["text"]
            elif t in ("ul", "ol"):
                yield from b["items"]
            elif t == "table":
                yield b["caption"]
                for row in b["rows"]:
                    yield from row
            elif t in ("fig", "figs", "code", "console"):
                yield b["caption"]
            elif t == "box":
                yield b["text"]

    def resolve(self, text):
        def cite(m):
            keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
            return ", ".join(f"[{self.cites[k]}]" for k in keys)
        text = re.sub(r"\[@([^\]]+)\]", cite, text)

        def ref(m):
            key = m.group(1)
            if key not in self.labels:
                raise KeyError(key)
            return self.labels[key]
        return re.sub(r"\{((?:fig|tab|lst|eq|sec):[^}]+)\}", ref, text)

    def references(self):
        return [C.REFERENCES[k] for k, _ in sorted(self.cites.items(), key=lambda kv: kv[1])]


def read_code(block):
    lines = (ROOT / block["path"]).read_text(encoding="utf-8").splitlines()
    out = []
    for i, (a, b) in enumerate(block["segments"]):
        if i:
            out.append((None, "# \u2026"))
        for n in range(a, b + 1):
            out.append((n, lines[n - 1]))
    return out


def code_range_text(block):
    parts = [f"{a}\u2013{b}" if a != b else str(a) for a, b in block["segments"]]
    return f"`{block['path']}`, lines " + ", ".join(parts)


# ----- inline markup ------------------------------------------------------------------------------

TOKEN = re.compile(r"(`[^`]+`)|(\*\*.+?\*\*)|(\*[^*\s][^*]*?\*)")


def runs(text, style=frozenset()):
    """Split inline markup into (text, styles) runs. styles ⊂ {'b', 'i', 'code'}."""
    out, pos = [], 0
    for m in TOKEN.finditer(text):
        if m.start() > pos:
            out.append((text[pos:m.start()], style))
        tok = m.group(0)
        if m.group(1):
            out.append((tok[1:-1], style | {"code"}))
        elif m.group(2):
            out.extend(runs(tok[2:-2], style | {"b"}))
        else:
            out.extend(runs(tok[1:-1], style | {"i"}))
        pos = m.end()
    if pos < len(text):
        out.append((text[pos:], style))
    return out


def plain(text):
    return "".join(t for t, _ in runs(text))


def to_html(text):
    parts = []
    for t, st in runs(text):
        s = html.escape(t)
        if "code" in st:
            s = f"<code>{s}</code>"
        if "i" in st:
            s = f"<em>{s}</em>"
        if "b" in st:
            s = f"<strong>{s}</strong>"
        parts.append(s)
    return "".join(parts)


LIGHT = re.compile(r"^([GYR])(\d+)$")
LIGHT_FILL = {"G": "#DCF5E6", "Y": "#FFF1C9", "R": "#FCE1DE"}
LIGHT_INK = {"G": "#0B7A3B", "Y": "#8A5A00", "R": "#B42318"}

# ----- HTML ---------------------------------------------------------------------------------------

CSS = r"""
@page { size: A4; margin: 19mm 18mm 19mm 18mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: Cambria, Georgia, "Times New Roman", serif; font-size: 10.5pt; line-height: 1.33;
       color: #111; margin: 0; text-align: justify; hyphens: auto; }
p { margin: 0 0 5pt 0; orphans: 3; widows: 3; }
a { color: inherit; text-decoration: none; }
code { font-family: Consolas, "Courier New", monospace; font-size: 9pt; background: #f2f3f5;
       padding: 0 2px; border-radius: 2px; overflow-wrap: anywhere; hyphens: none; }
h1, h2 { font-family: Cambria, Georgia, serif; color: #0b1020; text-align: left; hyphens: none;
         break-after: avoid; page-break-after: avoid; }
h1 { font-size: 15.5pt; margin: 16pt 0 7pt 0; padding-bottom: 3pt; border-bottom: 1pt solid #0b1020; }
h1 .num { color: #2f54eb; margin-right: 9pt; }
h2 { font-size: 12pt; margin: 10pt 0 4pt 0; }
h2 .num { margin-right: 7pt; color: #445; }
ul, ol { margin: 0 0 6pt 0; padding-left: 18pt; }
li { margin-bottom: 2pt; }
figure { margin: 7pt 0 9pt 0; text-align: center; break-inside: avoid; page-break-inside: avoid; }
figure img { max-width: 100%; }
.row { display: flex; gap: 10pt; justify-content: center; align-items: flex-end; }
.row .cell { text-align: center; }
.row .sub { font-size: 9pt; color: #333; margin-top: 2pt; }
figcaption, .tcap, .lcap { font-size: 9pt; line-height: 1.28; text-align: left; color: #222; }
figcaption { margin-top: 4pt; }
.tcap, .lcap { margin: 7pt 0 3pt 0; break-after: avoid; page-break-after: avoid; }
.cap-label { font-weight: bold; }
.twrap, .lwrap { break-inside: avoid; page-break-inside: avoid; }
.lwrap.long { break-inside: auto; page-break-inside: auto; }
.lwrap.long .lcap { break-after: avoid; }
.console .ln { break-inside: avoid; }
table.data { border-collapse: collapse; width: 100%; font-size: 9.2pt; line-height: 1.25;
             margin-bottom: 9pt; text-align: left; hyphens: none; }
table.data.small { font-size: 8.4pt; }
table.data th { background: #e9ecf3; font-weight: bold; border-top: 1pt solid #0b1020;
                border-bottom: 0.8pt solid #0b1020; padding: 2.5pt 4pt; vertical-align: bottom; }
table.data td { border-bottom: 0.4pt solid #c9cdd6; padding: 2pt 4pt; vertical-align: top; }
table.data tr { break-inside: avoid; page-break-inside: avoid; }
table.data tr:last-child td { border-bottom: 1pt solid #0b1020; }
table.data code { font-size: 8pt; background: none; padding: 0; }
td.lt { text-align: center; font-weight: bold; }
.eq { display: flex; align-items: center; margin: 4pt 0 7pt 0; break-inside: avoid; }
.eq .body { flex: 1; text-align: center; font-style: italic; font-size: 11pt; }
.eq .no { width: 30pt; text-align: right; }
.listing, .console { font-family: Consolas, "Courier New", monospace; font-size: 8pt; line-height: 1.22;
           background: #f6f7f9; border-left: 2pt solid #2f54eb; padding: 4pt 6pt 4pt 0;
           margin: 0 0 9pt 0; text-align: left; hyphens: none; }
.console { background: #0f172a; color: #e5e7eb; border-left: 2pt solid #12a150; padding: 5pt 8pt;
           border-radius: 3pt; }
.console .ln { display: block; white-space: pre-wrap; unicode-bidi: plaintext; text-align: start; }
.console .cmdl { color: #86efac; }
.console .ar { font-family: "Segoe UI", Tahoma, Arial, sans-serif; font-size: 8.8pt; }
.listing .l { display: flex; }
.listing .ln { flex: 0 0 28pt; text-align: right; padding-right: 8pt; color: #8a8fa3; }
.listing .tx { flex: 1; white-space: pre-wrap; overflow-wrap: anywhere; }
.box { border: 1pt solid #2f54eb; background: #eef2ff; border-radius: 4pt; padding: 6pt 9pt;
       margin: 6pt 0 9pt 0; break-inside: avoid; text-align: left; }
.box .bt { font-weight: bold; color: #1d3bc7; margin-bottom: 2pt; font-size: 10pt; }
/* cover */
.cover { height: 257mm; display: flex; flex-direction: column; align-items: center; text-align: center;
         break-after: page; page-break-after: always; }
.cover .inst { font-size: 13pt; line-height: 1.5; margin-top: 4mm; }
.cover .inst b { font-size: 15pt; }
.cover .rule { width: 60%; border-top: 1.2pt solid #0b1020; margin: 16mm 0 12mm 0; }
.cover .title { font-size: 22pt; font-weight: bold; line-height: 1.25; color: #0b1020; margin: 0 8mm; }
.cover .sub { font-size: 13pt; margin-top: 7mm; font-style: italic; }
.cover .course { font-size: 11.5pt; margin-top: 6mm; }
.cover table { margin-top: 14mm; border-collapse: collapse; font-size: 11.5pt; }
.cover table td { padding: 3pt 10pt; text-align: left; }
.cover table th { padding: 3pt 10pt; text-align: left; border-bottom: 0.8pt solid #0b1020; }
.cover .sup { margin-top: 12mm; font-size: 12pt; line-height: 1.6; }
.cover .date { margin-top: auto; font-size: 12pt; }
.front { break-after: page; page-break-after: always; }
.front h1 { margin-top: 0; }
.keywords { margin-top: 6pt; font-style: italic; }
.toc { font-size: 10.3pt; margin-top: 4pt; }
.toc .e { display: flex; align-items: baseline; margin: 1.6pt 0; }
.toc .e .t { flex: 0 1 auto; padding-right: 4pt; text-align: left; }
.toc .e .d { flex: 1 1 auto; border-bottom: 1pt dotted #9aa0ad; transform: translateY(-3pt); min-width: 10pt; }
.toc .e .p { flex: 0 0 auto; padding-left: 4pt; min-width: 18pt; text-align: right; }
.toc .l1 { font-weight: bold; margin-top: 4pt; }
.toc .l2 { padding-left: 16pt; }
.refs p { padding-left: 24pt; text-indent: -24pt; text-align: left; font-size: 9.8pt; margin-bottom: 3pt; }
"""


def html_table(d, b):
    cls = "data small" if b["small"] else "data"
    cols = ""
    if b["widths"]:
        cols = "<colgroup>" + "".join(f'<col style="width:{w * 100:.1f}%">' for w in b["widths"]) + "</colgroup>"
    head = "".join(f"<th>{to_html(d.resolve(h))}</th>" for h in b["header"])
    body = []
    for row in b["rows"]:
        cells = []
        for c in row:
            m = LIGHT.match(c) if b.get("lights") else None
            if m:
                k = m.group(1)
                cells.append(f'<td class="lt" style="background:{LIGHT_FILL[k]};color:{LIGHT_INK[k]}">{c}</td>')
            else:
                cells.append(f"<td>{to_html(d.resolve(c))}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    cap = (f'<div class="tcap" id="{b["anchor"]}"><span class="cap-label">Table {b["num"]}.</span> '
           f'{to_html(d.resolve(b["caption"]))}</div>')
    return (f'<div class="twrap">{cap}<table class="{cls}">{cols}<thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def html_code(d, b):
    cap = (f'<div class="lcap" id="{b["anchor"]}"><span class="cap-label">Listing {b["num"]}.</span> '
           f'{to_html(d.resolve(b["caption"]))} ({to_html(code_range_text(b))})</div>')
    rows = [f'<div class="l"><span class="ln">{"" if n is None else n}</span>'
            f'<span class="tx">{html.escape(line) or "&#8203;"}</span></div>' for n, line in b["lines"]]
    return f'<div class="lwrap">{cap}<div class="listing">{"".join(rows)}</div></div>'


def html_console(d, b):
    cap = (f'<div class="lcap" id="{b["anchor"]}"><span class="cap-label">Listing {b["num"]}.</span> '
           f'{to_html(d.resolve(b["caption"]))}</div>')
    rows = []
    for line in b["text"].split("\n"):
        cls = "ln cmdl" if line.startswith("> ") else "ln"
        if any("\u0600" <= ch <= "\u06ff" for ch in line):
            cls += " ar"    # Consolas has no joined Arabic letters: use a proportional Arabic font
        rows.append(f'<span class="{cls}">{html.escape(line) or "&#8203;"}</span>')
    wrap = "lwrap" if len(rows) <= 18 else "lwrap long"   # long output may continue on the next page
    return f'<div class="{wrap}">{cap}<div class="console">{"".join(rows)}</div></div>'


def toc_entry(anchor, text, page, cls):
    return (f'<a class="e {cls}" href="#{anchor}"><span class="t">{text}</span>'
            f'<span class="d"></span><span class="p">{page}</span></a>')


def build_html(d, pages):
    m = C.META
    out = [f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(m["title"])}</title>'
           f"<style>{CSS}</style></head><body>"]
    students = "".join(f"<tr><td>{html.escape(s)}</td><td>{C.BLANK}</td></tr>" for s in m["students"])
    out.append(f"""
<section class="cover">
  <div class="inst"><b>{m['university']}</b><br>{m['college']}<br>{m['department']}<br>{m['stage']}</div>
  <div class="rule"></div>
  <div class="title">{html.escape(m['title'])}</div>
  <div class="sub">{m['subtitle']}</div>
  <div class="course">Course: {C.BLANK}</div>
  <table><thead><tr><th>Prepared by</th><th>Student ID</th></tr></thead><tbody>{students}</tbody></table>
  <div class="sup">Supervised by<br><b>{m['supervisor']}</b><br>Supervisor\u2019s full name: {C.BLANK}</div>
  <div class="date">Submission date: {C.BLANK}</div>
</section>""")
    out.append('<section class="front"><h1 id="abstract">Abstract</h1>')
    out += [f"<p>{to_html(p)}</p>" for p in C.ABSTRACT]
    out.append(f'<p class="keywords">{to_html(C.KEYWORDS)}</p>')
    out.append('<h1 id="contents">Contents</h1><div class="toc">')
    for h in d.headings:
        text = f'{h["num"]}\u2002{plain(h["text"])}'
        out.append(toc_entry(h["anchor"], html.escape(text), pages.get(h["anchor"], ""), f'l{h["level"]}'))
    out.append(toc_entry("references", "References", pages.get("references", ""), "l1"))
    out.append("</div></section>")

    for b in d.body:
        t = b["t"]
        if t == "h":
            tag = "h1" if b["level"] == 1 else "h2"
            out.append(f'<{tag} id="{b["anchor"]}"><span class="num">{b["num"]}</span>{to_html(b["text"])}</{tag}>')
        elif t == "p":
            out.append(f"<p>{to_html(d.resolve(b['text']))}</p>")
        elif t in ("ul", "ol"):
            items = "".join(f"<li>{to_html(d.resolve(i))}</li>" for i in b["items"])
            out.append(f"<{t}>{items}</{t}>")
        elif t == "eq":
            out.append(f'<div class="eq"><span class="no"></span><span class="body">{html.escape(b["text"])}</span>'
                       f'<span class="no">({b["num"]})</span></div>')
        elif t == "table":
            out.append(html_table(d, b))
        elif t == "fig":
            out.append(f'<figure id="{b["anchor"]}"><img src="figures/{b["src"]}" style="width:{b["width"] * 100:.0f}%">'
                       f'<figcaption><span class="cap-label">Fig. {b["num"]}.</span> {to_html(d.resolve(b["caption"]))}'
                       f"</figcaption></figure>")
        elif t == "figs":
            cells = "".join(f'<div class="cell" style="width:{w * 100 - 2:.0f}%"><img src="figures/{src}" style="width:100%">'
                            + (f'<div class="sub">{html.escape(lab)}</div>' if lab else "") + "</div>"
                            for src, w, lab in b["items"])
            out.append(f'<figure id="{b["anchor"]}"><div class="row">{cells}</div>'
                       f'<figcaption><span class="cap-label">Fig. {b["num"]}.</span> {to_html(d.resolve(b["caption"]))}'
                       f"</figcaption></figure>")
        elif t == "code":
            out.append(html_code(d, b))
        elif t == "console":
            out.append(html_console(d, b))
        elif t == "box":
            out.append(f'<div class="box"><div class="bt">{html.escape(b["title"])}</div>{to_html(d.resolve(b["text"]))}</div>')
    out.append('<section class="refs"><h1 id="references">References</h1>')
    out += [f"<p>[{i}]\u2003{to_html(r)}</p>" for i, r in enumerate(d.references(), 1)]
    out.append("</section></body></html>")
    return "\n".join(out)


def chrome_pdf(html_path, pdf_path):
    for attempt in range(3):
        profile = tempfile.mkdtemp(prefix="trafficsim-report-chrome-")
        proc = subprocess.Popen([str(CHROME), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                                 "--no-first-run", "--disable-extensions", f"--user-data-dir={profile}",
                                 "--allow-file-access-from-files", f"--print-to-pdf={pdf_path}", html_path.as_uri()],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            proc.wait(timeout=90)
            shutil.rmtree(profile, ignore_errors=True)
            if pdf_path.exists():
                return
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
    raise RuntimeError("Chrome did not print the PDF")


def page_map(pdf_path, anchors):
    """anchor -> 1-based page, from the link destinations Chrome writes for href="#anchor"."""
    import pymupdf
    doc = pymupdf.open(pdf_path)
    found = {}
    for page in doc:
        for link in page.get_links():
            name = link.get("nameddest") or link.get("name") or ""
            target = link.get("page", -1)
            if name in anchors and target is not None and target >= 0:
                found.setdefault(name, target + 1)
    doc.close()
    return found


def finish_pdf(raw_pdf, out_pdf, outline):
    import pymupdf
    doc = pymupdf.open(raw_pdf)
    n = doc.page_count
    for i, page in enumerate(doc):
        if i == 0:
            continue
        w = page.rect.width
        label = str(i + 1)
        tl = pymupdf.get_text_length(label, fontname="tiro", fontsize=10)
        page.insert_text(((w - tl) / 2, page.rect.height - 28), label, fontname="tiro", fontsize=10,
                         color=(0.2, 0.2, 0.2))
        head = C.META["running"]
        hl = pymupdf.get_text_length(head, fontname="tiit", fontsize=8.5)
        page.insert_text((w - 51 - hl, 38), head, fontname="tiit", fontsize=8.5, color=(0.45, 0.45, 0.5))
        page.draw_line((51, 43), (w - 51, 43), color=(0.75, 0.76, 0.8), width=0.4)
    doc.set_toc([[lvl, title, p] for lvl, title, p in outline if p])
    doc.set_metadata({"title": C.META["title"], "subject": C.META["subtitle"],
                      "author": ", ".join(C.META["students"]),
                      "keywords": "traffic simulation, Dijkstra, Python, object-oriented design"})
    doc.save(out_pdf, garbage=3, deflate=True)
    doc.close()
    return n


def build_pdf(d):
    anchors = {"abstract", "contents", "references"} | {h["anchor"] for h in d.headings}
    raw = HERE / "_pass.pdf"
    pages = {}
    for _ in range(3):
        HTML_OUT.write_text(build_html(d, pages), encoding="utf-8")
        if raw.exists():
            raw.unlink()
        chrome_pdf(HTML_OUT, raw)
        new = page_map(raw, anchors - {"abstract", "contents"})
        missing = anchors - {"abstract", "contents"} - set(new)
        if missing:
            raise RuntimeError(f"no page found for {sorted(missing)[:8]} …")
        if new == pages:
            break
        pages = new
    outline = [[1, "Abstract", 2], [1, "Contents", 2]]
    for h in d.headings:
        outline.append([h["level"], f'{h["num"]} {plain(h["text"])}', pages[h["anchor"]]])
    outline.append([1, "References", pages["references"]])
    n = finish_pdf(raw, PDF_OUT, outline)
    raw.unlink()
    return n, pages


# ----- DOCX ---------------------------------------------------------------------------------------

def build_docx(d):
    from docx import Document
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt, RGBColor

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.top_margin = sec.bottom_margin = Mm(19)
    sec.left_margin = sec.right_margin = Mm(18)
    sec.header_distance = sec.footer_distance = Mm(9)
    text_width = Mm(174)

    def set_font(style, name, size=None, bold=None, color=None, italic=None):
        style.font.name = name
        rpr = style.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rfonts.set(qn(attr), name)
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
            if rfonts.get(qn(attr)) is not None:
                del rfonts.attrib[qn(attr)]
        if size:
            style.font.size = Pt(size)
        if bold is not None:
            style.font.bold = bold
        if italic is not None:
            style.font.italic = italic
        if color is not None:
            style.font.color.rgb = RGBColor.from_string(color)

    styles = doc.styles
    set_font(styles["Normal"], "Cambria", 10.5)
    styles["Normal"].paragraph_format.space_after = Pt(5)
    styles["Normal"].paragraph_format.line_spacing = 1.1
    for name, size, before, after in (("Heading 1", 15, 14, 6), ("Heading 2", 12, 9, 4)):
        st = styles[name]
        set_font(st, "Cambria", size, bold=True, color="0B1020")
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True
    cap = styles["Caption"]
    set_font(cap, "Cambria", 9, bold=False, color="222222", italic=False)
    cap.paragraph_format.space_after = Pt(7)

    def new_style(name, base="Normal"):
        st = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = styles[base]
        return st

    code = new_style("Code")
    set_font(code, "Consolas", 8)
    pf = code.paragraph_format
    pf.space_after = pf.space_before = Pt(0)
    pf.line_spacing = 1.0
    pf.left_indent, pf.first_line_indent = Mm(9), Mm(-9)
    pf.tab_stops.add_tab_stop(Mm(9))
    front = new_style("Front Heading")
    set_font(front, "Cambria", 15, bold=True, color="0B1020")
    front.paragraph_format.space_after = Pt(8)
    front.paragraph_format.keep_with_next = True
    tabletext = new_style("Table Text")
    set_font(tabletext, "Cambria", 8.5)
    tabletext.paragraph_format.space_after = Pt(0)
    tabletext.paragraph_format.line_spacing = 1.0
    refst = new_style("Reference")
    set_font(refst, "Cambria", 9.5)
    refst.paragraph_format.left_indent, refst.paragraph_format.first_line_indent = Mm(9), Mm(-9)
    refst.paragraph_format.tab_stops.add_tab_stop(Mm(9))

    def shade(element_pr, fill):
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill)
        element_pr.append(shd)

    def add_runs(par, text, size=None, base_bold=False):
        for t, st in runs(text):
            r = par.add_run(t)
            if "b" in st or base_bold:
                r.bold = True
            if "i" in st:
                r.italic = True
            if "code" in st:
                r.font.name = "Consolas"
                r._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), "Consolas")
                r.font.size = Pt((size or 10.5) - 1.5)
            elif size:
                r.font.size = Pt(size)
        return par

    def add_field(par, instr, cached=""):
        for kind, extra in (("begin", None), (None, instr), ("separate", None)):
            r = par.add_run()
            if kind:
                fc = OxmlElement("w:fldChar")
                fc.set(qn("w:fldCharType"), kind)
                r._element.append(fc)
            else:
                it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve")
                it.text = f" {extra} "
                r._element.append(it)
        par.add_run(cached)
        r = par.add_run()
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "end")
        r._element.append(fc)

    def caption(word, num, text, seq):
        par = doc.add_paragraph(style="Caption")
        r = par.add_run(f"{word} ")
        r.bold = True
        add_field(par, f"SEQ {seq} \\* ARABIC", str(num))
        par.runs[-1].bold = True
        par.add_run(". ").bold = True
        add_runs(par, text, size=9)
        return par

    def no_borders(table):
        tblpr = table._tbl.tblPr
        b = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            e = OxmlElement(f"w:{edge}")
            e.set(qn("w:val"), "nil")
            b.append(e)
        tblpr.append(b)

    # --- cover
    m = C.META
    for txt, size, bold in ((m["university"], 16, True), (m["college"], 13, False),
                            (m["department"], 13, False), (m["stage"], 13, False)):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(txt)
        r.font.size, r.bold = Pt(size), bold
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(60)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(m["title"])
    r.font.size, r.bold = Pt(21), True
    r.font.color.rgb = RGBColor.from_string("0B1020")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(m["subtitle"])
    r.italic, r.font.size = True, Pt(13)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(30)
    p.add_run(f"Course: {C.BLANK}").font.size = Pt(12)
    t = doc.add_table(rows=1 + len(m["students"]), cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, h in enumerate(("Prepared by", "Student ID")):
        t.rows[0].cells[j].paragraphs[0].add_run(h).bold = True
    for i, s in enumerate(m["students"], 1):
        t.rows[i].cells[0].text = s
        t.rows[i].cells[1].text = C.BLANK
    for txt, bold, before in (("Supervised by", False, 30), (m["supervisor"], True, 0),
                              (f"Supervisor\u2019s full name: {C.BLANK}", False, 0),
                              (f"Submission date: {C.BLANK}", False, 40)):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(txt)
        r.bold, r.font.size = bold, Pt(12)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # --- header/footer (not on the cover)
    sec.different_first_page_header_footer = True
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(fp, "PAGE", "2")
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run(m["running"])
    hr.italic, hr.font.size = True, Pt(8.5)
    hr.font.color.rgb = RGBColor.from_string("6B6F80")

    # --- abstract and contents
    doc.add_paragraph("Abstract", style="Front Heading")
    for ptxt in C.ABSTRACT:
        add_runs(doc.add_paragraph(), ptxt).alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p = add_runs(doc.add_paragraph(), C.KEYWORDS)
    for r in p.runs:
        r.italic = True
    doc.add_paragraph("Contents", style="Front Heading")
    first = doc.add_paragraph()
    add_field(first, 'TOC \\o "1-2" \\h \\z \\u',
              "Right-click and choose Update Field (or press F9) to fill in the table of contents.")
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # --- body
    def add_table(b):
        caption("Table", b["num"], d.resolve(b["caption"]), "Table").paragraph_format.keep_with_next = True
        ncols = len(b["header"])
        t = doc.add_table(rows=1 + len(b["rows"]), cols=ncols)
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        widths = b["widths"] or [1 / ncols] * ncols
        size = 8 if b["small"] else 9
        for i, row in enumerate([b["header"]] + b["rows"]):
            for j, val in enumerate(row):
                cell = t.rows[i].cells[j]
                cell.width = int(text_width * widths[j])
                par = cell.paragraphs[0]
                par.style = "Table Text"
                lm = LIGHT.match(val) if (b.get("lights") and i) else None
                if lm:
                    k = lm.group(1)
                    r = par.add_run(val)
                    r.bold, r.font.size = True, Pt(size)
                    r.font.color.rgb = RGBColor.from_string(LIGHT_INK[k][1:])
                    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    shade(cell._element.get_or_add_tcPr(), LIGHT_FILL[k][1:])
                else:
                    add_runs(par, d.resolve(val), size=size, base_bold=(i == 0))
                if i == 0:
                    shade(cell._element.get_or_add_tcPr(), "E9ECF3")
        th = OxmlElement("w:tblHeader")
        th.set(qn("w:val"), "true")
        t.rows[0]._tr.get_or_add_trPr().append(th)
        for row in t.rows:
            cant = OxmlElement("w:cantSplit")
            cant.set(qn("w:val"), "true")
            row._tr.get_or_add_trPr().append(cant)
        doc.add_paragraph().paragraph_format.space_after = Pt(0)

    def code_lines(lines, fill, color=None, rtl=False):
        last = len(lines) - 1
        for k, (num, line) in enumerate(lines):
            par = doc.add_paragraph(style="Code")
            shade(par._p.get_or_add_pPr(), fill)
            if k < last and len(lines) <= 45:
                par.paragraph_format.keep_with_next = True
            if num is not None:
                rn = par.add_run(f"{num}\t")
                rn.font.color.rgb = RGBColor.from_string("8A8FA3")
            elif color is None:
                par.add_run("\t")
            else:
                par.paragraph_format.left_indent = Mm(3)
                par.paragraph_format.first_line_indent = Mm(0)
            rt = par.add_run(line)
            if color:
                rt.font.color.rgb = RGBColor.from_string("86EFAC" if line.startswith("> ") else color)
            if rtl and any("\u0600" <= ch <= "\u06ff" for ch in line):
                bidi = OxmlElement("w:bidi")
                par._p.get_or_add_pPr().append(bidi)
                rt._element.get_or_add_rPr().append(OxmlElement("w:rtl"))
        doc.add_paragraph().paragraph_format.space_after = Pt(0)

    for b in d.body:
        t = b["t"]
        if t == "h":
            doc.add_heading(f'{b["num"]}  {plain(b["text"])}', level=b["level"])
        elif t == "p":
            add_runs(doc.add_paragraph(), d.resolve(b["text"])).alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif t in ("ul", "ol"):
            st = "List Bullet" if t == "ul" else "List Number"
            for item in b["items"]:
                add_runs(doc.add_paragraph(style=st), d.resolve(item)).paragraph_format.space_after = Pt(2)
        elif t == "eq":
            p = doc.add_paragraph()
            p.paragraph_format.tab_stops.add_tab_stop(Mm(87), WD_TAB_ALIGNMENT.CENTER)
            p.paragraph_format.tab_stops.add_tab_stop(Mm(174), WD_TAB_ALIGNMENT.RIGHT)
            p.add_run("\t" + b["text"]).italic = True
            p.add_run(f"\t({b['num']})")
        elif t == "table":
            add_table(b)
        elif t == "fig":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(str(FIGDIR / b["src"]), width=int(text_width * min(b["width"], 1.0)))
            caption("Figure", b["num"], d.resolve(b["caption"]), "Figure")
        elif t == "figs":
            if len(b["items"]) == 1:
                src, w, lab = b["items"][0]
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.keep_with_next = True
                p.add_run().add_picture(str(FIGDIR / src), width=int(text_width * 0.55))
            else:
                tb = doc.add_table(rows=1, cols=len(b["items"]))
                tb.alignment = WD_TABLE_ALIGNMENT.CENTER
                no_borders(tb)
                for j, (src, w, lab) in enumerate(b["items"]):
                    cell = tb.rows[0].cells[j]
                    cell.width = int(text_width * w)
                    par = cell.paragraphs[0]
                    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    par.add_run().add_picture(str(FIGDIR / src), width=int(text_width * w * 0.92))
                    if lab:
                        lp = cell.add_paragraph(lab)
                        lp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        lp.runs[0].font.size = Pt(9)
            caption("Figure", b["num"], d.resolve(b["caption"]), "Figure")
        elif t == "code":
            caption("Listing", b["num"], d.resolve(b["caption"]) + f" ({code_range_text(b)})", "Listing") \
                .paragraph_format.keep_with_next = True
            code_lines(b["lines"], "F3F4F7")
        elif t == "console":
            caption("Listing", b["num"], d.resolve(b["caption"]), "Listing").paragraph_format.keep_with_next = True
            code_lines([(None, ln) for ln in b["text"].split("\n")], "0F172A", color="E5E7EB", rtl=b["rtl"])
        elif t == "box":
            tb = doc.add_table(rows=1, cols=1)
            tb.alignment = WD_TABLE_ALIGNMENT.CENTER
            cell = tb.rows[0].cells[0]
            cell.width = text_width
            shade(cell._element.get_or_add_tcPr(), "EEF2FF")
            par = cell.paragraphs[0]
            r = par.add_run(b["title"])
            r.bold = True
            r.font.color.rgb = RGBColor.from_string("1D3BC7")
            add_runs(cell.add_paragraph(), d.resolve(b["text"]), size=10)
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
    doc.add_heading("References", level=1)
    for i, ref in enumerate(d.references(), 1):
        add_runs(doc.add_paragraph(style="Reference"), f"[{i}]\t{ref}", size=9.5)

    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    doc.settings.element.append(upd)
    cp = doc.core_properties
    cp.title, cp.subject, cp.author = m["title"], m["subtitle"], ", ".join(m["students"])
    doc.save(DOCX_OUT)


# ----- main ---------------------------------------------------------------------------------------

def main():
    prepare_figures()
    d = Doc()
    n_pages, pages = build_pdf(d)
    build_docx(d)
    print(f"PDF: {PDF_OUT.name}, {n_pages} pages, {PDF_OUT.stat().st_size / 1024:.0f} KB")
    print(f"DOCX: {DOCX_OUT.name}, {DOCX_OUT.stat().st_size / 1024:.0f} KB")
    print(f"figures {len(d.figures)}, tables {len(d.tables)}, listings {len(d.listings)}, "
          f"references {len(d.cites)}")
    for h in d.headings:
        print(f"  p.{pages[h['anchor']]:>3}  {h['num']:<4} {plain(h['text'])}")
    print(f"  p.{pages['references']:>3}  References")
    if n_pages > MAX_PAGES:
        print(f"WARNING: {n_pages} pages > {MAX_PAGES}")


if __name__ == "__main__":
    main()
