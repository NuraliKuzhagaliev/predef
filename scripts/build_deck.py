"""Build docs/defense/diploma-presentation.pptx from docs/defense/presentation-content.md.

Numbers are read from results/ (metrics.json, csv); nothing is typed in by hand except
text copied from the defense documents. Requires python-pptx (``pip install python-pptx``).
Run: python scripts/build_deck.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "docs" / "defense" / "diploma-presentation.pptx"
REPO = "github.com/NuraliKuzhagaliev/predef"

NAVY, INK, MUTED = "0B1F3A", "1B2B3F", "5B6B7F"
TEAL, AMBER, TINT, SOFT = "0E9AA7", "D98E04", "EAF1F6", "8FA3BF"
WHITE = "FFFFFF"
FONT, MONO = "Calibri", "Courier New"
TOTAL = 17


def rgb(hex_: str) -> RGBColor:
    return RGBColor.from_string(hex_)


# ---------------------------------------------------------------- data from results ----
metrics = json.loads((RES / "metrics.json").read_text(encoding="utf-8"))
e2e = metrics["pipeline_e2e"]
DEF, BUD = e2e["default_threshold"], e2e["frozen_budget_rf42"]
bin_test = pd.read_csv(RES / "original_binary_test.csv").set_index("model_id")
fam = pd.read_csv(RES / "family_recall.csv")
fz = fam[(fam.config == "random_forest_42") & (fam.family == "Fuzzers")].set_index("rule")["recall"]
audit = metrics["audit"]
thr = metrics["frozen_budget"]["thresholds"]["random_forest_42"]
comp = pd.read_csv(RES / "article_comparison.csv")
n_match, n_cmp = int((comp.status == "match").sum()), len(comp)
multi = pd.read_csv(RES / "original_multiclass_test.csv").set_index("model_id")


def pct(x: float, d: int = 2) -> str:
    return f"{100 * x:.{d}f} %"


# ------------------------------------------------------------------------- helpers ----
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def new_slide(title: str | None, n: int, dark: bool = False, notes: str = ""):
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = rgb(NAVY if dark else WHITE)
    if title:
        text(s, 0.6, 0.35, 12.1, 0.9, title, 36, True, WHITE if dark else NAVY, name="Title")
    text(s, 11.5, 7.0, 1.3, 0.3, f"{n} / {TOTAL}", 11, False, SOFT if dark else MUTED,
         align=PP_ALIGN.RIGHT, name="Slide number")
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def text(s, x, y, w, h, content, size=16, bold=False, color=INK, align=PP_ALIGN.LEFT,
         font=FONT, anchor=MSO_ANCHOR.TOP, name=None, italic=False):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = content if isinstance(content, list) else [content]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = line
        f = r.font
        f.size, f.bold, f.italic, f.name = Pt(size), bold, italic, font
        f.color.rgb = rgb(color)
    return box


def bullets(s, x, y, w, h, items, size=16, color=INK, gap=8, name="Bullets"):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Emu(Inches(0.28))))
        pPr.set("indent", str(-Emu(Inches(0.28))))
        bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
        pPr.append(bu)
        runs = item if isinstance(item, list) else [(item, False)]
        for t, b in runs:
            r = p.add_run()
            r.text = t
            r.font.size, r.font.bold, r.font.name = Pt(size), b, FONT
            r.font.color.rgb = rgb(color)
    return box


def card(s, x, y, w, h, fill=TINT, dashed=False, line=None, radius=0.06, name="Card"):
    shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.name = name
    shp.adjustments[0] = radius
    if fill:
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(fill)
    else:
        shp.fill.background()
    if dashed or line:
        shp.line.color.rgb = rgb(line or AMBER)
        shp.line.width = Pt(1.5)
        if dashed:
            shp.line.dash_style = MSO_LINE.DASH
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def badge(s, x, y, d, label, fill=TEAL, size=16):
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    c.name = "Badge"
    c.fill.solid()
    c.fill.fore_color.rgb = rgb(fill)
    c.line.fill.background()
    c.shadow.inherit = False
    tf = c.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.size, r.font.bold, r.font.name = Pt(size), True, FONT
    r.font.color.rgb = rgb(WHITE)


def stat(s, x, y, w, h, value, label, vcolor=TEAL, fill=TINT, vsize=34, lsize=13):
    card(s, x, y, w, h, fill, name="Stat card")
    text(s, x + 0.15, y + 0.12, w - 0.3, h * 0.5, value, vsize, True, vcolor,
         anchor=MSO_ANCHOR.MIDDLE, name="Stat value")
    text(s, x + 0.15, y + h * 0.58, w - 0.3, h * 0.38, label, lsize, False, INK, name="Stat label")


def picture(s, path: Path, x, y, maxw, maxh, name="Picture"):
    with Image.open(path) as im:
        w, h = im.size
    scale = min(maxw / w, maxh / h)
    pw, ph = w * scale, h * scale
    pic = s.shapes.add_picture(str(path), Inches(x + (maxw - pw) / 2), Inches(y + (maxh - ph) / 2),
                               Inches(pw), Inches(ph))
    pic.name = name
    return pic


def arrow(s, x, y, w=0.35, h=0.3, color=SOFT):
    a = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    a.name = "Arrow"
    a.fill.solid()
    a.fill.fore_color.rgb = rgb(color)
    a.line.fill.background()
    a.shadow.inherit = False


def code_card(s, x, y, w, h, lines, size=13, fill=NAVY, color="D6E4F0", name="Code"):
    card(s, x, y, w, h, fill, radius=0.04, name=name + " card")
    box = text(s, x + 0.25, y + 0.2, w - 0.5, h - 0.4, lines, size, False, color, font=MONO, name=name)
    for p in box.text_frame.paragraphs:
        p.space_after = Pt(2)


def table(s, x, y, w, rows, col_w, size=13, header_fill=NAVY, row_h=0.42, name="Table"):
    shape = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w),
                               Inches(row_h * len(rows)))
    shape.name = name
    t = shape.table
    tbl_pr = t._tbl.tblPr
    tbl_pr.set("bandRow", "0")
    tbl_pr.set("firstRow", "0")
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(header_fill if i == 0 else (TINT if i % 2 else WHITE))
            cell.margin_left = cell.margin_right = Inches(0.1)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            r = p.add_run()
            r.text = str(val)
            r.font.size, r.font.name = Pt(size), FONT
            r.font.bold = i == 0
            r.font.color.rgb = rgb(WHITE if i == 0 else INK)
    return shape


# ===================================================================== slides ==========
# 1 Title
s = new_slide(None, 1, dark=True, notes=(
    "We built and evaluated a reproducible machine-learning intrusion-detection prototype and used "
    "it to measure what an alert budget costs."))
text(s, 0.8, 1.5, 11.5, 2.2, "Development and Evaluation of a Network Intrusion Detection System "
     "Using Machine Learning", 44, True, WHITE, name="Title")
text(s, 0.8, 4.0, 11.5, 0.5, "Abylay Tabayev, Nurali Kuzhagaliev  ·  groups CS-2428, CS-2404", 22,
     False, "CADCFC")
text(s, 0.8, 4.6, 11.5, 0.5, "Supervisor: Indira Orman  ·  School of Cybersecurity, Astana IT University",
     20, False, "CADCFC")
card(s, 0.8, 5.9, 5.6, 0.7, TEAL, radius=0.3, name="Repo pill")
text(s, 0.8, 5.9, 5.6, 0.7, REPO, 20, True, WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
     name="Repo link")

# 2 Problem statement
s = new_slide("Problem statement", 2, notes=(
    "Good-looking benchmark scores are not the same as a system an analyst can live with."))
bullets(s, 0.6, 1.5, 5.6, 3.4, [
    "A classifier is useful only if missed attacks and false alerts are acceptable",
    "Benchmark accuracy hides this trade-off",
    f"Default random forest on UNSW-NB15 flags {pct(bin_test.loc['random_forest','false_positive_rate'])} "
    f"of normal flows",
    f"Ten-class macro F1 is only {multi.loc['random_forest','macro_f1']:.4f}",
], 18, gap=12)
stat(s, 0.6, 5.0, 2.7, 1.5, pct(bin_test.loc["random_forest", "attack_recall"]), "attack recall")
stat(s, 3.5, 5.0, 2.7, 1.5, pct(bin_test.loc["random_forest", "false_positive_rate"]),
     "normal flows flagged (FPR)", vcolor=AMBER)
rows = [["Binary test", "Recall", "FPR", "Macro F1"]]
for mid, name in (("majority", "Majority baseline"), ("logistic_regression", "Logistic regression"),
                  ("random_forest", "Random forest"), ("hist_gradient_boosting", "Hist. boosting")):
    r = bin_test.loc[mid]
    rows.append([name, f"{r.attack_recall:.4f}", f"{r.false_positive_rate:.4f}", f"{r.macro_f1:.4f}"])
table(s, 6.9, 1.6, 5.8, rows, [2.5, 1.0, 1.0, 1.3], 15, row_h=0.6, name="Model table")
text(s, 6.9, 4.8, 5.8, 0.8, "Published UNSW-NB15 test file, default decision rule. The majority "
     "baseline has recall 1.0 and FPR 1.0: recall alone is not enough.", 13, False, MUTED)

# 3 Motivation
s = new_slide("Motivation", 3, notes=(
    "We wanted to see, end to end, what happens when we cut false alarms."))
bullets(s, 0.6, 1.6, 5.2, 4.5, [
    "Analyst time is limited: every false alert is a cost",
    "Attack families are lost unevenly when the threshold changes",
    "Security-ML evaluation is known to suffer from leakage and selection bias (Arp et al., 2022)",
], 20, gap=18)
picture(s, RES / "figures" / "family_recall_rf42.png", 6.1, 1.4, 6.8, 5.3, "Family recall chart")

# 4 Research background
s = new_slide("Research background: the scientific article", 4, notes=(
    "The article is our scientific basis; today's work is the implementation, prototype and its "
    "verification."))
bullets(s, 0.6, 1.5, 6.0, 4.8, [
    "Our article audits supervised NIDS pipelines on UNSW-NB15: 42 predictors, 4 models",
    f"{pct(audit['test_rows_matching_train_vector_pct'] / 100)} of test flows have a training twin",
    "Model preference depends on the protocol; a 1 % FPR budget loses the Fuzzers family",
    "No new algorithm and no independent-traffic claim",
    "The diploma project implements this protocol as a system",
], 18, gap=14)
card(s, 7.0, 1.6, 5.7, 3.4, TINT, name="Figure card")
picture(s, ROOT / "docs" / "research" / "group_validation.png", 7.15, 1.75, 5.4, 2.7,
        "Article figure")
text(s, 7.15, 4.5, 5.4, 0.4, "Article, Fig. 1: grouped-validation macro F1", 12, False, MUTED)

# 5 Objectives
s = new_slide("Objectives", 5, notes="Four objectives, each with a checkable result.")
objs = [
    ("Reproduce", "Reproducible implementation of the article's protocol"),
    ("Build", "Working prototype: event, preprocessing, detection, alert, evaluation"),
    ("Verify", "Automated tests, including reproduction of the article's numbers"),
    ("Report", "Trade-offs with explicit limits"),
]
for i, (head, body) in enumerate(objs):
    cx = 0.6 + (i % 2) * 6.2
    cy = 1.6 + (i // 2) * 2.2
    card(s, cx, cy, 5.9, 1.9, TINT, name="Objective card")
    badge(s, cx + 0.3, cy + 0.3, 0.7, str(i + 1), TEAL, 22)
    text(s, cx + 1.3, cy + 0.3, 4.4, 0.5, head, 24, True, NAVY)
    text(s, cx + 1.3, cy + 0.9, 4.4, 0.9, body, 16, False, INK)
text(s, 0.6, 6.2, 12.1, 0.5, "Research → problem → solution → architecture → implementation → "
     "prototype → experiment → testing → metrics → results", 14, False, MUTED)

# 6 Proposed solution
s = new_slide("Proposed solution", 6, notes=(
    "The solution is not a new model but a verifiable way to run and judge one."))
steps = [("Event", "flow record,\n42 predictors"), ("Preprocessing", "schema check,\nfitted pipeline"),
         ("Detection", "RF score ≥\nthreshold"), ("Alert", "family, severity,\nJSON line"),
         ("Evaluation", "vs. ground\ntruth")]
for i, (head, body) in enumerate(steps):
    cx = 0.6 + i * 2.5
    card(s, cx, 1.6, 2.0, 1.7, NAVY if i == 2 else TINT, name="Step card")
    text(s, cx + 0.1, 1.75, 1.8, 0.4, head, 17, True, WHITE if i == 2 else NAVY, align=PP_ALIGN.CENTER)
    text(s, cx + 0.1, 2.3, 1.8, 0.9, body.split("\n"), 14, False, "D6E4F0" if i == 2 else INK,
         align=PP_ALIGN.CENTER)
    if i < 4:
        arrow(s, cx + 2.05, 2.3, 0.4, 0.3)
bullets(s, 0.6, 3.9, 12.1, 2.8, [
    "Auditable pipeline: schema gate and leak-free preprocessing",
    f"Detector = random forest score + threshold frozen on validation data (FPR ≤ 1 %, t = {thr:.4f})",
    "Alerts as JSON Lines; evaluation against ground truth",
    "Everything reproducible with one command",
], 20, gap=16)

# 7 System architecture (native shapes)
s = new_slide("System architecture", 7, notes=(
    "Walk left to right: sources, collection, processing, detection, alerting, evaluation. Dashed "
    "boxes are not implemented. Repository map: gitdiagram.com/NuraliKuzhagaliev/predef."))
cols = [
    ("Data sources", ["UNSW-NB15 CSV", "sample_flows.csv"]),
    ("Collection", ["CsvFlowSource", "batch replay"]),
    ("Processing", ["schema validation", "preprocessing pipeline"]),
    ("Detection / ML", ["random forest score", "frozen threshold", "family classifier"]),
    ("Alerting", ["alert + severity", "alerts.jsonl"]),
    ("Evaluation", ["recall, FPR, precision", "macro F1, per-family", "ground truth"]),
]
cw, gap = 1.85, 0.2
for i, (head, items) in enumerate(cols):
    cx = 0.6 + i * (cw + gap)
    card(s, cx, 1.55, cw, 2.7, TINT, name="Layer card")
    text(s, cx + 0.12, 1.7, cw - 0.24, 0.5, head, 16, True, NAVY)
    text(s, cx + 0.12, 2.3, cw - 0.24, 1.9, items, 15, False, INK)
    if i < len(cols) - 1:
        arrow(s, cx + cw - 0.02, 2.75, 0.24, 0.26)
card(s, 0.6, 4.5, 11.8, 0.6, NAVY, name="Storage card")
text(s, 0.6, 4.5, 11.8, 0.6, "Storage:  models/*.joblib   ·   results/ (metrics.json, csv, png, md)   ·   "
     "input file hashes", 14, False, WHITE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.6, 5.3, 4.0, 0.4, "Not implemented (future work):", 14, True, AMBER)
for i, label in enumerate(["Endpoints + flow exporter", "SIEM / log shipper", "Analyst dashboard"]):
    card(s, 0.6 + i * 4.0, 5.75, 3.7, 0.7, None, dashed=True, name="Not implemented")
    text(s, 0.6 + i * 4.0, 5.75, 3.7, 0.7, label, 15, False, INK, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.6, 6.7, 9.0, 0.3, "Repository map: gitdiagram.com/NuraliKuzhagaliev/predef", 12, False, MUTED)

# 8 Data flow
s = new_slide("Data flow", 8, notes=(
    "The threshold is data chosen on validation, frozen before the test file is touched."))
text(s, 0.6, 1.4, 6, 0.4, "Training and operating point", 18, True, NAVY)
tr = ["Training file", "Split 80/20\n(seed 42)", "Fit 4 models,\nselect by macro F1",
      "Grouped fold 0:\n140,272 / 35,069", "Threshold at\nFPR ≤ 1 %", "Frozen detector"]
for i, label in enumerate(tr):
    cx = 0.6 + i * 2.05
    card(s, cx, 1.95, 1.8, 1.25, NAVY if i == 5 else TINT, name="Flow step")
    text(s, cx + 0.08, 1.95, 1.64, 1.25, label.split("\n"), 13, i == 5, WHITE if i == 5 else INK,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    if i < 5:
        arrow(s, cx + 1.82, 2.45, 0.2, 0.25)
text(s, 0.6, 3.6, 6, 0.4, "Detection", 18, True, NAVY)
de = ["Flow CSV\n(5,000 per batch)", "Validate\n42 columns", "Pipeline\nattack score",
      "score ≥\nthreshold?", "Family model\n(flagged only)", "Alert JSON\n+ evaluation"]
for i, label in enumerate(de):
    cx = 0.6 + i * 2.05
    card(s, cx, 4.15, 1.8, 1.25, TEAL if i == 3 else TINT, name="Flow step")
    text(s, cx + 0.08, 4.15, 1.64, 1.25, label.split("\n"), 13, i == 3, WHITE if i == 3 else INK,
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    if i < 5:
        arrow(s, cx + 1.82, 4.65, 0.2, 0.25)
bullets(s, 0.6, 5.75, 12.1, 1.2, [
    "Malformed input stops the run: no partial alert file is written",
    "The test file never selects a model or a threshold",
], 16, gap=6)

# 9 Implementation
s = new_slide("Implementation", 9, notes="Small modules, each with tests; the code is the evidence. "
              "The picture is the GitDiagram map of the repository.")
bullets(s, 0.6, 1.4, 6.3, 2.4, [
    "Python 3.13, scikit-learn 1.7.0 (pinned), package nids",
    "Modules: schema, data/audit, preprocessing, detection, pipeline, evaluation, experiment, cli",
    "Work-around for the StratifiedGroupKFold shuffle defect; article models load unchanged",
], 16, gap=8)
code_card(s, 0.6, 3.75, 6.3, 2.75, [
    "def select_threshold(y_true, score, budget=0.01):",
    "    fpr, tpr, thresholds = roc_curve(",
    "        y_true, score, drop_intermediate=False)",
    "    ok = np.flatnonzero(fpr <= budget)",
    "    best = ok[np.argmax(tpr[ok])]",
    "    return float(thresholds[best])",
], 13)
text(s, 0.6, 6.55, 6.3, 0.3, "src/nids/detection/threshold.py: max recall subject to validation FPR ≤ budget",
     11, False, MUTED)
card(s, 7.2, 1.3, 5.5, 5.55, TINT, name="GitDiagram card")
picture(s, ROOT / "diagrams" / "gitdiagram.png", 7.3, 1.4, 5.3, 5.35, "GitDiagram of the repository")

# 10 Prototype
s = new_slide("Prototype", 10, notes=(
    "Live demo: run the command, show alerts, point at the JSON."))
code_card(s, 0.6, 1.5, 6.0, 1.9, [
    "> python -m nids demo",
    "Detector : Random forest (threshold 0.500000)",
    "Flows    : 100",
    "Alerts   : 91 -> results\\alerts_demo.jsonl",
], 13, name="Terminal")
code_card(s, 0.6, 3.6, 6.0, 2.0, [
    '{"flow_id": 2, "score": 0.9886,',
    ' "threshold": 0.5, "severity": "high",',
    ' "detector": "nids-prototype:Random forest",',
    ' "predicted_family": "Analysis",',
    ' "family_confidence": 0.3203, ...}',
], 13, name="Alert JSON")
text(s, 0.6, 5.75, 6.0, 0.5, "Real output of the demo on 100 unlabelled sample flows.", 12, False, MUTED)
stat(s, 7.0, 1.5, 2.8, 1.8, f"{DEF['alerts']:,}", "alerts, default threshold 0.5", vcolor=NAVY, vsize=32)
stat(s, 9.9, 1.5, 2.8, 1.8, f"{BUD['alerts']:,}", f"alerts, frozen threshold {thr:.4f}", vsize=32)
bullets(s, 7.0, 3.7, 5.7, 3.0, [
    "Replay of the full test file: 82,332 flows",
    "Alert: id, time, score, threshold, severity, predicted family",
    "JSON Lines is the integration point for a future SIEM shipper",
], 16, gap=10)

# 11 Experimental setup
s = new_slide("Experimental setup", 11, notes="Hypotheses H1 to H4 were stated before looking at the output.")
stat(s, 0.6, 1.5, 2.9, 1.3, "175,341", "training flows", vcolor=NAVY, vsize=30)
stat(s, 3.7, 1.5, 2.9, 1.3, "82,332", "test flows", vcolor=NAVY, vsize=30)
stat(s, 6.8, 1.5, 2.9, 1.3, "9 + Normal", "attack families", vcolor=NAVY, vsize=30)
stat(s, 9.9, 1.5, 2.8, 1.3, "42", "predictors (39 numeric)", vcolor=NAVY, vsize=30)
rows = [["Part", "What is done"],
        ["E2 Audit", "repeated predictor vectors; test rows with a training twin"],
        ["E1 Original protocol", "80/20 split, 4 models, select by validation macro F1, score test once"],
        ["E3 Frozen budget", "grouped fold 0, threshold at validation FPR ≤ 1 %, freeze, score test"],
        ["E4 Pipeline", "replay the test file as events with both operating points"]]
table(s, 0.6, 3.15, 12.1, rows, [2.9, 9.2], 15, row_h=0.62, name="Procedure table")
text(s, 0.6, 6.4, 12.1, 0.5, "Fixed hyperparameters, seed 42, no tuning. File hashes and library "
     "versions are saved in results/metrics.json.", 13, False, MUTED)

# 12 Testing
s = new_slide("Testing methodology", 12, notes=(
    "We test that the code is right, and that it agrees with published numbers."))
stat(s, 0.6, 1.5, 3.8, 1.6, "62", "pytest tests passed", vsize=44)
stat(s, 4.6, 1.5, 3.8, 1.6, f"{n_match} / {n_cmp}", "article values reproduced", vsize=44)
stat(s, 8.6, 1.5, 4.1, 1.6, "4", "integration tests on real data", vsize=44)
rows = [["Area", "What is checked"],
        ["Components, data", "schema, loader, replay source, alerts, detector save/load"],
        ["Processing", "pipelines, unseen categories, grouped folds, overlap counts"],
        ["Detection, metrics", "threshold respects FPR budget; metrics vs hand calculation"],
        ["End to end", "alerts map to the right flows; failed run keeps old alert file"],
        ["Real data", "audit counts and saved-model scores equal the article"]]
table(s, 0.6, 3.4, 12.1, rows, [2.9, 9.2], 15, row_h=0.55, name="Test table")

# 13 Evaluation metrics
s = new_slide("Evaluation metrics", 13, notes=(
    "Majority baseline: recall 1.0, FPR 1.0. Accuracy-type scores can fool you."))
rows = [["Metric", "Definition", "Why it is here"],
        ["Attack recall", "TP / (TP + FN)", "how many attacks are found"],
        ["False-positive rate", "FP / (FP + TN)", "analyst burden; the budget is defined on it"],
        ["Precision", "TP / (TP + FP)", "how trustworthy an alert is"],
        ["Macro F1", "mean of per-class F1", "not dominated by large classes"],
        ["Per-family recall", "detected / support", "an average can hide a lost family"],
        ["Confusion matrix", "TN, FP, FN, TP", "shows which errors occur"]]
table(s, 0.6, 1.5, 12.1, rows, [2.8, 3.2, 6.1], 16, row_h=0.65, name="Metrics table")
text(s, 0.6, 6.3, 12.1, 0.6, "Not used: accuracy as headline (misleading under imbalance), calibration "
     "metrics, confidence intervals (rows are not independent).", 14, False, MUTED)

# 14 Results
s = new_slide("Results", 14, notes="Fewer alerts are not free: one attack family is largely lost.")
cd = CategoryChartData()
cd.categories = ["Recall", "FPR", "Precision"]
cd.add_series("Default threshold 0.5",
              [DEF["binary"]["attack_recall"], DEF["binary"]["false_positive_rate"],
               DEF["binary"]["attack_precision"]])
cd.add_series("Frozen 1 % budget",
              [BUD["binary"]["attack_recall"], BUD["binary"]["false_positive_rate"],
               BUD["binary"]["attack_precision"]])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.4), Inches(6.4),
                        Inches(3.9), cd)
gf.name = "Operating point chart"
ch = gf.chart
ch.has_legend, ch.legend.position, ch.legend.include_in_layout = True, XL_LEGEND_POSITION.BOTTOM, False
ch.legend.font.size = Pt(12)
ch.value_axis.maximum_scale, ch.value_axis.minimum_scale = 1.0, 0
ch.value_axis.has_major_gridlines = True
ch.value_axis.major_gridlines.format.line.color.rgb = rgb("DDE5EC")
ch.value_axis.tick_labels.font.size = Pt(12)
ch.value_axis.tick_labels.number_format = "0.0"
ch.value_axis.format.line.fill.background()
ch.category_axis.tick_labels.font.size = Pt(13)
for ser, colr in zip(ch.plots[0].series, (SOFT, TEAL), strict=True):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = rgb(colr)
pl = ch.plots[0]
pl.gap_width = 60
pl.has_data_labels = True
pl.data_labels.number_format, pl.data_labels.number_format_is_linked = "0.000", False
pl.data_labels.font.size = Pt(11)
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
picture(s, RES / "confusion_matrix.png", 7.3, 1.4, 5.4, 3.9, "Confusion matrix")
text(s, 7.3, 5.3, 5.4, 0.3, "Frozen budget, replay of 82,332 test flows", 11, False, MUTED,
     align=PP_ALIGN.CENTER)
bullets(s, 0.6, 5.65, 12.1, 1.4, [
    f"Default rule: recall {DEF['binary']['attack_recall']:.4f}, FPR {DEF['binary']['false_positive_rate']:.4f}; "
    f"budget: recall {BUD['binary']['attack_recall']:.4f}, FPR {BUD['binary']['false_positive_rate']:.4f}, "
    f"precision {BUD['binary']['attack_precision']:.4f}",
    f"Fuzzers recall {fz['default_0.5']:.4f} → {fz['validation_fpr_budget']:.4f}; "
    f"{audit['test_rows_matching_train_vector']:,} test flows ({audit['test_rows_matching_train_vector_pct']:.2f} %) "
    f"have a training twin",
], 16, gap=8)

# 15 Limitations
s = new_slide("Limitations", 15, notes="We state the limits ourselves; they define the next stage.")
card(s, 0.6, 1.5, 5.95, 4.2, TINT, name="Scientific card")
text(s, 0.9, 1.7, 5.4, 0.5, "Scientific", 22, True, NAVY)
bullets(s, 0.9, 2.4, 5.4, 3.9, [
    "One cyber-range dataset; within-benchmark results",
    "Repeated predictor vectors; possible TTL artefacts",
    "Fixed, untuned baselines; one split seed",
    "Scores are not calibrated probabilities",
], 19, gap=14)
card(s, 6.8, 1.5, 5.95, 4.2, TINT, name="Engineering card")
text(s, 7.1, 1.7, 5.4, 0.5, "Engineering", 22, True, AMBER)
bullets(s, 7.1, 2.4, 5.4, 3.9, [
    "No live capture, SIEM or analyst dashboard",
    "Batch CSV replay only; no load or latency testing",
    "Throughput measured once on one machine",
    "No claim about independent networks",
], 19, gap=14)

# 16 Future work
s = new_slide("Future work", 16, notes=(
    "The offline prototype is the base for these steps. Dates are estimates to confirm with the supervisor."))
bullets(s, 0.6, 1.5, 12.1, 2.3, [
    "Second dataset or independent capture (planned for April 2027)",
    "Compatible online flow extraction and streaming ingest",
    "SIEM shipper for alerts.jsonl and an analyst view",
    "Calibration and robustness checks",
], 18, gap=10)
tl = [("Dec–Jan", "scope and literature"), ("Jan–Feb", "clean data, grouped splits"),
      ("Feb–Mar", "improve prototype"), ("Mar", "2nd pre-defense (est.)"),
      ("Apr", "second dataset"), ("Apr–May", "thesis, rehearsal"), ("May–Jun", "final defense (est.)")]
for i, (when, what) in enumerate(tl):
    cx = 0.6 + i * 1.75
    badge(s, cx + 0.6, 4.1, 0.5, str(i + 1), AMBER if "est." in what else TEAL, 14)
    text(s, cx, 4.8, 1.65, 0.4, when, 15, True, NAVY, align=PP_ALIGN.CENTER)
    text(s, cx, 5.25, 1.65, 0.9, what, 13, False, INK, align=PP_ALIGN.CENTER)
text(s, 0.6, 6.5, 12.1, 0.4, "Timeline from the pre-defense deck, December 2026 – June 2027; "
     "dates to be confirmed with the supervisor.", 12, False, MUTED)

# 17 Conclusion
s = new_slide("Conclusion", 17, dark=True, notes=(
    "We contribute a verified way to measure a detector honestly. Thank you, questions."))
bullets(s, 0.8, 1.7, 11.5, 3.4, [
    f"Reproducible, tested implementation; {n_match}/{n_cmp} article values reproduced",
    "The prototype shows the alert-volume vs missed-family trade-off end to end",
    "No claim of a deployable IDS or of independent-network performance",
], 22, color=WHITE, gap=18)
text(s, 0.8, 5.3, 11.5, 0.8, "Thank you. Questions?", 36, True, WHITE)
text(s, 0.8, 6.3, 11.5, 0.5, REPO, 18, False, "CADCFC")

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUT)
print("saved", OUT)
