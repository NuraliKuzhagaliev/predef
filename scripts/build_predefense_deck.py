"""Build docs/defense/predefense-deck.pptx in the layout of the department's pre-defense template.

The visual design (white slide, serif titles, teal accents, section names) follows the example deck
"Final Predefence". All numbers are read from results/; screenshots come from the web prototype.
Run: python scripts/build_predefense_deck.py   (requires python-pptx, pandas, Pillow)
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
ASSETS = ROOT / "docs" / "defense" / "assets"
OUT = ROOT / "docs" / "defense" / "predefense-deck.pptx"

NAVY, TEAL, TEAL_D = "173952", "08A9D0", "0B8CAE"
BODY, MUTED, TINT, BORDER, RULE = "2B3642", "6B7886", "EAF4F8", "B9D3DF", "D5E3EA"
WHITE = "FFFFFF"
SERIF = "Times New Roman"
TOTAL = 12
L, R = 0.91, 12.42  # content margins (inches)


def rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h)


# ---------------------------------------------------------------- primitives
def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(0.75)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def _bullet(p, on: bool):
    ppr = p._p.get_or_add_pPr()
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum"):
        for el in ppr.findall(qn(tag)):
            ppr.remove(el)
    if on:
        ppr.set("marL", str(Inches(0.24)))
        ppr.set("indent", str(-Inches(0.24)))
        bu = ppr.makeelement(qn("a:buChar"), {"char": "•"})
        ppr.append(bu)
    else:
        ppr.append(ppr.makeelement(qn("a:buNone"), {}))


def fill_text(tf, paras, size=14, color=BODY, bold=False, align=PP_ALIGN.LEFT, after=4, italic=False):
    """paras: list of items; item = str | dict(text|runs, bullet, size, color, bold, after, align)."""
    tf.word_wrap = True
    first = True
    for item in paras:
        spec = {"text": item} if isinstance(item, str) else dict(item)
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = spec.get("align", align)
        p.space_after = Pt(spec.get("after", after))
        _bullet(p, spec.get("bullet", False))
        runs = spec.get("runs") or [(spec.get("text", ""), {})]
        for text, ro in runs:
            r = p.add_run()
            r.text = text
            f = r.font
            f.name = SERIF
            f.size = Pt(ro.get("size", spec.get("size", size)))
            f.bold = ro.get("bold", spec.get("bold", bold))
            f.italic = ro.get("italic", spec.get("italic", italic))
            f.color.rgb = rgb(ro.get("color", spec.get("color", color)))


def text(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, name=None, **kw):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    fill_text(tf, paras if isinstance(paras, list) else [paras], **kw)
    if name:
        tb.name = name
    return tb


def sub(slide, x, y, w, label):
    return text(slide, x, y, w, 0.35, [label], size=17, color=TEAL_D, bold=True, name=f"Subhead {label}")


def bullets(items, **extra):
    return [{"text": t, "bullet": True, **extra} if isinstance(t, str) else {**t, "bullet": True, **extra} for t in items]


# ---------------------------------------------------------------- frame
def frame(prs, title: str, n: int, notes: str):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0.62, 0.5, 0.05, 0.56, TEAL, name="Title mark")
    text(s, 0.94, 0.5, 11.2, 0.66, [title], size=28, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE, name="Title")
    rect(s, 12.5, 0.2, 0.4, 0.05, TEAL, name="Corner teal")
    rect(s, 12.94, 0.2, 0.22, 0.05, NAVY, name="Corner navy")
    rect(s, L, 1.3, 1.6, 0.04, TEAL, name="Title rule accent")
    rect(s, L + 1.6, 1.31, R - L - 1.6, 0.012, "BBD6E1", name="Title rule")
    rect(s, L, 7.0, 0.6, 0.03, TEAL, name="Footer accent")
    rect(s, L + 0.6, 7.012, R - L - 0.6, 0.012, RULE, name="Footer rule")
    text(s, R - 0.5, 7.07, 0.5, 0.2, [str(n)], size=8, color=MUTED, align=PP_ALIGN.RIGHT, name="Slide number")
    s.notes_slide.notes_text_frame.text = notes
    return s


# ---------------------------------------------------------------- tables
def _border(cell, sides, color=BORDER, w=0.75):
    tcpr = cell._tc.get_or_add_tcPr()
    for side in ("lnL", "lnR", "lnT", "lnB"):
        for el in tcpr.findall(qn(f"a:{side}")):
            tcpr.remove(el)
    for side in ("lnL", "lnR", "lnT", "lnB"):
        ln = tcpr.makeelement(qn(f"a:{side}"), {"w": str(int(Pt(w))), "cap": "flat", "cmpd": "sng", "algn": "ctr"})
        if side in sides:
            sf = ln.makeelement(qn("a:solidFill"), {})
            sf.append(sf.makeelement(qn("a:srgbClr"), {"val": color}))
            ln.append(sf)
        else:
            ln.append(ln.makeelement(qn("a:noFill"), {}))
        tcpr.append(ln)
    # schema order: borders must precede the fill element
    fills = [e for e in tcpr if e.tag in (qn("a:solidFill"), qn("a:noFill"))]
    for e in fills:
        tcpr.remove(e)
        tcpr.append(e)


def table(slide, x, y, widths, rows, row_h, size=11, header=False, zebra=True, first_bold=True, name="Table"):
    gf = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)), Inches(row_h * len(rows)))
    gf.name = name
    tbl = gf.table
    tbl.first_row = tbl.horz_banding = False
    for i, w in enumerate(widths):
        tbl.columns[i].width = Inches(w)
    for r_i, row in enumerate(rows):
        tbl.rows[r_i].height = Inches(row_h)
        is_head = header and r_i == 0
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i, c_i)
            cell.margin_left = cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            band = zebra and not is_head and (r_i - (1 if header else 0)) % 2 == 1
            cell.fill.fore_color.rgb = rgb("D6E8EF" if is_head else (TINT if band else WHITE))
            fill_text(cell.text_frame, [val], size=size, color=NAVY if (is_head or (first_bold and c_i == 0)) else BODY,
                      bold=is_head or (first_bold and c_i == 0), after=0)
            _border(cell, ("lnT", "lnB", "lnL", "lnR"))
    return gf


# ---------------------------------------------------------------- data
def load_numbers():
    bud = pd.read_csv(RES / "frozen_budget_metrics.csv")
    bud = bud[(bud.config == "random_forest_42") & (bud.split == "published_test")].set_index("rule")
    fam = pd.read_csv(RES / "family_recall.csv")
    fam = fam[fam.config == "random_forest_42"]
    d = fam[fam.rule == "default_0.5"].set_index("family")["recall"]
    b = fam[fam.rule == "validation_fpr_budget"].set_index("family")["recall"]
    return bud, d, b


def pct(v: float, d: int = 1) -> str:
    return f"{v * 100:.{d}f}%"


# ---------------------------------------------------------------- slides
def title_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.shapes.add_picture(str(ASSETS / "aitu-logo.png"), Inches(0.38), Inches(0.12), width=Inches(3.0)).name = "University logo"
    text(s, 7.5, 0.38, 5.7, 0.4, ["School of cybersecurity"], size=18, color="3A4A5C", align=PP_ALIGN.RIGHT, name="School")
    text(s, 1.0, 1.78, 11.33, 1.5, ["Development and Evaluation of a Network Intrusion Detection System Using Machine Learning"],
         size=26, color=NAVY, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, name="Title")
    text(s, 1.0, 3.62, 11.33, 0.3, ["Research focus: threshold-aware evaluation of supervised detectors on UNSW-NB15 and CICIDS2017, "
                                   "and a web-based prototype for CSV analysis"], size=12, color=TEAL_D, align=PP_ALIGN.CENTER,
         name="Research focus")
    rect(s, 5.69, 4.0, 1.96, 0.035, TEAL, name="Subtitle accent")
    info = ["Full Name: Abylay Tabayev, Nurali Kuzhagaliev", "Group: CS-2428, CS-2404",
            "Scientific Supervisor: Indira Orman, Associate Professor", "Signature: ____________", "Date: 18.12.2026"]
    text(s, 1.69, 4.55, 9.5, 2.2, info, size=15, color="1F2D3A", after=7, name="Authors")
    rect(s, 0, 7.37, 3.54, 0.13, TEAL, name="Bottom teal")
    rect(s, 3.54, 7.37, 9.793, 0.13, NAVY, name="Bottom navy")
    rect(s, 12.94, 6.71, 0.4, 0.09, NAVY, name="Corner navy")
    rect(s, 12.62, 6.89, 0.72, 0.1, TEAL, name="Corner teal")
    s.notes_slide.notes_text_frame.text = ("Good afternoon. Our diploma project evaluates machine-learning intrusion detectors under an "
                                           "explicit alert budget and wraps the evaluated model in a local web prototype.")


def slide_relevance(prs, bud):
    s = frame(prs, "1. Project Relevance, Goal, and Objectives", 2,
              "A detector that scores well on a benchmark is not automatically usable. We measure what an alert budget costs, "
              "and we plan to check whether results hold on a second dataset.")
    rect(s, 6.24, 1.52, 0.012, 5.2, RULE, name="Column divider")
    sub(s, L, 1.55, 5.2, "Relevance")
    d = bud.loc["default_0.5"]
    text(s, L, 2.0, 5.1, 4.8, [
        {"text": "A model that looks accurate on one benchmark may be unusable for an analyst, or unreliable on other data.", "after": 10},
        *bullets([
            f"At the default threshold a random forest detects {pct(d.attack_recall)} of attacks but flags "
            f"{pct(d.false_positive_rate)} of normal flows on the UNSW-NB15 test file.",
            "Aggregate scores hide uneven losses: when false alarms are capped, some attack families are lost first.",
            "Datasets differ in features, labels and leakage risk: 10.37% of UNSW-NB15 test rows have an exact twin in the training file.",
        ], after=6),
    ], size=15, name="Relevance text")
    sub(s, 6.5, 1.55, 5.9, "Research aim")
    text(s, 6.5, 2.0, 5.9, 1.0, ["Develop and evaluate a prototype web-based network intrusion detection system that uses machine "
                                 "learning to detect attacks and to measure how well results hold across datasets."], size=14)
    sub(s, 6.5, 3.35, 5.9, "Objectives")
    text(s, 6.5, 3.8, 5.9, 3.0, [
        "1. Reproduce and audit the supervised protocol on UNSW-NB15.",
        "2. Prepare CICIDS2017 and map semantically compatible features.",
        "3. Compare Logistic Regression, Random Forest and Histogram Gradient Boosting within and across datasets.",
        "4. Analyse false alarms, missed attacks and weak attack families.",
        "5. Build a FastAPI and React system for CSV analysis, alerts and dataset replay.",
    ], size=15, after=8, name="Objectives")


LIT_HEAD = ["Study", "Method / contribution", "Limitation / relevance"]
LIT_1 = [
    ["[1] Khraisat et al. (2019)", "Survey of intrusion detection techniques, datasets and challenges.", "Frames signature, anomaly and ML-based detection (Chapter 1)."],
    ["[2] Yang et al. (2022)", "Systematic review of methods and datasets for anomaly-based NIDS.", "Guides dataset choice and evaluation practice."],
    ["[3] Goldschmidt & Chudá (2025)", "Survey of network intrusion datasets with limitations and recommendations.", "Basis for stating dataset limitations."],
    ["[4] Cantone et al. (2024)", "Cross-dataset generalization study of ML for network intrusion detection.", "Direct motivation for transfer experiments."],
    ["[5] Arp et al. (2022)", "Dos and don'ts of machine learning in computer security.", "Pitfalls such as leakage and sampling bias shape our protocol."],
    ["[6] Moustafa & Slay (2015)", "Introduces the UNSW-NB15 dataset.", "Primary dataset of this work."],
    ["[7] Moustafa & Slay (2016)", "Statistical analysis of UNSW-NB15 and comparison with KDD99.", "Dataset characteristics against an older benchmark."],
    ["[8] Al-Daweri et al. (2020)", "Analysis of the KDD99 and UNSW-NB15 datasets for intrusion detection.", "Feature and data analysis of both benchmarks."],
]
LIT_2 = [
    ["[9] Xie et al. (2022)", "Analysis and detection of attacks under overlapping behavior attributes.", "Class overlap limits what any detector can separate."],
    ["[10] Sarhan et al. (2021)", "NetFlow versions of datasets for ML-based NIDS.", "Common NetFlow features across datasets."],
    ["[11] Sarhan et al. (2022)", "Towards a standard feature set for NIDS datasets.", "Motivates mapping compatible features across datasets."],
    ["[12] Algarni (2026)", "Comparative study of classical supervised models on UNSW-NB15.", "Reference point for our model comparison."],
    ["[13] Alcinous & Arabo (2026)", "Cross-dataset study of metric inflation (UNSW-NB15, IoT-23); preprint.", "Not peer-reviewed; used only as a caution about inflated metrics."],
]


def slide_literature(prs):
    s = frame(prs, "2. Literature Review (1/2)", 3,
              "Surveys and dataset papers define the setting; Cantone et al. and Arp et al. motivate our cross-dataset and leakage-aware protocol.")
    table(s, L, 1.6, [3.0, 4.6, 3.91], [LIT_HEAD, *LIT_1], 0.52, size=11, header=True, name="Literature table 1")
    s = frame(prs, "2. Literature Review (2/2)", 4,
              "The gap we address is a fixed alert budget, checked across datasets and exposed through a working analysis tool.")
    table(s, L, 1.6, [3.0, 4.6, 3.91], [LIT_HEAD, *LIT_2], 0.58, size=11, header=True, name="Literature table 2")
    text(s, L, 5.5, R - L, 0.7, [{"runs": [("Focus of this work: ", {"bold": True, "color": TEAL_D}),
                                           ("results at a fixed false-positive budget, checked across datasets and available through a working analysis tool.", {})]}],
         size=14, name="Focus")
    text(s, L, 6.15, R - L, 0.7, [{"runs": [("Our contribution: ", {"bold": True, "color": TEAL_D}),
                                            ("frozen-threshold evaluation, per-family recall, an overlap audit and a web prototype that exposes the same model, "
                                             "without presenting benchmark scores as deployment accuracy.", {})]}], size=14, name="Contribution")


def slide_design(prs):
    s = frame(prs, "3. Research Methodology — Experimental Design", 5,
              "UNSW-NB15 is implemented and audited. CICIDS2017 and the transfer experiment are planned and not yet run.")
    sub(s, L, 1.5, 5.6, "Datasets and data preparation")
    text(s, L, 1.95, 5.5, 4.9, bullets([
        "UNSW-NB15 (used): published train 175,341 and test 82,332 flows; 42 predictors (39 numeric, proto, service, state); binary label and nine attack families.",
        "CICIDS2017 (planned): flow-based CSV, own adapter and label mapping; only semantically compatible features are shared.",
        "Audit: 10.37% of test rows repeat a training predictor vector; 575 label-conflict groups in the test file.",
        "Validation: 80/20 split of the training file (140,272 / 35,069 flows); the test file is scored once.",
    ], after=9), size=14, name="Dataset text")
    sub(s, 6.7, 1.5, 5.7, "Experiments and models")
    table(s, 6.7, 1.95, [0.7, 5.02], [
        ["E1", "Original protocol: model selection on validation macro-F1, default 0.5 threshold."],
        ["E2", "Input audit: duplicate vectors, label conflicts, train–test overlap."],
        ["E3", "Frozen alert budget: threshold fixed on validation at FPR ≤ 1%, then applied to the test file."],
        ["E4", "Transfer (planned): train on one dataset, test on the other, common features only."],
    ], 0.62, size=12, name="Experiment table")
    text(s, 6.7, 4.6, 5.72, 2.3, bullets([
        "Models: Logistic Regression, Random Forest (60 trees), Histogram Gradient Boosting; majority-class baseline.",
        "Metrics: Macro-F1, precision, recall, false-positive rate, recall per attack family.",
        "Python 3.13.2, scikit-learn 1.7.0; input files fixed by SHA-256.",
    ], after=6), size=13, name="Models text")


def box_row(slide, y, items, h=1.05):
    w, gap = 2.1, 0.25
    for i, (head, body) in enumerate(items):
        x = L + i * (w + gap)
        rect(slide, x, y, w, h, TINT, line=BORDER, name=f"Box {head}")
        rect(slide, x, y, w, 0.05, TEAL, name=f"Box top {head}")
        text(slide, x + 0.08, y + 0.12, w - 0.16, 0.3, [head], size=13, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        text(slide, x + 0.1, y + 0.45, w - 0.2, h - 0.5, [body], size=11, color=BODY, align=PP_ALIGN.CENTER)
        if i < len(items) - 1:
            text(slide, x + w, y + h / 2 - 0.15, gap, 0.3, ["→"], size=16, color=TEAL_D, align=PP_ALIGN.CENTER)


def slide_architecture(prs):
    s = frame(prs, "3. Research Methodology — System Architecture", 6,
              "One local process serves the API and the interface. Replay mode feeds dataset rows gradually; it is not live capture.")
    sub(s, L, 1.5, 8, "NIDS prototype: upload-to-review workflow")
    box_row(s, 1.98, [
        ("CSV upload", "Flow records from UNSW-NB15 format files"),
        ("Validation", "Schema check by dataset adapter; no silent imputation"),
        ("Scoring", "Random forest score, frozen threshold, attack family"),
        ("Storage", "SQLite: analysis runs and alerts"),
        ("Review", "Dashboard, alert table with filters, alert details"),
    ])
    sub(s, L, 3.45, 8, "Technology selection and rationale")
    table(s, L, 3.9, [3.0, 8.51], [
        ["Python / scikit-learn", "Preprocessing pipelines, random forest and gradient boosting; models stored with joblib."],
        ["FastAPI / Uvicorn", "REST API for upload, analysis, runs, alerts and replay; typed request validation."],
        ["SQLite", "Local storage of analysis runs and alerts; no external service needed."],
        ["React / TypeScript / Vite", "Dashboard, alert table with filters and a details pane."],
        ["pytest / ruff", "75 automated tests (62 core, 13 API) and a linter."],
    ], 0.5, size=12.5, name="Technology table")


def slide_progress(prs):
    s = frame(prs, "4. Initial Implementation Progress", 7,
              "Screenshots are taken from our own prototype, using a 6,000-row sample of the UNSW-NB15 test file.")
    w = 5.6
    pics = [("screenshot-dashboard.png", "Dashboard: run summary, metrics against ground truth, confusion matrix"),
            ("screenshot-alerts.png", "Alerts table with the selected alert's details pane")]
    for i, (f, cap) in enumerate(pics):
        x = L + i * (w + 0.31)
        im = Image.open(ASSETS / f)
        h = w * im.height / im.width
        pic = s.shapes.add_picture(str(ASSETS / f), Inches(x), Inches(1.5), width=Inches(w))
        pic.name = f"Screenshot {i + 1}"
        pic.line.color.rgb = rgb(BORDER)
        pic.line.width = Pt(0.75)
        text(s, x, 1.5 + h + 0.07, w, 0.3, [cap], size=11.5, color=BODY, align=PP_ALIGN.CENTER, name=f"Caption {i + 1}")
    sub(s, L, 4.5, 8, "Implemented research pipeline and prototype")
    text(s, L, 4.95, R - L, 1.75, bullets([
        "CSV upload, validation and analysis; per-flow attack score, family and severity; dataset replay mode (not live capture).",
        "Metrics appear only when a file carries labels; model output and ground truth are displayed separately.",
        "The full UNSW-NB15 test file through the API reproduced the saved experiment: TN 35,547, FP 1,453, FN 4,667, TP 40,665.",
        "Experiment re-runs reproduced all 55 compared values of the article.",
    ], after=4), size=13.5, name="Progress text")
    text(s, L, 6.72, R - L, 0.25, [{"text": "Screenshots of the local web prototype (demonstration sample of the UNSW-NB15 test file).", "italic": True}],
         size=10, color=MUTED, name="Screenshot note")


def style_chart(chart, size=10):
    chart.font.size = Pt(size)
    chart.font.name = SERIF
    chart.font.color.rgb = rgb(BODY)


def slide_results(prs, bud, d_rec, b_rec):
    d, b = bud.loc["default_0.5"], bud.loc["validation_fpr_budget"]
    s = frame(prs, "4. Initial Implementation Progress — Results", 8,
              "Random forest on 42 predictors, UNSW-NB15 published test file (82,332 flows). The threshold was frozen on validation data.")
    sub(s, L, 1.5, 5.6, "Preliminary results")
    text(s, L, 1.95, 5.6, 3.3, [
        {"runs": [("The default threshold is not an alert budget.", {"bold": True, "color": TEAL_D})], "after": 2},
        {"text": f"At 0.5: recall {pct(d.attack_recall)}, but {pct(d.false_positive_rate)} of normal flows are flagged.", "after": 9},
        {"runs": [("A frozen budget trades recall for usability.", {"bold": True, "color": TEAL_D})], "after": 2},
        {"text": f"Threshold {b.threshold:.4f} chosen for ≤ 1% validation FPR: recall {pct(b.attack_recall)}, test FPR {pct(b.false_positive_rate, 2)}, "
                 f"precision {pct(b.attack_precision)}.", "after": 9},
        {"runs": [("Families are lost unevenly.", {"bold": True, "color": TEAL_D})], "after": 2},
        {"text": f"Fuzzers recall falls from {pct(d_rec['Fuzzers'])} to {pct(b_rec['Fuzzers'])}; other families keep at least "
                 f"{int(min(v for k, v in b_rec.items() if k != 'Fuzzers') * 100)}%.", "after": 0},
    ], size=15, name="Results text")
    sub(s, L, 5.15, 5.6, "Practical value")
    text(s, L, 5.6, 5.6, 1.2, ["Report the threshold, the alert budget and per-family recall together. Benchmark scores are not deployment accuracy."],
         size=15, name="Practical value text")

    fams = list(d_rec.index)
    cd = CategoryChartData()
    cd.categories = fams
    cd.add_series("Default threshold 0.5", [round(float(d_rec[f]) * 100, 1) for f in fams])
    cd.add_series("Frozen 1% budget", [round(float(b_rec[f]) * 100, 1) for f in fams])
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(6.55), Inches(1.45), Inches(5.9), Inches(2.75), cd)
    gf.name = "Chart family recall"
    ch = gf.chart
    style_chart(ch, 9)
    ch.has_legend, ch.legend.position, ch.legend.include_in_layout = True, XL_LEGEND_POSITION.BOTTOM, False
    ch.value_axis.maximum_scale, ch.value_axis.minimum_scale = 100, 0
    ch.value_axis.major_gridlines.format.line.color.rgb = rgb(RULE)
    ch.value_axis.format.line.fill.background()
    ch.value_axis.tick_labels.font.size = Pt(9)
    ch.category_axis.tick_labels.font.size = Pt(8)
    ch.plots[0].gap_width = 60
    for ser, col in zip(ch.plots[0].series, (NAVY, TEAL), strict=True):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(col)
    text(s, 6.55, 4.22, 5.9, 0.3, [{"text": "Figure 1. Recall per attack family (%), test file.", "italic": True}], size=10, color=MUTED,
         align=PP_ALIGN.CENTER, name="Figure 1 caption")

    cd2 = CategoryChartData()
    cd2.categories = ["Default 0.5", "Frozen budget"]
    for label, col in (("Recall", "attack_recall"), ("False-positive rate", "false_positive_rate"), ("Precision", "attack_precision")):
        cd2.add_series(label, [round(float(d[col]) * 100, 1), round(float(b[col]) * 100, 1)])
    gf2 = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(6.55), Inches(4.55), Inches(5.9), Inches(2.1), cd2)
    gf2.name = "Chart threshold effect"
    c2 = gf2.chart
    style_chart(c2, 9)
    c2.has_legend, c2.legend.position, c2.legend.include_in_layout = True, XL_LEGEND_POSITION.RIGHT, False
    c2.value_axis.maximum_scale, c2.value_axis.minimum_scale = 100, 0
    c2.value_axis.major_gridlines.format.line.color.rgb = rgb(RULE)
    c2.value_axis.format.line.fill.background()
    c2.value_axis.tick_labels.font.size = Pt(9)
    c2.plots[0].gap_width = 70
    c2.plots[0].has_data_labels = True
    dl = c2.plots[0].data_labels
    dl.font.size, dl.number_format, dl.number_format_is_linked, dl.position = Pt(8), "0.0", False, XL_LABEL_POSITION.OUTSIDE_END
    for ser, col in zip(c2.plots[0].series, (NAVY, "D98E04", TEAL), strict=True):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(col)
    text(s, 6.55, 6.68, 5.9, 0.28, [{"text": "Figure 2. Effect of the frozen threshold (%), test file.", "italic": True}], size=10, color=MUTED,
         align=PP_ALIGN.CENTER, name="Figure 2 caption")


def slide_expected(prs):
    s = frame(prs, "5. Expected Results and Cross-Dataset Hypotheses", 9,
              "Hypotheses are stated before the experiments; no target accuracy is claimed until they are run.")
    sub(s, L, 1.5, 8, "Proposed experimental workflow")
    box_row(s, 1.95, [
        ("Datasets", "UNSW-NB15 and CICIDS2017 with separate adapters"),
        ("Feature mapping", "Only semantically compatible features"),
        ("Models", "Logistic Regression, Random Forest, Hist. Gradient Boosting"),
        ("Evaluation", "Within each dataset and across datasets"),
        ("Web system", "Same model behind the CSV analysis interface"),
    ], h=1.1)
    sub(s, L, 3.35, 5.6, "Hypotheses to test")
    text(s, L, 3.8, 5.5, 2.4, [
        {"runs": [("H1. ", {"bold": True, "color": TEAL_D}), ("Scores obtained inside one dataset drop when the model is tested on the other, and the drop differs by attack family.", {})]},
        {"runs": [("H2. ", {"bold": True, "color": TEAL_D}), ("A threshold frozen for a 1% false-positive budget on one dataset does not keep that budget on the other.", {})]},
        {"runs": [("H3. ", {"bold": True, "color": TEAL_D}), ("Fuzzers stay the hardest family to recover under a fixed budget.", {})]},
    ], size=14, after=10, name="Hypotheses")
    sub(s, 6.8, 3.35, 5.6, "Evaluation and success criteria")
    text(s, 6.8, 3.8, 5.6, 2.5, bullets([
        "Macro-F1, precision, recall, false-positive rate and per-family recall.",
        "Train on A, test on B and the reverse; thresholds frozen on validation data only.",
        "Overlap and label audit for every dataset.",
        "Optional if time permits: Zeek flow records from a lab network.",
    ], after=7), size=14, name="Criteria")
    text(s, L, 6.3, R - L, 0.6, [{"runs": [("Expected outcome: ", {"bold": True, "color": TEAL_D}),
                                           ("a cross-dataset evaluation with documented limits and a prototype that uses the evaluated model. "
                                            "No target accuracy is claimed before validation.", {})]}], size=13, name="Expected outcome")


def slide_timeline(prs):
    s = frame(prs, "6. Project Timeline", 10, "Dates of the second pre-defense and the final defense are still to be confirmed.")
    text(s, L, 1.45, R - L, 0.3, ["Experiments, system development, thesis writing, and defense preparation"], size=13, color=TEAL_D, bold=True)
    months = ["Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    lab_w, x0 = 4.3, L + 4.3
    mw = (R - x0) / 7
    top, rh = 1.95, 0.5
    for i, m in enumerate(months):
        rect(s, x0 + i * mw, top, mw, 0.38, "D6E8EF", line=BORDER, name=f"Month {m}")
        text(s, x0 + i * mw, top + 0.05, mw, 0.3, [m], size=12, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    rows = [
        ("Requirements, sources and structure", 0, 1),
        ("UNSW-NB15 and CICIDS2017 preparation, feature mapping", 1, 2),
        ("Experiments and model comparison", 2, 3),
        ("FastAPI backend and React interface", 3, 4),
        ("CSV analysis and dataset replay", 4, 4),
        ("Optional: Zeek flow-record ingestion", 4, 5),
        ("Evaluation, thesis text, defense preparation", 5, 6),
    ]
    for r_i, (label, a, b) in enumerate(rows):
        y = top + 0.38 + r_i * rh
        rect(s, L, y, R - L, rh, TINT if r_i % 2 == 0 else WHITE, line=None, name=f"Row {r_i + 1}")
        text(s, L + 0.1, y, lab_w - 0.15, rh, [label], size=12, color=BODY, anchor=MSO_ANCHOR.MIDDLE)
        bar = rect(s, x0 + a * mw + 0.05, y + 0.12, (b - a + 1) * mw - 0.1, rh - 0.24, "9AD6E8" if "Optional" in label else TEAL,
                   shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"Bar {r_i + 1}")
        bar.adjustments[0] = 0.3
    my = top + 0.38 + len(rows) * rh + 0.12
    text(s, L + 0.1, my, lab_w - 0.2, 0.4, ["Milestones"], size=13, color=NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    for idx, label in ((0, "1st pre-\ndefense"), (5, "2nd pre-\ndefense*"), (6, "Final\ndefense*")):
        cx = x0 + idx * mw + mw / 2
        rect(s, cx - 0.11, my + 0.06, 0.22, 0.22, NAVY, shape=MSO_SHAPE.DIAMOND, name=f"Milestone {label.replace(chr(10), ' ')}")
        text(s, cx - 0.6, my + 0.36, 1.2, 0.45, label.split("\n"), size=11, color=NAVY, align=PP_ALIGN.CENTER, after=0)
    text(s, L, 6.72, 6, 0.25, [{"text": "* Dates to be confirmed.", "italic": True}], size=10, color=MUTED)


def slide_conclusion(prs, bud, d_rec, b_rec):
    d, b = bud.loc["default_0.5"], bud.loc["validation_fpr_budget"]
    s = frame(prs, "7. Conclusion", 11,
              "Results so far are on UNSW-NB15 only. The prototype is a local analysis tool, not a deployed IDS.")
    text(s, L, 1.45, R - L, 0.3, ["Current contribution, implemented progress, and the next stage of the diploma project"], size=13,
         color=TEAL_D, bold=True)
    rect(s, 6.24, 1.95, 0.012, 4.85, RULE, name="Column divider")
    sub(s, L, 1.95, 5.2, "Main conclusions")
    text(s, L, 2.4, 5.1, 4.4, bullets([
        f"The default threshold overstates usability: {pct(d.attack_recall)} recall comes with {pct(d.false_positive_rate)} false alarms.",
        f"A frozen 1% budget gives {pct(b.attack_recall)} recall at {pct(b.false_positive_rate, 2)} test FPR and {pct(b.attack_precision)} precision.",
        f"The cost is uneven: Fuzzers recall drops from {pct(d_rec['Fuzzers'])} to {pct(b_rec['Fuzzers'])}.",
        "The benchmark contains overlap and label conflicts, so scores need an audit, not only a leaderboard.",
    ], after=11), size=15, name="Conclusions")
    sub(s, 6.5, 1.95, 5.9, "Project status and next steps")
    text(s, 6.5, 2.4, 5.9, 4.4, bullets([
        "The prototype already supports CSV analysis, alerts with filters and details, dataset replay and 75 automated tests.",
        "Next: CICIDS2017 adapter, common-feature models and transfer experiments.",
        "Remaining diploma work: methodology, results and discussion chapters; optional Zeek ingestion; second pre-defense.",
        "Final practical value: an auditable analysis tool for analysts, not a deployed IDS; all results come from benchmark data.",
    ], after=11), size=15, name="Status")


REFS = [
    "[1] Khraisat, A., Gondal, I., Vamplew, P., & Kamruzzaman, J. (2019). Survey of intrusion detection systems: Techniques, datasets and challenges. Cybersecurity, 2(1), Article 20. https://doi.org/10.1186/s42400-019-0038-7",
    "[2] Yang, Z., Liu, X., Li, T., Wu, D., Wang, J., Zhao, Y., & Han, H. (2022). A systematic literature review of methods and datasets for anomaly-based network intrusion detection. Computers & Security, 116, Article 102675. https://doi.org/10.1016/j.cose.2022.102675",
    "[3] Goldschmidt, P., & Chudá, D. (2025). Network intrusion datasets: A survey, limitations, and recommendations. Computers & Security, 156, Article 104510. https://doi.org/10.1016/j.cose.2025.104510",
    "[4] Cantone, M., Marrocco, C., & Bria, A. (2024). Machine learning in network intrusion detection: A cross-dataset generalization study. IEEE Access, 12, 144489–144508. https://doi.org/10.1109/access.2024.3472907",
    "[5] Arp, D., Quiring, E., Pendlebury, F., Warnecke, A., Pierazzi, F., Wressnegger, C., Cavallaro, L., & Rieck, K. (2022). Dos and don'ts of machine learning in computer security. USENIX Security Symposium 22, 3971–3988. https://www.usenix.org/conference/usenixsecurity22/presentation/arp",
    "[6] Moustafa, N., & Slay, J. (2015). UNSW-NB15: a comprehensive data set for network intrusion detection systems. 2015 Military Communications and Information Systems Conference (MilCIS), 1–6. https://doi.org/10.1109/milcis.2015.7348942",
    "[7] Moustafa, N., & Slay, J. (2016). The evaluation of network anomaly detection systems: Statistical analysis of the UNSW-NB15 data set and the comparison with the KDD99 data set. Information Security Journal, 25(1–3), 18–31. https://doi.org/10.1080/19393555.2015.1125974",
    "[8] Al-Daweri, M. S., Zainol Ariffin, K. A., Abdullah, S., & Md. Senan, M. F. E. (2020). An analysis of the KDD99 and UNSW-NB15 datasets for the intrusion detection system. Symmetry, 12(10), Article 1666. https://doi.org/10.3390/sym12101666",
    "[9] Xie, J., Li, S., Zhang, Y., Sun, P., & Xu, H. (2022). Analysis and detection against network attacks in the overlapping phenomenon of behavior attribute. Computers & Security, 121, Article 102867. https://doi.org/10.1016/j.cose.2022.102867",
    "[10] Sarhan, M., Layeghy, S., Moustafa, N., & Portmann, M. (2021). NetFlow datasets for machine learning-based network intrusion detection systems. In Big data technologies and applications (pp. 117–135). Springer. https://doi.org/10.1007/978-3-030-72802-1_9",
    "[11] Sarhan, M., Layeghy, S., & Portmann, M. (2022). Towards a standard feature set for network intrusion detection system datasets. Mobile Networks and Applications, 27(1), 357–370. https://doi.org/10.1007/s11036-021-01843-0",
    "[12] Algarni, S. (2026). Supervised intrusion detection on UNSW-NB15: A comparative study of classical machine learning models. 2026 ISSATK, 1–5. https://doi.org/10.1109/issatk69667.2026.11566846",
    "[13] Alcinous, S., & Arabo, A. (2026). Behaviour-driven, explainable reconnaissance detection and the inflation of its metrics: A cross-dataset study on UNSW-NB15 and IoT-23 (Version 1) [Preprint; not peer-reviewed]. Preprints.org. https://doi.org/10.20944/preprints202610.1991.v1",
]


def slide_references(prs):
    s = frame(prs, "Reference", 12, "All sources were taken from the reference list of our article and checked against it.")
    half = 7
    for col, items, x in ((0, REFS[:half], L), (1, REFS[half:], 6.75)):
        text(s, x, 1.55, 5.55, 5.3, [{"text": t, "after": 8} for t in items], size=10, color=BODY, name=f"References column {col + 1}")


def main() -> None:
    bud, d_rec, b_rec = load_numbers()
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    title_slide(prs)
    slide_relevance(prs, bud)
    slide_literature(prs)
    slide_design(prs)
    slide_architecture(prs)
    slide_progress(prs)
    slide_results(prs, bud, d_rec, b_rec)
    slide_expected(prs)
    slide_timeline(prs)
    slide_conclusion(prs, bud, d_rec, b_rec)
    slide_references(prs)
    prs.core_properties.title = "Development and Evaluation of a Network Intrusion Detection System Using Machine Learning"
    prs.core_properties.author = "Abylay Tabayev, Nurali Kuzhagaliev"
    assert len(prs.slides) == TOTAL, len(prs.slides)
    prs.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
