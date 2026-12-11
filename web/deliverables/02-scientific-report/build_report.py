"""Build the TrafficSim scientific report as PDF (HTML + headless Chrome) and DOCX (python-docx).

Run from anywhere:  python web/deliverables/02-scientific-report/build_report.py

Both outputs come from the same content source (report_content.py). Code listings are read from
the repository by line range, so they are verbatim and keep their real line numbers.
"""
from __future__ import annotations

import copy
import html
import json
import re
import shutil
import subprocess
import sys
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

sys.path.insert(0, str(HERE))
import report_content as C  # noqa: E402

# ----- figures: copy into figures/, removing the titles baked into the diagram PNGs ----------------

FIG_SOURCES = {
    "fig1-uml-engine.png": (DELIV / "assets/diagrams/fig1-uml-engine.png", 92),
    "fig2-architecture.png": (DELIV / "assets/diagrams/fig2-architecture.png", 92),
    "fig3-light-state-machine.png": (DELIV / "assets/diagrams/fig3-light-state-machine.png", 88),
    "fig4-tick.png": (DELIV / "assets/diagrams/fig4-tick.png", 92),
    "fig5-live-sequence.png": (DELIV / "assets/diagrams/fig5-live-sequence.png", 92),
    "chart-e1-load.png": (DELIV / "assets/data/chart-e1-load.png", 0),
    "chart-e3-roadworks.png": (DELIV / "assets/data/chart-e3-roadworks.png", 0),
    "chart-e4-dijkstra.png": (DELIV / "assets/data/chart-e4-dijkstra.png", 0),
    "prod-live-desktop-ar.jpg": (DELIV / "assets/screenshots/prod-live-desktop-ar.jpg", 0),
    "02-city.jpg": (ROOT / "web/docs/screenshots/v2/02-city.jpg", 0),
    "07-dijkstra-trace.jpg": (ROOT / "web/docs/screenshots/v2/07-dijkstra-trace.jpg", 0),
}


def prepare_figures():
    FIGDIR.mkdir(exist_ok=True)
    for name, (src, crop_top) in FIG_SOURCES.items():
        dst = FIGDIR / name
        if crop_top:
            img = Image.open(src)
            img.crop((0, crop_top, img.width, img.height)).save(dst)
        else:
            shutil.copyfile(src, dst)


# ----- special blocks generated from repository data ----------------------------------------------

def engine_tests_table():
    src = (ROOT / "TrafficSim/tests/test_traffic_sim.py").read_text(encoding="utf-8").splitlines()
    rows, current, total = [], None, 0
    for line in src:
        m = re.match(r"class (\w+)\(", line)
        if m:
            current = [m.group(1), 0, None]
            rows.append(current)
            continue
        m = re.match(r"    def (test_\w+)\(", line)
        if m and current:
            current[1] += 1
            total += 1
            if current[2] is None:
                current[2] = m.group(1)
    assert total == 59, total
    body = [[f"`{name}`", str(n), f"`{first}`"] for name, n, first in rows if n]
    body.append(["**Total**", f"**{total}**", ""])
    return C.TABLE("tab:enginetests",
                   "Engine unit tests by class (`TrafficSim/tests/test_traffic_sim.py`), counted from the file.",
                   ["Test class", "Tests", "First test in the class"], body,
                   widths=[0.3, 0.1, 0.6], small=True)


PROD_TEXT = {
    "concurrent_join": ("8 clients join at once and see each other",
                        lambda c: f"{c['online_seen']} online; join median {c['join_ms_median']} ms, "
                                  f"max {c['join_ms_max']} ms; welcome {c['welcome_kb']} KB"),
    "Tester0-3": ("A guest adds a vehicle", lambda c: f"acknowledged in {c['ack_ms']} ms"),
    "all_clients_see_vehicle": ("The new vehicle reaches every other client",
                                lambda c: f"{c['seen_by']}/{c['of']}; median {c['latency_ms_median']} ms, "
                                          f"max {c['latency_ms_max']} ms"),
    "feed_item_broadcast": ("The feed item is broadcast", lambda c: f"seen by {c['seen_by']}"),
    "duplicate_ignored": ("A repeated action id is applied once",
                          lambda c: f"same answer ({c['retry']['name']}), one vehicle"),
    "guest_reset_refused": ("A guest cannot reset the city", lambda c: f"`{c['error']}`"),
    "invalid_position_refused": ("An invalid position is refused", lambda c: f"`{c['error']}`"),
    "guest_rate_limit": ("Second add within 1.5 s is refused", lambda c: f"`{c['second']}`"),
    "host_key_accepted": ("The host key gives the host role", lambda c: f"role `{c['role']}`"),
    "host_step": ("The host steps the clock",
                  lambda c: f"ack {c['ack_ms']} ms; version {c['version_before']} \u2192 {c['version_after']}"),
    "wrong_key_rejected": ("A wrong host key gives a guest", lambda c: "guest"),
    "same_origin_accepted": ("Same-origin connection accepted", lambda c: "accepted"),
    "foreign_origin_refused": ("Foreign Origin refused", lambda c: "HTTP 403"),
    "reconnect_gets_current_state": ("Reconnect receives the current state",
                                     lambda c: f"{c['join_ms']} ms; version {c['version_before_drop']} "
                                               f"\u2192 {c['version_on_rejoin']}"),
    "arabic_messages": ("Errors are returned in Arabic", lambda c: "Arabic `not_host` message"),
    "server_clock_broadcasts": ("The server clock broadcasts at 1\u00d7",
                                lambda c: f"{c['states_in_5s']} states in 5 s, {c['state_kb_avg']} KB average"),
}


