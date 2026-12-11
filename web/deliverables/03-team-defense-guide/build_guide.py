# -*- coding: utf-8 -*-
"""Build the TrafficSim team defence guide (HTML -> PDF with headless Chrome, and DOCX).

    python build_guide.py                 # run the engine examples + tests, build everything
    python build_guide.py --skip-tests    # do not re-run the test suites (faster)

Inputs : guide_content.py (the single content source), the repository files it quotes.
Outputs: guide.html, TrafficSim-Team-Defense-Guide.pdf, TrafficSim-Team-Defense-Guide.docx,
         verified-outputs.txt (the real engine/test outputs that were embedded).

Every code excerpt is read from the repository at build time and the first line is checked
against an expected fragment, so the quoted line numbers are always the real ones.
"""

from __future__ import annotations

import argparse
import html
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                      # .../traffic
ENGINE = ROOT / "TrafficSim"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")
OUT_HTML = HERE / "guide.html"
OUT_PDF = HERE / "TrafficSim-Team-Defense-Guide.pdf"
OUT_DOCX = HERE / "TrafficSim-Team-Defense-Guide.docx"
OUT_LOG = HERE / "verified-outputs.txt"

sys.path.insert(0, str(HERE))
import guide_content as G  # noqa: E402

# ------------------------------------------------------------------------------------------------
# 1. Run the real engine for the worked examples
# ------------------------------------------------------------------------------------------------

TICK_SCRIPT = '''\
import sys; sys.path.insert(0, ".")
from city import City
from side import Side
c = City(3, 1)
for name, pr in (("Car1", False), ("Car2", False), ("Amb", True)):
    c.add_vehicle(name, (0, 0), (2, 0), pr)
w = c.get_crossroad((0, 0)).light(Side.WEST)
print("minute 0: W-light(0,0)", w.state.value, w.minutes_in_state,
      "queue", [v.name for v in w.queue])
for m in range(1, 9):
    ev = c.tick()
    x0, x1 = c.get_crossroad((0, 0)), c.get_crossroad((1, 0))
    ns, ew = x0.light(Side.NORTH), x0.light(Side.WEST)
    print(f"minute {c.minute}: N/S {ns.state.value} {ns.minutes_in_state}/{ns.durations[ns.state]}"
          f" | E/W {ew.state.value} {ew.minutes_in_state}/{ew.durations[ew.state]}"
          f" | W(0,0) {[v.name for v in x0.light(Side.WEST).queue]}"
          f" W(1,0) {[v.name for v in x1.light(Side.WEST).queue]}")
    for e in ev:
        print("    event:", e)
    for v in c.vehicles.values():
        print(f"    {v.name:5} {v.status} | total {v.travel_time}"
              f" drive {v.driving_time} wait {v.waiting_time}")
'''

DIJ_SCRIPT = '''\
import sys, heapq as real; sys.path.insert(0, ".")
import shortest_path as sp
from city import City
c = City(3, 2)
c.set_street((0, 0), (1, 0), 4)
trace = []
class Recorder:
    @staticmethod
    def heappush(h, item): trace.append("push " + str(item)); real.heappush(h, item)
    @staticmethod
    def heappop(h):
        item = real.heappop(h); trace.append("pop  " + str(item)); return item
sp.heapq = Recorder
path, minutes = sp.find_shortest_path(c, (0, 0), (2, 0))
sp.heapq = real
print("\\n".join(trace))
print("path:", path, "minutes:", minutes)
'''

DIJ_BLOCKED_SCRIPT = '''\
import sys; sys.path.insert(0, ".")
from city import City
from shortest_path import find_shortest_path
c = City(3, 2)
c.set_street((0, 0), (1, 0), 4)
c.set_roadworks((0, 0), (1, 0), True)
c.set_roadworks((0, 0), (0, 1), True)
print(find_shortest_path(c, (0, 0), (2, 0)))
'''


def run(cmd, cwd, stdin=None, timeout=300):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    proc = subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True,
                          encoding="utf-8", env=env, timeout=timeout)
    return (proc.stdout + proc.stderr).rstrip()