def prod_checks_table():
    data = json.loads((DELIV / "assets/verification/production-multiclient-test.json").read_text(encoding="utf-8"))
    rows = []
    for i, check in enumerate(data["checks"], 1):
        label, detail = PROD_TEXT[check["name"]]
        rows.append([str(i), label, "pass" if check["ok"] else "FAIL", detail(check)])
    assert data["passed"] == data["total"] == len(rows) == 16
    rows.append(["", "**Total**", f"**{data['passed']} / {data['total']}**", ""])
    return C.TABLE("tab:prodtest", "Production multi-client test against the public URL "
                   "(`production-multiclient-test.json`, started " + data["started"] + ").",
                   ["#", "Check", "Result", "Measured"], rows, widths=[0.05, 0.42, 0.11, 0.42], small=True)


# ----- pre-pass: numbering, cross-references, citations -------------------------------------------

def expand(blocks):
    out = []
    for b in blocks:
        if b["t"] == "special":
            out.append({"engine_tests_table": engine_tests_table,
                        "prod_checks_table": prod_checks_table}[b["kind"]]())
        else:
            out.append(b)
    return out


class Doc:
    def __init__(self):
        self.body = expand(copy.deepcopy(C.BODY)) + expand(copy.deepcopy(C.APPENDICES))
        self.labels = {}
        self.cites = {}
        self.headings = []
        self.figures, self.tables, self.listings = [], [], []
        ch = sec = 0
        nf = nt = nl = ne = 0
        for b in self.body:
            t = b["t"]
            if t == "h":
                if b["level"] == 1:
                    if b["numbered"]:
                        ch += 1
                        sec = 0
                        b["num"] = str(ch)
                        label = f"Chapter {ch}"
                    else:
                        b["num"] = ""
                        label = b["text"].split(" \u2014 ")[0]
                        ch_label = label
                else:
                    sec += 1
                    b["num"] = f"{ch}.{sec}" if b.get("numbered", True) and ch else ""
                    label = f"Section {b['num']}"
                b["anchor"] = (b["id"] or f"h{len(self.headings)}").replace(":", "-")
                if b["id"]:
                    self.labels[b["id"]] = label
                self.headings.append(b)
            elif t == "fig":
                nf += 1
                b["num"] = nf
                b["anchor"] = b["id"].replace(":", "-")
                self.labels[b["id"]] = f"Fig. {nf}"
                self.figures.append(b)
            elif t == "table":
                nt += 1
                b["num"] = nt
                b["anchor"] = b["id"].replace(":", "-")
                self.labels[b["id"]] = f"Table {nt}"
                self.tables.append(b)
            elif t == "code":
                nl += 1
                b["num"] = nl
                b["anchor"] = b["id"].replace(":", "-")
                self.labels[b["id"]] = f"Listing {nl}"
                self.listings.append(b)
                b["lines"] = read_code(b)
            elif t == "eq":
                ne += 1
                b["num"] = ne
                self.labels[b["id"]] = f"({ne})"
        # citation order = order of first appearance in the document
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
            elif t in ("fig", "code"):
                yield b["caption"]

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
        return re.sub(r"\{((?:fig|tab|lst|eq|sec|app):[^}]+)\}", ref, text)

    def references(self):
        return [C.REFERENCES[k] for k, _ in sorted(self.cites.items(), key=lambda kv: kv[1])]


def read_code(block):
    path = ROOT / block["path"]
    lines = path.read_text(encoding="utf-8").splitlines()
    marker = "// \u2026" if block["lang"] == "ts" else "# \u2026"
    out = []
    for i, (a, b) in enumerate(block["segments"]):
        if i:
            out.append((None, marker))
        for n in range(a, b + 1):
            out.append((n, lines[n - 1]))
    # trim common indentation would change the text: keep verbatim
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
        s = re.sub(r"(https?://[^\s<,)]+[^\s<,.)])", r'<a href="\1">\1</a>', s) if "code" not in st else s
        if "code" in st:
            s = f"<code>{s}</code>"
        if "i" in st:
            s = f"<em>{s}</em>"
        if "b" in st:
            s = f"<strong>{s}</strong>"
        parts.append(s)
    return "".join(parts)


# ----- HTML ---------------------------------------------------------------------------------------

CSS = r"""
@page { size: A4; margin: 22mm 20mm 22mm 20mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: Cambria, Georgia, "Times New Roman", serif; font-size: 11pt; line-height: 1.36;
       color: #111; margin: 0; text-align: justify; hyphens: auto; }
p { margin: 0 0 6pt 0; orphans: 3; widows: 3; }
a { color: inherit; text-decoration: none; }
code { font-family: Consolas, "Courier New", monospace; font-size: 9.3pt; background: #f2f3f5;
       padding: 0 2px; border-radius: 2px; overflow-wrap: anywhere; hyphens: none; }
h1, h2, h3 { font-family: Cambria, Georgia, serif; color: #0b1020; text-align: left; hyphens: none;
             break-after: avoid; page-break-after: avoid; }
h1 { font-size: 19pt; margin: 0 0 14pt 0; padding-bottom: 6pt; border-bottom: 1.2pt solid #0b1020;
     break-before: page; page-break-before: always; }
h1 .num { display: block; font-size: 11pt; font-weight: normal; letter-spacing: .08em;
          text-transform: uppercase; color: #445; margin-bottom: 3pt; }
h2 { font-size: 13.5pt; margin: 14pt 0 6pt 0; }
h2 .num { margin-right: 8pt; }
.keep { break-inside: avoid; page-break-inside: avoid; }
ul, ol { margin: 0 0 7pt 0; padding-left: 20pt; }
li { margin-bottom: 3pt; }
figure { margin: 10pt 0 12pt 0; text-align: center; break-inside: avoid; page-break-inside: avoid; }
figure img { max-width: 100%; border: 0.5pt solid #d8dbe2; }
figcaption, .tcap, .lcap { font-size: 9.5pt; line-height: 1.3; text-align: left; color: #222; }
figcaption { margin-top: 5pt; }
.tcap, .lcap { margin: 10pt 0 4pt 0; break-after: avoid; page-break-after: avoid; }
.cap-label { font-weight: bold; }
table.data { border-collapse: collapse; width: 100%; font-size: 9.6pt; line-height: 1.28;
             margin-bottom: 12pt; text-align: left; hyphens: none; }
table.data.small { font-size: 8.7pt; }
table.data th { background: #e9ecf3; font-weight: bold; border-top: 1pt solid #0b1020;
                border-bottom: 0.8pt solid #0b1020; padding: 3pt 5pt; vertical-align: bottom; }
table.data td { border-bottom: 0.4pt solid #c9cdd6; padding: 2.6pt 5pt; vertical-align: top; }
table.data tr { break-inside: avoid; page-break-inside: avoid; }
table.data tr:last-child td { border-bottom: 1pt solid #0b1020; }
table.data code { font-size: 8.4pt; background: none; padding: 0; }
table.phase td, table.phase th { text-align: center; padding: 2pt 2pt; }
.eq { display: flex; align-items: center; margin: 6pt 0 9pt 0; break-inside: avoid; }
.eq .body { flex: 1; text-align: center; font-style: italic; font-size: 11.5pt; }
.eq .no { width: 30pt; text-align: right; }
.listing { font-family: Consolas, "Courier New", monospace; font-size: 8.3pt; line-height: 1.24;
           background: #f6f7f9; border-left: 2pt solid #2f54eb; padding: 4pt 6pt 4pt 0;
           margin: 0 0 12pt 0; text-align: left; hyphens: none; }
.listing .l { display: flex; break-inside: avoid; page-break-inside: avoid; }
.listing .ln { flex: 0 0 30pt; text-align: right; padding-right: 9pt; color: #8a8fa3; }
.listing .tx { flex: 1; white-space: pre-wrap; overflow-wrap: anywhere; }
.listing .cut .tx { color: #8a8fa3; }
pre.cmd { font-family: Consolas, monospace; font-size: 8.8pt; background: #f6f7f9;
          border-left: 2pt solid #8a8fa3; padding: 5pt 8pt; margin: 0 0 9pt 0; white-space: pre-wrap;
          text-align: left; }
/* cover */
.cover { height: 252mm; display: flex; flex-direction: column; align-items: center; text-align: center;
         break-after: page; page-break-after: always; }
.cover .inst { font-size: 13pt; line-height: 1.5; margin-top: 4mm; }
.cover .inst b { font-size: 15pt; }
.cover .rule { width: 60%; border-top: 1.2pt solid #0b1020; margin: 14mm 0 12mm 0; }
.cover .title { font-size: 23pt; font-weight: bold; line-height: 1.25; color: #0b1020; margin: 0 8mm; }
.cover .sub { font-size: 13pt; margin-top: 7mm; font-style: italic; }
.cover .course { font-size: 11.5pt; margin-top: 6mm; }
.cover table { margin-top: 14mm; border-collapse: collapse; font-size: 11.5pt; }
.cover table td { padding: 3pt 10pt; text-align: left; }
.cover table th { padding: 3pt 10pt; text-align: left; border-bottom: 0.8pt solid #0b1020; }
.cover .sup { margin-top: 10mm; font-size: 12pt; line-height: 1.6; }
.cover .date { margin-top: auto; font-size: 12pt; }
/* front matter */
.front h1.fm { break-before: page; }
.front h1.cont { break-before: auto; page-break-before: auto; margin-top: 18pt; }
.lwrap.short, .twrap.short { break-inside: avoid; page-break-inside: avoid; }
h1.app-cont { break-before: auto; page-break-before: auto; margin-top: 22pt; }
.abstract p { text-align: justify; }
.keywords { margin-top: 10pt; font-style: italic; }
.toc { font-size: 10.8pt; }
.toc .e { display: flex; align-items: baseline; margin: 2.2pt 0; break-inside: avoid; }
.toc .e .t { flex: 0 1 auto; padding-right: 4pt; text-align: left; }
.toc .e .d { flex: 1 1 auto; border-bottom: 1pt dotted #9aa0ad; transform: translateY(-3pt); min-width: 10pt; }
.toc .e .p { flex: 0 0 auto; padding-left: 4pt; min-width: 18pt; text-align: right; }
.toc .l1 { font-weight: bold; margin-top: 7pt; }
.toc .l2 { padding-left: 18pt; }
.toc .fe .t { padding-left: 0; }
.refs p { padding-left: 26pt; text-indent: -26pt; text-align: left; font-size: 10.4pt; }
"""