def engine_outputs(skip_tests: bool) -> dict[str, str]:
    py = [sys.executable, "-B"]
    out = {
        "@@TICK_SCRIPT@@": "python - <<'EOF'\n" + TICK_SCRIPT.rstrip() + "\nEOF",
        "@@TICK_OUTPUT@@": run(py + ["-"], ENGINE, TICK_SCRIPT),
        "@@DIJ_TRACE@@": run(py + ["-"], ENGINE, DIJ_SCRIPT),
        "@@DIJ_BLOCKED@@": run(py + ["-"], ENGINE, DIJ_BLOCKED_SCRIPT),
        "@@DIJ_CONSOLE@@": run(py + ["main.py", "3", "2", "--lang", "en", "--commands", "--plain-arabic"],
                               ENGINE, "set-street 0 0 1 0 4\npath 0 0 2 0\nexit\n"),
    }
    if skip_tests:
        out["@@TEST_OUTPUT@@"] = "(tests not re-run in this build: use the commands above)"
    else:
        unit = run(py + ["-m", "unittest", "discover", "-s", "tests"], ENGINE)
        back = run(py + ["-m", "pytest", "-q", "-p", "no:cacheprovider"], ROOT / "web" / "backend", timeout=600)
        unit_tail = "\n".join(unit.splitlines()[-3:])
        back_tail = back.splitlines()[-1] if back else ""
        out["@@TEST_OUTPUT@@"] = ("TrafficSim> python -m unittest discover -s tests\n" + unit_tail +
                                  "\n\nweb\\backend> python -m pytest -q\n" + back_tail)
    # sanity checks: the guide's explanations depend on these facts
    t = out["@@TICK_OUTPUT@@"]
    assert "queue ['Amb', 'Car1', 'Car2']" in t, t
    assert "Amb (priority) passed the red light at (0,0) West light" in t, t
    assert "minute 5: N/S Red 1/5 | E/W Green 1/3" in t, t
    assert "Car1 arrived at (2,0) after 7 min" in t, t
    d = out["@@DIJ_TRACE@@"]
    assert "pop  (4, (1, 0))" in d and "path: [(0, 0), (0, 1), (1, 1), (1, 0), (2, 0)] minutes: 4" in d, d
    assert out["@@DIJ_BLOCKED@@"] == "([], None)", out["@@DIJ_BLOCKED@@"]
    assert "(0,0) -> (0,1) -> (1,1) -> (1,0) -> (2,0)" in out["@@DIJ_CONSOLE@@"]
    if not skip_tests:
        assert "Ran 59 tests" in out["@@TEST_OUTPUT@@"] and "OK" in out["@@TEST_OUTPUT@@"], out["@@TEST_OUTPUT@@"]
        assert "48 passed" in out["@@TEST_OUTPUT@@"], out["@@TEST_OUTPUT@@"]
    return out


# ------------------------------------------------------------------------------------------------
# 2. Resolve the content (excerpts + outputs)
# ------------------------------------------------------------------------------------------------

def read_excerpt(rel: str, a: int, b: int, must: str):
    path = ROOT / rel
    lines = path.read_text(encoding="utf-8").splitlines()
    if b > len(lines):
        raise SystemExit(f"{rel}: only {len(lines)} lines, asked for {a}-{b}")
    if must not in lines[a - 1]:
        raise SystemExit(f"{rel}:{a} does not contain {must!r}: {lines[a - 1]!r}")
    return [(n, lines[n - 1]) for n in range(a, b + 1)]


def resolve(outputs):
    blocks = []
    for blk in G.B:
        if blk[0] == "code":
            _, rel, a, b, must = blk
            blocks.append(("code", rel, a, b, read_excerpt(rel, a, b, must)))
        elif blk[0] == "pre":
            text = blk[1]
            for key, value in outputs.items():
                text = text.replace(key, value)
            assert "@@" not in text, text[:80]
            blocks.append(("pre", text, blk[2]))
        elif blk[0] == "img":
            if not (ROOT / blk[1]).exists():
                raise SystemExit(f"missing image {blk[1]}")
            blocks.append(blk)
        else:
            blocks.append(blk)
    return blocks


# ------------------------------------------------------------------------------------------------
# 3. HTML
# ------------------------------------------------------------------------------------------------

INLINE = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*)")


def inline_html(text: str) -> str:
    parts = []
    for tok in INLINE.split(text):
        if not tok:
            continue
        if tok.startswith("`") and tok.endswith("`") and len(tok) > 1:
            parts.append(f'<code dir="ltr">{html.escape(tok[1:-1])}</code>')
        elif tok.startswith("**") and tok.endswith("**"):
            parts.append(f"<strong>{inline_html(tok[2:-2])}</strong>")
        else:
            parts.append(html.escape(tok))
    return "".join(parts)