def html_heading(b):
    if b["level"] == 1:
        num = f'<span class="num">Chapter {b["num"]}</span>' if b["num"] else ""
        cls = ' class="app-cont"' if b["id"] in ("app:b", "app:c") else ""
        return f'<h1 id="{b["anchor"]}"{cls}>{num}{to_html(b["text"])}</h1>'
    num = f'<span class="num">{b["num"]}</span>' if b["num"] else ""
    return f'<h2 id="{b["anchor"]}">{num}{to_html(b["text"])}</h2>'


def html_table(d, b):
    cls = "data small" if b["small"] else "data"
    if b["id"] == "tab:phases":
        cls += " phase"
    cols = ""
    if b["widths"]:
        cols = "<colgroup>" + "".join(f'<col style="width:{w * 100:.1f}%">' for w in b["widths"]) + "</colgroup>"
    head = "".join(f"<th>{to_html(d.resolve(h))}</th>" for h in b["header"])
    body = "".join("<tr>" + "".join(f"<td>{to_html(d.resolve(c))}</td>" for c in row) + "</tr>"
                   for row in b["rows"])
    cap = (f'<div class="tcap" id="{b["anchor"]}"><span class="cap-label">Table {b["num"]}.</span> '
           f'{to_html(d.resolve(b["caption"]))}</div>')
    short = " short" if len(b["rows"]) <= 14 else ""
    return f'<div class="twrap{short}">{cap}<table class="{cls}">{cols}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def html_code(d, b):
    cap = (f'<div class="lcap" id="{b["anchor"]}"><span class="cap-label">Listing {b["num"]}.</span> '
           f'{to_html(d.resolve(b["caption"]))} ({to_html(code_range_text(b))})</div>')
    rows = []
    for n, line in b["lines"]:
        cls = "l cut" if n is None else "l"
        rows.append(f'<div class="{cls}"><span class="ln">{"" if n is None else n}</span>'
                    f'<span class="tx">{html.escape(line) or "&#8203;"}</span></div>')
    short = " short" if len(b["lines"]) <= 22 else ""
    return f'<div class="lwrap{short}">' + cap + '<div class="listing">' + "".join(rows) + "</div></div>"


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
    out.append('<section class="front abstract"><h1 class="fm" id="abstract">Abstract</h1>')
    out += [f"<p>{to_html(p)}</p>" for p in C.ABSTRACT]
    out.append(f'<p class="keywords">{to_html(C.KEYWORDS)}</p></section>')

    def pg(anchor):
        return pages.get(anchor, "")

    toc = ['<section class="front toc"><h1 class="fm" id="contents">Table of Contents</h1>']
    toc.append(toc_entry("abstract", "Abstract", pg("abstract"), "l1"))
    for label, anchor in (("List of Figures", "lof"), ("List of Tables", "lot"), ("List of Listings", "lol")):
        toc.append(toc_entry(anchor, label, pg(anchor), "l1"))
    for h in d.headings:
        text = f'{h["num"]}\u2002{plain(h["text"])}' if h["num"] else plain(h["text"])
        toc.append(toc_entry(h["anchor"], html.escape(text), pg(h["anchor"]), f'l{h["level"]}'))
        if h["id"] == "sec:future":
            toc.append(toc_entry("references", "References", pg("references"), "l1"))
    toc.append("</section>")
    out += toc
    for title, anchor, items, word in (("List of Figures", "lof", d.figures, "Figure"),
                                       ("List of Tables", "lot", d.tables, "Table"),
                                       ("List of Listings", "lol", d.listings, "Listing")):
        cls = "fm" if anchor == "lof" else "fm cont"
        out.append(f'<section class="front toc"><h1 class="{cls}" id="{anchor}">{title}</h1>')
        for b in items:
            text = f'{word} {b["num"]}.\u2002{plain(d.resolve(b["caption"]))}'
            if len(text) > 120:
                text = text[:117].rsplit(" ", 1)[0] + " \u2026"
            out.append(toc_entry(b["anchor"], html.escape(text), pg(b["anchor"]), "fe"))
        out.append("</section>")

    refs_done = False
    for b in d.body:
        t = b["t"]
        if t == "h" and b["level"] == 1 and not b["numbered"] and not refs_done:
            out.append('<section class="refs"><h1 id="references">References</h1>')
            out += [f"<p>[{i}]\u2003{to_html(r)}</p>" for i, r in enumerate(d.references(), 1)]
            out.append("</section>")
            refs_done = True
        if t == "h":
            out.append(html_heading(b))
        elif t == "p":
            left = ' style="text-align:left"' if "https://" in b["text"] else ""
            out.append(f"<p{left}>{to_html(d.resolve(b['text']))}</p>")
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
        elif t == "code":
            out.append(html_code(d, b))
        elif t == "pre":
            out.append(f'<pre class="cmd">{html.escape(b["text"])}</pre>')
    out.append("</body></html>")
    return "\n".join(out)


def chrome_pdf(html_path, pdf_path):
    cmd = [str(CHROME), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           "--allow-file-access-from-files", f"--print-to-pdf={pdf_path}", html_path.as_uri()]
    subprocess.run(cmd, check=True, capture_output=True, timeout=180)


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
    # fallback: search the heading text on pages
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
        page.insert_text(((w - tl) / 2, page.rect.height - 30), label, fontname="tiro", fontsize=10,
                         color=(0.2, 0.2, 0.2))
        if i >= 2:
            head = C.META["running"]
            hl = pymupdf.get_text_length(head, fontname="tiit", fontsize=8.5)
            page.insert_text((w - 56.7 - hl, 40), head, fontname="tiit", fontsize=8.5, color=(0.45, 0.45, 0.5))
            page.draw_line((56.7, 45), (w - 56.7, 45), color=(0.75, 0.76, 0.8), width=0.4)
    doc.set_toc([[lvl, title, p] for lvl, title, p in outline if p])
    doc.set_metadata({"title": C.META["title"], "subject": C.META["subtitle"],
                      "author": ", ".join(C.META["students"]), "keywords": "traffic simulation, Dijkstra, WebSocket"})
    doc.save(out_pdf, garbage=3, deflate=True)
    doc.close()
    return n


def build_pdf(d):
    anchors = {"abstract", "lof", "lot", "lol", "references"} | {h["anchor"] for h in d.headings} \
        | {b["anchor"] for b in d.figures + d.tables + d.listings}
    raw = HERE / "_pass.pdf"
    pages = {}
    for attempt in range(3):
        HTML_OUT.write_text(build_html(d, pages), encoding="utf-8")
        chrome_pdf(HTML_OUT, raw)
        new = page_map(raw, anchors)
        missing = anchors - set(new)
        if missing:
            raise RuntimeError(f"no page found for {sorted(missing)[:8]} …")
        if new == pages:
            break
        pages = new
    outline = [[1, "Abstract", pages["abstract"]], [1, "Table of Contents", pages.get("contents", 3)],
               [1, "List of Figures", pages["lof"]], [1, "List of Tables", pages["lot"]],
               [1, "List of Listings", pages["lol"]]]
    for h in d.headings:
        title = f'{h["num"]} {plain(h["text"])}' if h["num"] else plain(h["text"])
        outline.append([h["level"], title, pages[h["anchor"]]])
        if h["id"] == "sec:future":
            outline.append([1, "References", pages["references"]])
    # set_toc needs a valid hierarchy: level 2 entries must follow a level 1
    n = finish_pdf(raw, PDF_OUT, outline)
    raw.unlink()
    return n, pages