CSS = r"""
@page { size: A4; margin: 15mm 14mm 17mm 14mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: "Segoe UI", Tahoma, Arial, sans-serif; font-size: 10.4pt; line-height: 1.62;
       color: #14181f; margin: 0; }
p { margin: 0 0 7pt; }
code { font-family: Consolas, "Courier New", monospace; font-size: 0.88em; background: #eef1f6;
       border-radius: 3px; padding: 0 3px; unicode-bidi: isolate; direction: ltr; }
h1 { break-before: page; font-size: 19pt; color: #0b3d91; margin: 0 0 4pt; line-height: 1.3;
     border-bottom: 3px solid #0b3d91; padding-bottom: 5pt; }
h1 .en, h2 .en { display: block; direction: ltr; text-align: left; font-size: 0.62em; color: #5a6476;
     font-weight: 600; margin-top: 2pt; }
h2 { font-size: 13.5pt; color: #0b3d91; margin: 14pt 0 6pt; break-after: avoid; }
h3 { font-size: 11.5pt; color: #1d2633; margin: 14pt 0 5pt; padding: 4pt 8pt; background: #eef3fb;
     border-right: 4px solid #2f6fdb; break-after: avoid; }
ul, ol { margin: 0 0 8pt; padding-right: 20pt; padding-left: 0; }
li { margin-bottom: 2.5pt; }
.en-block { direction: ltr; text-align: left; font-size: 9.6pt; color: #33415a; }
.en-block ul { padding-left: 18pt; padding-right: 0; }
figure { margin: 8pt 0 10pt; }
figure.code, figure.pre { direction: ltr; text-align: left; break-inside: avoid; border: 1px solid #cfd6e2;
     border-radius: 5px; overflow: hidden; background: #f7f8fb; }
figure.code.long, figure.pre.long { break-inside: auto; }
figure.code figcaption, figure.pre figcaption { font-family: "Segoe UI", Tahoma, Arial, sans-serif; font-size: 8.3pt;
     background: #e3e8f1; color: #26344d; padding: 3pt 7pt; font-weight: 600; }
table.src { border-collapse: collapse; width: 100%; table-layout: fixed; }
table.src td { font-family: Consolas, "Courier New", monospace; font-size: 7.9pt; line-height: 1.38;
     vertical-align: top; padding: 0 6pt; }
table.src td.ln { width: 30pt; text-align: right; color: #8792a6; background: #eceff5; user-select: none;
     border-right: 1px solid #d6dce7; }
table.src td.tx { white-space: pre-wrap; word-break: break-all; overflow-wrap: anywhere; }
pre.out { margin: 0; padding: 5pt 8pt; font-family: Consolas, "Courier New", monospace; font-size: 7.9pt;
     line-height: 1.38; white-space: pre-wrap; word-break: break-all; overflow-wrap: anywhere; }
figure.img { text-align: center; break-inside: avoid; }
figure.img img { max-width: 100%; border: 1px solid #e1e5ec; border-radius: 4px; }
figure.img figcaption { font-size: 8.6pt; color: #4a5568; margin-top: 3pt; }
figure.img figcaption .en { direction: ltr; display: block; }
table.grid { width: 100%; border-collapse: collapse; margin: 4pt 0 10pt; font-size: 9pt; break-inside: auto; }
table.grid th { background: #0b3d91; color: #fff; font-weight: 600; padding: 4pt 5pt; border: 1px solid #0b3d91; }
table.grid td { border: 1px solid #cdd5e1; padding: 3.5pt 5pt; vertical-align: top; }
table.grid tr:nth-child(even) td { background: #f5f7fb; }
table.grid tr { break-inside: avoid; }
.box { border-radius: 6px; padding: 7pt 10pt; margin: 8pt 0 10pt; break-inside: avoid; }
.tip { background: #eaf6ee; border-right: 4px solid #1f9d55; }
.warn { background: #fdf1e7; border-right: 4px solid #dd6b20; }
.say { background: #f1f0fb; border-right: 4px solid #6b46c1; }
.say .label, .qa .label { font-size: 8pt; font-weight: 700; color: #6b46c1; letter-spacing: .3px; }
.say .en-block { border-top: 1px dashed #b9b2e3; margin-top: 6pt; padding-top: 5pt; }
.ask { background: #eef4ff; border-right: 4px solid #2f6fdb; }
.mistakes { background: #fff3f3; border-right: 4px solid #c53030; }
.ask .label { color: #2f6fdb; } .mistakes .label { color: #c53030; }
.ask ul, .mistakes ul { margin: 2pt 0 0; }
.qa { border: 1px solid #d9dfeb; border-radius: 6px; padding: 6pt 10pt 6pt; margin: 0 0 7pt; break-inside: avoid; }
.qa .q { font-weight: 700; color: #0b3d91; margin-bottom: 2pt; }
.qa .num { display: inline-block; min-width: 26pt; background: #0b3d91; color: #fff; border-radius: 10px;
     text-align: center; font-size: 8.4pt; padding: 0 5pt; margin-left: 5pt; }
.qa .a { margin-bottom: 4pt; }
.qa .en-block { border-top: 1px dashed #cfd6e2; padding-top: 3pt; }
.qa .en-block b { color: #0b3d91; }
/* cover */
.cover { height: 262mm; display: flex; flex-direction: column; justify-content: space-between; text-align: center; }
.cover .top { margin-top: 6mm; color: #33415a; font-size: 11pt; }
.cover .top .en { direction: ltr; font-size: 9.6pt; color: #5a6476; }
.cover h0 { display: block; font-size: 27pt; color: #0b3d91; font-weight: 800; line-height: 1.25; margin: 0; }
.cover .sub { font-size: 15pt; color: #26344d; direction: ltr; font-weight: 600; margin-top: 4pt; }
.cover .proj { margin-top: 10pt; font-size: 12pt; }
.cover .proj .en { direction: ltr; color: #5a6476; font-size: 10pt; }
.cover table { margin: 0 auto; border-collapse: collapse; font-size: 10.5pt; min-width: 120mm; }
.cover td { padding: 3pt 10pt; border-bottom: 1px solid #e1e5ec; }
.cover td.en { direction: ltr; text-align: left; color: #33415a; }
.cover .blank td.v { color: #8792a6; letter-spacing: 1px; }
.cover .note { font-size: 9pt; color: #8a5a00; background: #fff7e6; border-radius: 6px; padding: 5pt; }
.keep { break-inside: avoid; }
.toc { columns: 1; }
.toc { list-style: none; padding: 0; } .toc li { margin-bottom: 6pt; font-size: 11pt; border-bottom: 1px dotted #cdd5e1; padding-bottom: 3pt; }
.toc .en { display: block; text-align: left; color: #5a6476; font-size: 8.8pt; }
"""


def h_ar_en(ar, en):
    return f'{inline_html(ar)}<span class="en">{inline_html(en)}</span>'


def render_html(blocks) -> str:
    out = []
    w = out.append
    w('<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">')
    w(f"<title>{html.escape(G.TITLE_EN)}</title><style>{CSS}</style></head><body>")
    c = G.COVER
    # cover
    w('<section class="cover">')
    w(f'<div class="top">{html.escape(c["uni_ar"])}<br>{html.escape(c["dept_ar"])}'
      f'<div class="en">{html.escape(c["uni_en"])}<br>{html.escape(c["dept_en"])}</div></div>')
    w(f'<div><h0>{html.escape(G.TITLE_AR)}</h0><div class="sub">{html.escape(G.TITLE_EN)}</div>'
      f'<div class="proj">{html.escape(c["project_ar"])}<div class="en">{html.escape(c["project_en"])}</div></div></div>')
    w("<div><table>")
    w('<tr><td colspan="2" style="font-weight:700;color:#0b3d91">الطلاب / Students</td></tr>')
    for ar, en in c["students"]:
        w(f'<tr><td>{html.escape(ar)}</td><td class="en">{html.escape(en)}</td></tr>')
    ar, en = c["supervisor"]
    w(f'<tr><td><b>المشرف:</b> {html.escape(ar)}</td><td class="en"><b>Supervisor:</b> {html.escape(en)}</td></tr>')
    for ar, en in c["blanks"]:
        w(f'<tr class="blank"><td>{html.escape(ar)} / <span dir="ltr">{html.escape(en)}</span></td>'
          f'<td class="v">.........................................</td></tr>')
    w("</table></div>")
    w(f'<div class="note">{html.escape(c["note_ar"])} — <span dir="ltr">{html.escape(c["note_en"])}</span></div>')
    w("</section>")
    # table of contents
    w('<h1 style="break-before:page">المحتويات<span class="en">Contents</span></h1><ul class="toc">')
    for blk in blocks:
        if blk[0] == "h1":
            w(f'<li>{inline_html(blk[1])}<br><span class="en" dir="ltr">{inline_html(blk[2])}</span></li>')
    w("</ul>")
    w('<div class="box tip">الإجابات المرقّمة في الفصل ١٠ مكتوبة بالعربي أولًا، وتحتها نسخة إنكليزية قصيرة (EN). '
      'مقاطع الكود دائمًا من اليسار لليمين مع أرقام الأسطر الحقيقية.</div>')

    qn = 0
    held = None  # an h2/h3 waiting to be kept together with the block after it
    for blk in blocks:
        kind = blk[0]
        if held is not None and kind not in ("h1", "h2", "h3"):
            long_block = (kind == "code" and len(blk[4]) > 30) or (kind == "pre" and blk[1].count("\n") > 30)
            if not long_block:
                w('<div class="keep">' + held)
                held = "</div>"
            else:
                w(held)
                held = None
        elif held is not None:
            w(held)
            held = None
        if kind == "h1":
            w(f"<h1>{h_ar_en(blk[1], blk[2])}</h1>")
        elif kind == "h2":
            held = f"<h2>{h_ar_en(blk[1], blk[2])}</h2>"
            continue
        elif kind == "h3":
            held = f"<h3>{inline_html(blk[1])}</h3>"
            continue
        elif kind == "p":
            w(f"<p>{inline_html(blk[1])}</p>")
        elif kind == "en":
            w(f'<p class="en-block" dir="ltr">{inline_html(blk[1])}</p>')
        elif kind in ("ul", "ol"):
            items = "".join(f"<li>{inline_html(i)}</li>" for i in blk[1])
            w(f"<{kind}>{items}</{kind}>")
        elif kind == "ul_en":
            items = "".join(f"<li>{inline_html(i)}</li>" for i in blk[1])
            w(f'<div class="en-block" dir="ltr"><ul>{items}</ul></div>')
        elif kind in ("ask", "mistakes"):
            label = "ماذا قد يسأل الممتحن؟ — What the examiner may ask" if kind == "ask" else "أخطاء شائعة — Common mistakes"
            items = "".join(f"<li>{inline_html(i)}</li>" for i in blk[1])
            w(f'<div class="box {kind}"><div class="label">{label}</div><ul>{items}</ul></div>')
        elif kind == "code":
            _, rel, a, b, lines = blk
            cls = "code long" if len(lines) > 34 else "code"
            rows = "".join(f'<tr><td class="ln">{n}</td><td class="tx">{html.escape(t) or "&#8203;"}</td></tr>'
                           for n, t in lines)
            w(f'<figure class="{cls}" dir="ltr"><figcaption>{html.escape(rel)} — lines {a}–{b} (verbatim)</figcaption>'
              f'<table class="src">{rows}</table></figure>')
        elif kind == "pre":
            cls = "pre long" if blk[1].count("\n") > 34 else "pre"
            w(f'<figure class="{cls}" dir="ltr"><figcaption>{html.escape(blk[2])}</figcaption>'
              f'<pre class="out">{html.escape(blk[1])}</pre></figure>')
        elif kind == "img":
            _, rel, cap_ar, cap_en, width = blk
            src = os.path.relpath(ROOT / rel, HERE).replace("\\", "/")
            w(f'<figure class="img"><img src="{html.escape(src)}" style="width:{width}cm">'
              f'<figcaption>{html.escape(cap_ar)}<span class="en">{html.escape(cap_en)}</span></figcaption></figure>')
        elif kind == "table":
            _, headers, rows, direction = blk
            d = "rtl" if direction == "rtl" else "ltr"
            head = "".join(f"<th>{inline_html(h)}</th>" for h in headers)
            body = "".join("<tr>" + "".join(f"<td>{inline_html(str(cell))}</td>" for cell in row) + "</tr>" for row in rows)
            w(f'<table class="grid" dir="{d}"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>')
        elif kind in ("tip", "warn"):
            w(f'<div class="box {kind}">{inline_html(blk[1])}</div>')
        elif kind == "say":
            w(f'<div class="box say"><div class="label">قُل هذا — Say this</div><p>{inline_html(blk[1])}</p>'
              f'<div class="en-block" dir="ltr">{inline_html(blk[2])}</div></div>')
        elif kind == "qa":
            qn += 1
            _, q_ar, a_ar, q_en, a_en = blk
            w(f'<div class="qa"><div class="q"><span class="num">س{qn}</span>{inline_html(q_ar)}</div>'
              f'<div class="a">{inline_html(a_ar)}</div>'
              f'<div class="en-block" dir="ltr"><b>Q{qn}.</b> {inline_html(q_en)}<br><b>A:</b> {inline_html(a_en)}</div></div>')
        elif kind == "pagebreak":
            w('<div style="break-after:page"></div>')
        else:
            raise SystemExit(f"unknown block {kind}")
        if held == "</div>":
            w(held)
            held = None
    if held:
        w(held)
    w("</body></html>")
    return "\n".join(out)