# ----- DOCX ---------------------------------------------------------------------------------------

def build_docx(d):
    from docx import Document
    from docx.enum.section import WD_SECTION
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt, RGBColor

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.top_margin = sec.bottom_margin = Mm(22)
    sec.left_margin = sec.right_margin = Mm(20)
    sec.header_distance = sec.footer_distance = Mm(10)
    text_width = Mm(170)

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
    normal = styles["Normal"]
    set_font(normal, "Cambria", 11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    for name, size, before, after in (("Heading 1", 18, 0, 12), ("Heading 2", 13.5, 12, 5), ("Title", 22, 0, 0)):
        st = styles[name]
        set_font(st, "Cambria", size, bold=True, color="0B1020")
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True
    styles["Heading 1"].paragraph_format.page_break_before = True
    cap = styles["Caption"]
    set_font(cap, "Cambria", 9.5, bold=False, color="222222", italic=False)
    cap.paragraph_format.space_after = Pt(8)

    def new_style(name, base="Normal"):
        st = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = styles[base]
        return st

    code = new_style("Code")
    set_font(code, "Consolas", 8.5)
    code.paragraph_format.space_after = Pt(0)
    code.paragraph_format.space_before = Pt(0)
    code.paragraph_format.line_spacing = 1.0
    code.paragraph_format.left_indent = Mm(9)
    code.paragraph_format.first_line_indent = Mm(-9)
    code.paragraph_format.tab_stops.add_tab_stop(Mm(9))
    front = new_style("Front Heading")
    set_font(front, "Cambria", 18, bold=True, color="0B1020")
    front.paragraph_format.page_break_before = True
    front.paragraph_format.space_after = Pt(12)
    front.paragraph_format.keep_with_next = True
    tabletext = new_style("Table Text")
    set_font(tabletext, "Cambria", 9)
    tabletext.paragraph_format.space_after = Pt(0)
    tabletext.paragraph_format.line_spacing = 1.0
    refst = new_style("Reference")
    set_font(refst, "Cambria", 10)
    refst.paragraph_format.left_indent = Mm(9)
    refst.paragraph_format.first_line_indent = Mm(-9)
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
                r.font.size = Pt((size or 11) - 1.5)
            elif size:
                r.font.size = Pt(size)
        return par

    def add_field(par, instr, cached=""):
        r = par.add_run()
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "begin")
        r._element.append(fc)
        r = par.add_run()
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = f" {instr} "
        r._element.append(it)
        r = par.add_run()
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "separate")
        r._element.append(fc)
        par.add_run(cached)
        r = par.add_run()
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "end")
        r._element.append(fc)

    def field_block(instr, entries, style=None):
        """A TOC-like field whose cached result spans several paragraphs."""
        first = doc.add_paragraph(style=style)
        r = first.add_run()
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "begin")
        r._element.append(fc)
        r = first.add_run()
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = f" {instr} "
        r._element.append(it)
        r = first.add_run()
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "separate")
        r._element.append(fc)
        par = first
        for i, (text, indent, bold) in enumerate(entries):
            if i:
                par = doc.add_paragraph(style=style)
            par.paragraph_format.left_indent = Mm(indent)
            par.paragraph_format.space_after = Pt(2)
            run = par.add_run(text)
            run.bold = bold
        r = par.add_run()
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), "end")
        r._element.append(fc)

    def caption(label_word, num, text, seq):
        par = doc.add_paragraph(style="Caption")
        r = par.add_run(f"{label_word} ")
        r.bold = True
        add_field(par, f"SEQ {seq} \\* ARABIC", str(num))
        par.runs[-1].bold = True
        r = par.add_run(". ")
        r.bold = True
        add_runs(par, text, size=9.5)
        return par

    # --- cover
    m = C.META
    for i, (txt, size, bold, space) in enumerate([
            (m["university"], 16, True, 0), (m["college"], 13, False, 0), (m["department"], 13, False, 0),
            (m["stage"], 13, False, 0)]):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(txt)
        r.font.size, r.bold = Pt(size), bold
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(60)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(m["title"])
    r.font.size, r.bold = Pt(22), True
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
        cell = t.rows[0].cells[j]
        cell.text = ""
        cell.paragraphs[0].add_run(h).bold = True
    for i, s in enumerate(m["students"], 1):
        t.rows[i].cells[0].text = s
        t.rows[i].cells[1].text = C.BLANK
    for row in t.rows:
        row.cells[0].width, row.cells[1].width = Mm(75), Mm(40)
    for txt, bold, before in ((("Supervised by"), False, 30), (m["supervisor"], True, 0),
                              (f"Supervisor\u2019s full name: {C.BLANK}", False, 0),
                              (f"Submission date: {C.BLANK}", False, 40)):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run(txt)
        r.bold, r.font.size = bold, Pt(12)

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

    # --- abstract
    doc.add_paragraph("Abstract", style="Front Heading")
    for ptxt in C.ABSTRACT:
        p = add_runs(doc.add_paragraph(), ptxt)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p = add_runs(doc.add_paragraph(), C.KEYWORDS)
    for r in p.runs:
        r.italic = True

    # --- TOC and lists (Word fields; the cached text is the list without page numbers)
    doc.add_paragraph("Table of Contents", style="Front Heading")
    entries = []
    for h in d.headings:
        text = f'{h["num"]}  {plain(h["text"])}' if h["num"] else plain(h["text"])
        entries.append((text, 0 if h["level"] == 1 else 6, h["level"] == 1))
        if h["id"] == "sec:future":
            entries.append(("References", 0, True))
    field_block('TOC \\o "1-2" \\h \\z \\u', entries)
    note = doc.add_paragraph()
    rn = note.add_run("(Page numbers are filled in when Word updates the fields: References \u2192 Update Table, or F9.)")
    rn.italic, rn.font.size = True, Pt(8.5)
    for title, items, word, seq in (("List of Figures", d.figures, "Figure", "Figure"),
                                    ("List of Tables", d.tables, "Table", "Table"),
                                    ("List of Listings", d.listings, "Listing", "Listing")):
        doc.add_paragraph(title, style="Front Heading")
        field_block(f'TOC \\h \\z \\c "{seq}"',
                    [(f'{word} {b["num"]}. {plain(d.resolve(b["caption"]))}', 0, False) for b in items])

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
        if b["id"] == "tab:phases":
            size = 8
        for i, row in enumerate([b["header"]] + b["rows"]):
            cells = t.rows[i].cells
            for j, val in enumerate(row):
                cell = cells[j]
                cell.width = int(text_width * widths[j])
                par = cell.paragraphs[0]
                par.style = "Table Text"
                add_runs(par, d.resolve(val), size=size, base_bold=(i == 0))
                if i == 0:
                    shade(cell._element.get_or_add_tcPr(), "E9ECF3")
        trpr = t.rows[0]._tr.get_or_add_trPr()
        th = OxmlElement("w:tblHeader")
        th.set(qn("w:val"), "true")
        trpr.append(th)
        for row in t.rows:
            cant = OxmlElement("w:cantSplit")
            cant.set(qn("w:val"), "true")
            row._tr.get_or_add_trPr().append(cant)
        doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def add_code(b):
        caption("Listing", b["num"], d.resolve(b["caption"]) + f" ({code_range_text(b)})", "Listing") \
            .paragraph_format.keep_with_next = True
        last = len(b["lines"]) - 1
        for k, (n, line) in enumerate(b["lines"]):
            par = doc.add_paragraph(style="Code")
            shade(par._p.get_or_add_pPr(), "F3F4F7")
            if len(b["lines"]) <= 40 and k < last:
                par.paragraph_format.keep_with_next = True
            rn = par.add_run(("" if n is None else str(n)) + "\t")
            rn.font.color.rgb = RGBColor.from_string("8A8FA3")
            rt = par.add_run(line if line else "")
            if n is None:
                rt.font.color.rgb = RGBColor.from_string("8A8FA3")
        doc.add_paragraph().paragraph_format.space_after = Pt(2)

    refs_done = False
    for b in d.body:
        t = b["t"]
        if t == "h" and b["level"] == 1 and not b["numbered"] and not refs_done:
            doc.add_heading("References", level=1)
            for i, ref in enumerate(d.references(), 1):
                add_runs(doc.add_paragraph(style="Reference"), f"[{i}]\t{ref}", size=10)
            refs_done = True
        if t == "h":
            text = f'{b["num"]}  {plain(b["text"])}' if b["num"] else plain(b["text"])
            if b["level"] == 1 and b["num"]:
                text = f'{b["num"]}  {plain(b["text"])}'
            doc.add_heading(text, level=b["level"])
        elif t == "p":
            p = add_runs(doc.add_paragraph(), d.resolve(b["text"]))
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif t in ("ul", "ol"):
            st = "List Bullet" if t == "ul" else "List Number"
            for item in b["items"]:
                p = add_runs(doc.add_paragraph(style=st), d.resolve(item))
                p.paragraph_format.space_after = Pt(3)
            if t == "ol":
                # restart numbering for each list: give every ordered list its own w:num
                restart_numbering(doc, b, qn, OxmlElement)
        elif t == "eq":
            p = doc.add_paragraph()
            p.paragraph_format.tab_stops.add_tab_stop(Mm(85), WD_TAB_ALIGNMENT.CENTER)
            p.paragraph_format.tab_stops.add_tab_stop(Mm(170), WD_TAB_ALIGNMENT.RIGHT)
            r = p.add_run("\t" + b["text"])
            r.italic = True
            p.add_run(f"\t({b['num']})")
        elif t == "table":
            add_table(b)
        elif t == "fig":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(str(FIGDIR / b["src"]), width=int(text_width * min(b["width"], 1.0)))
            caption("Figure", b["num"], d.resolve(b["caption"]), "Figure")
        elif t == "code":
            add_code(b)
        elif t == "pre":
            for line in b["text"].split("\n"):
                par = doc.add_paragraph(style="Code")
                par.paragraph_format.first_line_indent = Mm(0)
                par.paragraph_format.left_indent = Mm(3)
                shade(par._p.get_or_add_pPr(), "F3F4F7")
                par.add_run(line)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)

    # ask Word to refresh the TOC/lists and page fields when the file is opened
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    doc.settings.element.append(upd)
    cp = doc.core_properties
    cp.title, cp.subject = m["title"], m["subtitle"]
    cp.author = ", ".join(m["students"])
    doc.save(DOCX_OUT)