def print_pdf():
    if OUT_PDF.exists():
        OUT_PDF.unlink()
    cmd = [str(CHROME), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           "--generate-pdf-document-outline", "--run-all-compositor-stages-before-draw",
           f"--print-to-pdf={OUT_PDF}", OUT_HTML.as_uri()]
    subprocess.run(cmd, check=True, timeout=180, capture_output=True)
    if not OUT_PDF.exists():
        raise SystemExit("Chrome did not produce the PDF")
    # page numbers (the cover has none)
    import pymupdf
    doc = pymupdf.open(OUT_PDF)
    total = doc.page_count
    for i, page in enumerate(doc):
        if i == 0:
            continue
        label = f"{i + 1} / {total}"
        rect = page.rect
        width = pymupdf.get_text_length(label, fontname="helv", fontsize=8.5)
        page.insert_text(((rect.width - width) / 2, rect.height - 22), label, fontname="helv",
                         fontsize=8.5, color=(0.45, 0.5, 0.58))
        page.insert_text((40, rect.height - 22), "TrafficSim — Team Defence Guide", fontname="helv",
                         fontsize=7.5, color=(0.6, 0.64, 0.7))
    tmp = OUT_PDF.with_suffix(".tmp.pdf")
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    os.replace(tmp, OUT_PDF)


# ------------------------------------------------------------------------------------------------
# 4. DOCX
# ------------------------------------------------------------------------------------------------

def build_docx(blocks):
    from docx import Document
    from docx.enum.section import WD_ORIENT  # noqa: F401
    from docx.enum.style import WD_STYLE_TYPE
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    BLUE = RGBColor(0x0B, 0x3D, 0x91)
    GREY = RGBColor(0x4A, 0x55, 0x68)
    ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
    LATIN_RUN = re.compile(r"([A-Za-z][A-Za-z0-9_.+#/\-]*(?:[ ,:]+[A-Za-z0-9][A-Za-z0-9_.+#/\-]*)*)")

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(1.8)
    sec.top_margin, sec.bottom_margin = Cm(1.6), Cm(1.7)

    def set_fonts(style_or_run_element_font, name, size=None):
        pass

    def rfonts(rpr, name):
        f = rpr.find(qn("w:rFonts"))
        if f is None:
            f = OxmlElement("w:rFonts")
            rpr.insert(0, f)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            f.set(qn(attr), name)

    def cs_size(rpr, pt, bold=False):
        """Arabic text uses the complex-script size/bold (w:szCs, w:bCs): keep them equal."""
        for tag in ("w:szCs",) + (("w:bCs",) if bold else ()):
            old = rpr.find(qn(tag))
            if old is not None:
                rpr.remove(old)
        el = OxmlElement("w:szCs"); el.set(qn("w:val"), str(int(round(pt * 2)))); rpr.append(el)
        if bold:
            rpr.append(OxmlElement("w:bCs"))

    def set_size(run, pt):
        run.font.size = Pt(pt)
        cs_size(run._r.get_or_add_rPr(), pt)

    normal = doc.styles["Normal"]
    normal.font.name = "Segoe UI"
    normal.font.size = Pt(10)
    rfonts(normal.element.get_or_add_rPr(), "Segoe UI")
    cs_size(normal.element.get_or_add_rPr(), 10)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.15

    for level, size in ((1, 17), (2, 13), (3, 11.5)):
        st = doc.styles[f"Heading {level}"]
        st.font.name = "Segoe UI"
        st.font.size = Pt(size)
        st.font.color.rgb = BLUE if level < 3 else RGBColor(0x1D, 0x26, 0x33)
        st.font.bold = True
        rfonts(st.element.get_or_add_rPr(), "Segoe UI")
        cs_size(st.element.get_or_add_rPr(), size, bold=True)
        st.paragraph_format.space_before = Pt(12 if level > 1 else 0)
        st.paragraph_format.space_after = Pt(6)

    def new_style(name, base="Normal", size=None, bold=False, color=None, font=None):
        st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = doc.styles[base]
        if size:
            st.font.size = Pt(size)
            cs_size(st.element.get_or_add_rPr(), size, bold)
        st.font.bold = bold
        if color:
            st.font.color.rgb = color
        if font:
            st.font.name = font
            rfonts(st.element.get_or_add_rPr(), font)
        return st

    st_code = new_style("Code Line", size=7.5, font="Consolas")
    st_code.paragraph_format.space_after = Pt(0)
    st_code.paragraph_format.line_spacing = 1.0
    new_style("Code Caption", size=8, bold=True, color=RGBColor(0x26, 0x34, 0x4D))
    new_style("QA Question", size=10.5, bold=True, color=BLUE)
    new_style("English", size=9.5, color=RGBColor(0x33, 0x41, 0x5A))
    new_style("Caption Text", size=8.5, color=GREY)
    st_sub = new_style("Heading English", size=10.5, bold=True, color=RGBColor(0x5A, 0x64, 0x76))
    st_sub.paragraph_format.space_after = Pt(8)

    def bidi(p, on=True):
        ppr = p._p.get_or_add_pPr()
        el = ppr.find(qn("w:bidi"))
        if on and el is None:
            el = OxmlElement("w:bidi")
            ppr.insert(0, el)
        if on:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT

    def run_rtl(run, bold=False):
        rpr = run._r.get_or_add_rPr()
        rtl = OxmlElement("w:rtl")
        rpr.append(rtl)
        if bold:
            bcs = OxmlElement("w:bCs")
            rpr.append(bcs)

    def add_text(p, text, rtl_para, bold=False, size=None, color=None):
        """Plain text: in RTL paragraphs split Arabic (rtl runs) from Latin words (ltr runs)."""
        pieces = LATIN_RUN.split(text) if rtl_para else [text]
        for piece in pieces:
            if not piece:
                continue
            r = p.add_run(piece)
            r.bold = bold or None
            if size:
                set_size(r, size)
            if color:
                r.font.color.rgb = color
            latin = bool(LATIN_RUN.fullmatch(piece))
            if rtl_para and not latin:
                run_rtl(r, bold)

    def add_rich(p, text, rtl_para, size=None, color=None, bold=False):
        for tok in INLINE.split(text):
            if not tok:
                continue
            if tok.startswith("`") and tok.endswith("`") and len(tok) > 1:
                code_text = tok[1:-1]
                if rtl_para:  # do not let Word wrap a short code span in the middle
                    code_text = code_text.replace(" ", "\u00a0")
                r = p.add_run(code_text)
                r.font.name = "Consolas"
                rfonts(r._r.get_or_add_rPr(), "Consolas")
                set_size(r, (size or 10) - 1)
                r.font.color.rgb = RGBColor(0x8B, 0x1E, 0x3F)
                r.bold = bold or None
            elif tok.startswith("**") and tok.endswith("**"):
                add_rich(p, tok[2:-2], rtl_para, size, color, bold=True)
            else:
                add_text(p, tok, rtl_para, bold, size, color)

    def para(text, rtl=True, style=None, size=None, color=None, bold=False):
        p = doc.add_paragraph(style=style)
        bidi(p, rtl)
        add_rich(p, text, rtl, size, color, bold)
        return p

    def shade(cell, fill):
        tcpr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill)
        tcpr.append(shd)

    def table_bidi(table):
        tblpr = table._tbl.tblPr
        el = OxmlElement("w:bidiVisual")
        tblpr.append(el)

    def box(fill, rtl=True):
        t = doc.add_table(rows=1, cols=1)
        t.style = doc.styles["Table Grid"]
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = t.rows[0].cells[0]
        shade(cell, fill)
        if rtl:
            table_bidi(t)
        return t, cell

    def cell_para(cell, text, rtl=True, first=False, **kw):
        p = cell.paragraphs[0] if first else cell.add_paragraph()
        bidi(p, rtl)
        add_rich(p, text, rtl, **kw)
        return p

    def heading(text, level, page_break=False, en=None):
        p = doc.add_heading(level=level)
        bidi(p, True)
        add_rich(p, text, True)
        if page_break:
            p.paragraph_format.page_break_before = True
        if en:
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_after = Pt(1)
            sub = doc.add_paragraph(style="Heading English")
            bidi(sub, False)
            add_rich(sub, en, False)
            sub.paragraph_format.keep_with_next = True
        return p

    # footer page numbers
    def field(run, instr):
        b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
        i = OxmlElement("w:instrText"); i.set(qn("xml:space"), "preserve"); i.text = instr
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
        run._r.append(b); run._r.append(i); run._r.append(e)

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("TrafficSim — Team Defence Guide   ·   ")
    set_size(r, 8); r.font.color.rgb = GREY
    r = fp.add_run(); set_size(r, 8); field(r, "PAGE")
    r = fp.add_run(" / "); set_size(r, 8)
    r = fp.add_run(); set_size(r, 8); field(r, "NUMPAGES")

    # ---- cover
    c = G.COVER
    for txt, size, color in ((c["uni_ar"], 12, GREY), (c["dept_ar"], 10.5, GREY)):
        p = para(txt, True, size=size, color=color); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for txt in (c["uni_en"], c["dept_en"]):
        p = para(txt, False, size=9.5, color=GREY); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for _ in range(4):
        doc.add_paragraph()
    p = para(G.TITLE_AR, True, size=24, color=BLUE, bold=True); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = para(G.TITLE_EN, False, size=15, color=RGBColor(0x26, 0x34, 0x4D), bold=True); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = para(c["project_ar"], True, size=12); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = para(c["project_en"], False, size=10, color=GREY); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for _ in range(3):
        doc.add_paragraph()
    t = doc.add_table(rows=0, cols=2)
    t.style = doc.styles["Table Grid"]
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    table_bidi(t)
    rows = [(f"{ar}", en) for ar, en in c["students"]]
    rows.append((f"المشرف: {c['supervisor'][0]}", f"Supervisor: {c['supervisor'][1]}"))
    for ar, en in c["blanks"]:
        rows.append((f"{ar}: ....................", f"{en}: ...................."))
    for ar, en in rows:
        cells = t.add_row().cells
        cell_para(cells[0], ar, True, first=True)
        cell_para(cells[1], en, False, first=True)
    doc.add_paragraph()
    p = para(c["note_ar"], True, size=9, color=RGBColor(0x8A, 0x5A, 0x00))
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = para(c["note_en"], False, size=9, color=RGBColor(0x8A, 0x5A, 0x00))
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # ---- contents
    heading("المحتويات", 1, page_break=True, en="Contents")
    for blk in blocks:
        if blk[0] == "h1":
            para(blk[1], True, size=11)
            p = para(blk[2], False, size=9, color=GREY)
            p.paragraph_format.space_after = Pt(6)

    qn_count = 0
    for blk in blocks:
        kind = blk[0]
        if kind == "h1":
            heading(blk[1], 1, page_break=True, en=blk[2])
        elif kind == "h2":
            heading(blk[1], 2, en=blk[2])
        elif kind == "h3":
            heading(blk[1], 3)
        elif kind == "p":
            para(blk[1], True)
        elif kind == "en":
            para(blk[1], False, style="English")
        elif kind in ("ul", "ol"):
            for i, item in enumerate(blk[1], 1):
                prefix = "• " if kind == "ul" else f"{i}. "
                p = para(prefix + item, True)
                p.paragraph_format.right_indent = Cm(0.5)
                p.paragraph_format.space_after = Pt(2)
        elif kind == "ul_en":
            for item in blk[1]:
                para("• " + item, False, style="English")
        elif kind in ("ask", "mistakes"):
            fill = "EEF4FF" if kind == "ask" else "FFF3F3"
            label = "ماذا قد يسأل الممتحن؟ — What the examiner may ask" if kind == "ask" else "أخطاء شائعة — Common mistakes"
            _, cell = box(fill)
            cell_para(cell, label, True, first=True, bold=True,
                      color=RGBColor(0x2F, 0x6F, 0xDB) if kind == "ask" else RGBColor(0xC5, 0x30, 0x30))
            for item in blk[1]:
                cell_para(cell, "• " + item, True)
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif kind == "code":
            _, rel, a, b, lines = blk
            p = para(f"{rel} — lines {a}–{b} (verbatim)", False, style="Code Caption")
            p.paragraph_format.keep_with_next = True
            t, cell = box("F4F6FA", rtl=False)
            first = True
            for n, text in lines:
                cp = cell.paragraphs[0] if first else cell.add_paragraph()
                first = False
                cp.style = doc.styles["Code Line"]
                bidi(cp, False)
                r = cp.add_run(f"{n:>4}  ")
                r.font.color.rgb = RGBColor(0x87, 0x92, 0xA6)
                cp.add_run(text)
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif kind == "pre":
            p = para(blk[2], False, style="Code Caption")
            p.paragraph_format.keep_with_next = True
            t, cell = box("F4F6FA", rtl=False)
            first = True
            for line in blk[1].split("\n"):
                cp = cell.paragraphs[0] if first else cell.add_paragraph()
                first = False
                cp.style = doc.styles["Code Line"]
                bidi(cp, False)
                cp.add_run(line)
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif kind == "img":
            _, rel, cap_ar, cap_en, width = blk
            doc.add_picture(str(ROOT / rel), width=Cm(min(width, 17.0)))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            p = para(cap_ar, True, style="Caption Text"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p = para(cap_en, False, style="Caption Text"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif kind == "table":
            _, headers, rows, direction = blk
            rtl = direction == "rtl"
            t = doc.add_table(rows=1, cols=len(headers))
            t.style = doc.styles["Table Grid"]
            if rtl:
                table_bidi(t)
            for i, h in enumerate(headers):
                cell = t.rows[0].cells[i]
                shade(cell, "0B3D91")
                cell_para(cell, h, rtl, first=True, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF), size=9)
            for row in rows:
                cells = t.add_row().cells
                for i, value in enumerate(row):
                    cell_para(cells[i], str(value), rtl, first=True, size=9)
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif kind in ("tip", "warn"):
            _, cell = box("EAF6EE" if kind == "tip" else "FDF1E7")
            cell_para(cell, blk[1], True, first=True)
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif kind == "say":
            _, cell = box("F1F0FB")
            cell_para(cell, "قُل هذا — Say this", True, first=True, bold=True, color=RGBColor(0x6B, 0x46, 0xC1), size=8.5)
            cell_para(cell, blk[1], True)
            cp = cell_para(cell, blk[2], False, size=9.5, color=RGBColor(0x33, 0x41, 0x5A))
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
        elif kind == "qa":
            qn_count += 1
            _, q_ar, a_ar, q_en, a_en = blk
            p = para(f"س{qn_count}: {q_ar}", True, style="QA Question")
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(6)
            p = para(a_ar, True)
            p.paragraph_format.keep_with_next = True
            p = doc.add_paragraph(style="English")
            bidi(p, False)
            r = p.add_run(f"Q{qn_count}. "); r.bold = True; r.font.color.rgb = BLUE
            add_rich(p, q_en, False)
            p = doc.add_paragraph(style="English")
            bidi(p, False)
            r = p.add_run("A: "); r.bold = True; r.font.color.rgb = BLUE
            add_rich(p, a_en, False)
        elif kind == "pagebreak":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    doc.core_properties.title = G.TITLE_EN
    doc.core_properties.subject = "TrafficSim defence preparation"
    doc.save(OUT_DOCX)
    return qn_count


# ------------------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-tests", action="store_true")
    args = ap.parse_args()

    outputs = engine_outputs(args.skip_tests)
    OUT_LOG.write_text("\n\n".join(f"{k}\n{'-' * len(k)}\n{v}" for k, v in outputs.items()) + "\n", encoding="utf-8")
    blocks = resolve(outputs)
    n_qa = sum(1 for b in blocks if b[0] == "qa")
    assert n_qa >= 60, n_qa
    OUT_HTML.write_text(render_html(blocks), encoding="utf-8")
    print_pdf()
    n_docx_qa = build_docx(blocks)
    print(f"Q&A items: {n_qa} (docx {n_docx_qa})")
    for f in (OUT_HTML, OUT_PDF, OUT_DOCX, OUT_LOG):
        print(f"{f.name}: {f.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