_num_counter = [0]


def restart_numbering(doc, block, qn, OxmlElement):
    """Make the last len(items) 'List Number' paragraphs start again at 1."""
    numbering = doc.part.numbering_part.numbering_definitions._numbering
    style = doc.styles["List Number"]
    num_pr = style.element.pPr.find(qn("w:numPr"))
    abstract_id = None
    if num_pr is not None:
        num_id = num_pr.find(qn("w:numId")).get(qn("w:val"))
        for num in numbering.findall(qn("w:num")):
            if num.get(qn("w:numId")) == num_id:
                abstract_id = num.find(qn("w:abstractNumId")).get(qn("w:val"))
    if abstract_id is None:
        return
    new_id = str(1000 + _num_counter[0])
    _num_counter[0] += 1
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), new_id)
    an = OxmlElement("w:abstractNumId")
    an.set(qn("w:val"), abstract_id)
    num.append(an)
    ov = OxmlElement("w:lvlOverride")
    ov.set(qn("w:ilvl"), "0")
    so = OxmlElement("w:startOverride")
    so.set(qn("w:val"), "1")
    ov.append(so)
    num.append(ov)
    numbering.append(num)
    pars = doc.paragraphs[-len(block["items"]):]
    for par in pars:
        ppr = par._p.get_or_add_pPr()
        npr = OxmlElement("w:numPr")
        il = OxmlElement("w:ilvl")
        il.set(qn("w:val"), "0")
        ni = OxmlElement("w:numId")
        ni.set(qn("w:val"), new_id)
        npr.append(il)
        npr.append(ni)
        ppr.append(npr)


# ----- main ---------------------------------------------------------------------------------------

def main():
    prepare_figures()
    d = Doc()
    n_pages, pages = build_pdf(d)
    build_docx(d)
    words = len(" ".join(C.ABSTRACT).split())
    print(f"PDF: {PDF_OUT.name}, {n_pages} pages, {PDF_OUT.stat().st_size / 1024:.0f} KB")
    print(f"DOCX: {DOCX_OUT.name}, {DOCX_OUT.stat().st_size / 1024:.0f} KB")
    print(f"figures {len(d.figures)}, tables {len(d.tables)}, listings {len(d.listings)}, "
          f"references {len(d.cites)}, abstract {words} words")
    for h in d.headings:
        if h["level"] == 1:
            print(f"  p.{pages[h['anchor']]:>3}  {h['num']} {plain(h['text'])}")


if __name__ == "__main__":
    main()
