"""Build Project18_Anti-Phishing_Firewall.pptx (16:9) with python-pptx.

Every diagram is drawn with native PowerPoint shapes and the URL-model chart is
a native chart, so the whole deck stays editable. Images come from assets/.
Run with the tools environment (not the project .venv):

    ..\\..\\..\\_workspace\\tools-venv\\Scripts\\python.exe build_presentation.py
"""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from lxml import etree

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
OUT = HERE / "Project18_Anti-Phishing_Firewall.pptx"

# ── Visual identity (same colors as the web application) ──
NAVY = RGBColor(0x13, 0x29, 0x4B)
NAVY_LIGHT = RGBColor(0xE8, 0xED, 0xF5)
PRIMARY = RGBColor(0x1A, 0x56, 0xDB)
DELIVER, DELIVER_BG = RGBColor(0x1E, 0x8E, 0x3E), RGBColor(0xE6, 0xF4, 0xEA)
QUAR, QUAR_BG = RGBColor(0xE3, 0x74, 0x00), RGBColor(0xFE, 0xF3, 0xE2)
BLOCK, BLOCK_BG = RGBColor(0xD9, 0x30, 0x25), RGBColor(0xFC, 0xE8, 0xE6)
TEXT = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x6B, 0x72, 0x80)
BORDER = RGBColor(0xD1, 0xD5, 0xDB)
LIGHT = RGBColor(0xF4, 0xF6, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Segoe UI"
FONT_BOLD = "Segoe UI Semibold"
MONO = "Consolas"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
SLIDE_W = 13.333


# ══════════════════════════════════════════════════════════════════════════
# Helpers
# ══════════════════════════════════════════════════════════════════════════
def _style_run(run, size, color, bold=False, font=None, italic=False):
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = font or (FONT_BOLD if bold else FONT)


def text(slide, x, y, w, h, content, size=20, color=TEXT, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, font=None, spacing=1.0, italic=False):
    """Text box. content: str, or list of paragraphs; a paragraph is a str or a list of
    (text, {size, color, bold, font, italic}) runs."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    paragraphs = content if isinstance(content, list) else [content]
    for i, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        runs = para if isinstance(para, list) else [(para, {})]
        for t, st in runs:
            r = p.add_run()
            r.text = t
            _style_run(r, st.get("size", size), st.get("color", color), st.get("bold", bold),
                       st.get("font", font), st.get("italic", italic))
    return box


def box(slide, x, y, w, h, fill=WHITE, line=BORDER, line_w=1.25, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        content=None, size=18, color=TEXT, bold=False, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE,
        font=None, radius=0.08, dash=False):
    """Filled shape with optional text (same content format as text())."""
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.shadow.inherit = False
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
        if dash:
            s.line.dash_style = 4  # dash
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.1)
    tf.margin_top = tf.margin_bottom = Inches(0.05)
    if content is not None:
        paragraphs = content if isinstance(content, list) else [content]
        for i, para in enumerate(paragraphs):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            runs = para if isinstance(para, list) else [(para, {})]
            for t, st in runs:
                r = p.add_run()
                r.text = t
                _style_run(r, st.get("size", size), st.get("color", color), st.get("bold", bold),
                           st.get("font", font), st.get("italic", False))
    return s


def arrow(slide, x1, y1, x2, y2, color=NAVY, width=2.0):
    """Straight connector with an arrowhead at the end."""
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"))
    tail.set("type", "triangle")
    tail.set("w", "med")
    tail.set("len", "med")
    return c


def picture(slide, path, x, y, w, h, align="center"):
    """Insert an image fitted inside the box (aspect ratio kept)."""
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px = x + (w - pw) / 2 if align == "center" else x
    py = y + (h - ph) / 2
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))
    pic.line.color.rgb = BORDER
    pic.line.width = Pt(0.75)
    return pic


def kpi(slide, x, y, w, h, value, label, color, bg):
    """Card with a big number on top and a label below (left color border)."""
    box(slide, x, y, w, h, fill=bg, line=None)
    box(slide, x, y, 0.09, h, fill=color, line=None, shape=MSO_SHAPE.RECTANGLE)
    text(slide, x + 0.25, y + 0.12, w - 0.35, h * 0.5, value, size=34, color=color, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(slide, x + 0.25, y + h * 0.52, w - 0.35, h * 0.44, label, size=18, color=TEXT, anchor=MSO_ANCHOR.TOP)


def content_slide(title, notes, number):
    """White slide with the navy title bar, footer and slide number."""
    s = prs.slides.add_slide(BLANK)
    box(s, 0, 0, SLIDE_W, 1.0, fill=NAVY, line=None, shape=MSO_SHAPE.RECTANGLE)
    box(s, 0, 1.0, SLIDE_W, 0.06, fill=PRIMARY, line=None, shape=MSO_SHAPE.RECTANGLE)
    text(s, 0.55, 0.12, 11.6, 0.78, title, size=30, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 0.55, 7.04, 6, 0.35, "Data Mining — Project 18", size=12, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 11.8, 7.04, 1.0, 0.35, str(number), size=12, color=MUTED, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = notes
    return s


NOTES = {}   # slide number -> (title, minutes, notes); also written to speaker-script.md


def add(number, title, minutes, notes):
    NOTES[number] = (title, minutes, notes)
    return content_slide(title, notes, number)


# ══════════════════════════════════════════════════════════════════════════
# 1. Title
# ══════════════════════════════════════════════════════════════════════════
n1 = ("Good morning. We are Sifi Ahmed Chafie and Badachi Sohaib, and we present Project 18, the Multi-Vector "
      "Anti-Phishing Firewall. The idea is simple: every incoming email is checked by several independent detectors, "
      "and the firewall decides to deliver it, put it in quarantine, or block it. These three colors, green, orange "
      "and red, will follow us through the whole presentation. At the end we will show the system working live.")
NOTES[1] = ("Title", 0.5, n1)
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, SLIDE_W, 7.5, fill=NAVY, line=None, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.9, 0.8, 11.5, 0.5, "Data Mining  ·  4th-year engineering  ·  Project 18", size=18, color=RGBColor(0xCB, 0xD5, 0xE1))
box(s, 0.9, 1.55, 1.6, 0.07, fill=PRIMARY, line=None, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.9, 1.8, 11.5, 1.2, "Multi-Vector Anti-Phishing Firewall", size=48, color=WHITE, bold=True)
text(s, 0.9, 2.95, 11.5, 0.7, "Real-time detection of social-engineering emails", size=26, color=RGBColor(0xCB, 0xD5, 0xE1))
for i, (label, col) in enumerate([("DELIVER", DELIVER), ("QUARANTINE", QUAR), ("BLOCK", BLOCK)]):
    box(s, 0.9 + i * 2.55, 4.0, 2.3, 0.62, fill=col, line=None, content=label, size=18, color=WHITE, bold=True)
text(s, 0.9, 5.45, 11.5, 0.55, "Sifi Ahmed Chafie   ·   Badachi Sohaib", size=24, color=WHITE, bold=True)
text(s, 0.9, 6.05, 11.5, 0.45, "Academic year 2026–2027", size=18, color=RGBColor(0xCB, 0xD5, 0xE1))
s.notes_slide.notes_text_frame.text = n1

# ══════════════════════════════════════════════════════════════════════════
# 2. The problem
# ══════════════════════════════════════════════════════════════════════════
s = add(2, "Phishing attacks people, not machines", 1.0,
        "Phishing is social engineering: instead of breaking a system, the attacker manipulates a person. Look at this "
        "email: it imitates PayPal, threatens to close the account within 24 hours, and pushes the reader to click a link "
        "and type a password. It uses three levers: urgency, fear, and trust in a known brand. Antivirus software does not "
        "see this, because there is no virus: the danger is the message itself. But the email gives us three independent "
        "clues: the headers, the body and the links. That is the starting point of our project.")
box(s, 0.6, 1.5, 6.6, 4.9, fill=WHITE, line=BORDER)
text(s, 0.95, 1.75, 6.0, 1.1, [
    [("From  ", {"color": MUTED}), ("PayPal Security <security@paypa1-login.com>", {})],
    [("Subject  ", {"color": MUTED}), ("Urgent: your account will be suspended", {"bold": True})],
], size=18)
box(s, 0.95, 2.95, 5.9, 0.03, fill=BORDER, line=None, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.95, 3.15, 5.9, 3.0, [
    "Your account will be suspended within 24 hours unless you verify your identity immediately.",
    "",
    [("http://paypa1-login.com/verify", {"color": PRIMARY, "font": MONO})],
], size=20)
for i, (head, sub) in enumerate([("Urgency", "act within 24 hours"), ("Fear", "account closure"), ("Trust", "imitates a known brand")]):
    y = 1.5 + i * 1.32
    box(s, 7.75, y, 5.0, 1.1, fill=NAVY_LIGHT, line=None,
        content=[[(head, {"bold": True, "size": 24, "color": NAVY})], [(sub, {"size": 18, "color": TEXT})]])
text(s, 7.75, 5.45, 5.0, 1.0, ["One email, three clues:", [("headers · body · links", {"bold": True, "color": NAVY})]],
     size=20, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)

# ══════════════════════════════════════════════════════════════════════════
# 3. Objective
# ══════════════════════════════════════════════════════════════════════════
s = add(3, "Project 18 — the objective", 0.75,
        "The course brief gives us one objective: analyse incoming emails in real time to block social-engineering attempts. "
        "It also fixes the techniques: Naive Bayes for the headers and metadata, a Transformer for urgency and manipulative "
        "language in the body, and Logistic Regression for automatic quarantine. The brief asks for a multi-agent architecture, "
        "and three deliverables: a technical report, documented source code and a demonstration. Everything you will see today "
        "follows this brief.")
box(s, 0.6, 1.45, 12.1, 1.75, fill=NAVY_LIGHT, line=None,
    content="“Analyse incoming emails in real time to block social-engineering attempts.”", size=30, color=NAVY, bold=True)
cards = [("Naive Bayes", "headers & metadata"), ("Transformer", "urgency & manipulation in the body"),
         ("Logistic Regression", "automatic quarantine")]
for i, (head, sub) in enumerate(cards):
    x = 0.6 + i * 4.1
    box(s, x, 3.6, 3.9, 2.0, fill=WHITE, line=BORDER,
        content=[[(head, {"bold": True, "size": 24, "color": NAVY})], [(sub, {"size": 18})]])
text(s, 0.6, 6.0, 12.1, 0.6, "Deliverables: technical report  ·  documented source code  ·  demonstration",
     size=20, color=MUTED, align=PP_ALIGN.CENTER)

# ══════════════════════════════════════════════════════════════════════════
# 4. Architecture
# ══════════════════════════════════════════════════════════════════════════
s = add(4, "Our solution: a multi-agent firewall", 1.25,
        "Here is the whole system in one picture. The incoming email is given to three detection agents at the same time. "
        "The first reads the headers and metadata with Naive Bayes, the second reads the body with DistilBERT, and the third "
        "scores the links. Each agent returns one probability. The decision agent, a Logistic Regression, fuses the three "
        "probabilities and applies two thresholds: below 0.12 the email is delivered, above 0.92 it is blocked, and in between "
        "it goes to quarantine for a human to review.")
box(s, 4.67, 1.35, 4.0, 0.85, fill=WHITE, line=NAVY, dash=True,
    content=[[("Incoming email", {"bold": True})], [("sender · subject · body", {"size": 16, "color": MUTED})]], size=20)
agents = [("Headers & metadata", "Multinomial Naive Bayes", "nb_score"),
          ("Body", "fine-tuned DistilBERT", "bert_score"),
          ("Links", "Complement NB on URLs", "url_score")]
ax = [0.6, 4.67, 8.73]
for x, (head, sub, out) in zip(ax, agents):
    box(s, x, 2.85, 4.0, 1.15, fill=WHITE, line=NAVY, line_w=1.75,
        content=[[(head + " agent", {"bold": True, "size": 20, "color": NAVY})], [(sub, {"size": 16})]])
    arrow(s, 6.67, 2.2, x + 2.0, 2.85)
    text(s, x + 0.5, 4.02, 3.0, 0.4, out, size=16, color=MUTED, font=MONO, align=PP_ALIGN.CENTER)
    arrow(s, x + 2.0, 4.42, 6.67, 4.75)   # starts below the score label so the line never crosses it
box(s, 3.67, 4.75, 6.0, 0.95, fill=NAVY, line=None,
    content=[[("Decision agent", {"bold": True, "size": 20, "color": WHITE})],
             [("Logistic Regression on log-odds + policy", {"size": 16, "color": RGBColor(0xCB, 0xD5, 0xE1)})]])
acts = [("Deliver", "p < 0.12", DELIVER, DELIVER_BG), ("Quarantine", "0.12 – 0.92", QUAR, QUAR_BG), ("Block", "p ≥ 0.92", BLOCK, BLOCK_BG)]
for x, (head, rule, col, bg) in zip([1.27, 5.0, 8.73], acts):
    box(s, x, 6.15, 3.33, 0.78, fill=bg, line=col, line_w=1.75,
        content=[[(head + "   ", {"bold": True, "color": col, "size": 20}), (rule, {"size": 16, "color": col})]])
    arrow(s, 6.67, 5.7, x + 1.67, 6.15)

# ══════════════════════════════════════════════════════════════════════════
# 5. The data
# ══════════════════════════════════════════════════════════════════════════
s = add(5, "The data in numbers", 0.75,
        "We used the two datasets of the brief, both from Kaggle. The Phishing Email Dataset gathers six public email corpora, "
        "82,486 emails in total, almost balanced between malicious and legitimate. The webpages dataset has 1.56 million pages, "
        "and only 2.3 percent are malicious, so it is very imbalanced. One important detail: in the email dataset, label 1 means "
        "malicious email, which includes spam as well as phishing.")
for i, (big, unit, lines, col) in enumerate([
        ("82,486", "emails", ["6 public corpora", "52% malicious · 48% legitimate"], NAVY),
        ("1.56 M", "web pages", ["2.3% malicious", "official train / test split"], PRIMARY)]):
    x = 0.6 + i * 6.2
    box(s, x, 1.5, 5.9, 4.1, fill=LIGHT, line=None, shape=MSO_SHAPE.RECTANGLE)
    box(s, x, 1.5, 5.9, 0.12, fill=col, line=None, shape=MSO_SHAPE.RECTANGLE)
    text(s, x + 0.4, 1.9, 5.1, 1.3, [[(big, {"size": 60, "bold": True, "color": col}), ("  " + unit, {"size": 26, "color": TEXT})]])
    text(s, x + 0.4, 3.45, 5.1, 1.9, lines, size=22, spacing=1.2)
text(s, 0.6, 5.95, 12.1, 0.6, [[("Label 1 = ", {}), ("malicious email (phishing + spam)", {"bold": True, "color": NAVY})]],
     size=22, align=PP_ALIGN.CENTER)

# ══════════════════════════════════════════════════════════════════════════
# 6. EDA findings
# ══════════════════════════════════════════════════════════════════════════
s = add(6, "What the data revealed", 1.25,
        "The exploration changed our design. First, two corpora, Enron and Ling, have no headers at all: forty percent of the "
        "emails have no sender, so the metadata model must handle 'unknown'. Second, two corpora contain only phishing, so a "
        "model could learn the style of a corpus instead of phishing: we evaluate every model per source. Third, we found corpus "
        "artifacts like 'enron', 'ect' and 'hou', which we remove. Finally, the chart shows that urgency words like 'urgent' or "
        "'click' are more frequent in phishing, but each one appears in few emails: keywords alone are weak, which motivates a "
        "Transformer.")
findings = [("Headers missing", "in 2 of 6 corpora (40% of emails)"),
            ("Source bias", "2 corpora are 100% phishing"),
            ("Corpus artifacts", "enron · ect · hou → removed"),
            ("Urgency words", "more frequent, but weak alone")]
for i, (head, sub) in enumerate(findings):
    y = 1.45 + i * 1.33
    box(s, 0.6, y, 0.55, 0.55, fill=NAVY, line=None, shape=MSO_SHAPE.OVAL, content=str(i + 1), size=18, color=WHITE, bold=True)
    text(s, 1.35, y - 0.08, 4.9, 1.2, [[(head, {"bold": True, "size": 22, "color": NAVY})], [(sub, {"size": 19})]])
picture(s, ASSETS / "urgency_terms.png", 6.5, 1.35, 6.3, 5.5)

# ══════════════════════════════════════════════════════════════════════════
# 7. Preprocessing + split
# ══════════════════════════════════════════════════════════════════════════
s = add(7, "Preprocessing and the A/B/C split", 1.0,
        "Before training, we clean the body: links become the token 'urltoken', addresses become 'emailtoken', and Enron "
        "artifacts are removed. The date is excluded, because each corpus covers a different period and the date would reveal "
        "the source. Then we split the emails once, stratified by source and label. Split A, sixty percent, trains the base "
        "models. Split B trains the fusion and chooses the thresholds. Split C is the final exam: it is never used before the "
        "final evaluation, so there is no leakage.")
chips = ["Links → urltoken", "Addresses → emailtoken", "Enron artifacts removed", "Date excluded (leakage)"]
for i, c in enumerate(chips):
    box(s, 0.6 + i * 3.08, 1.5, 2.9, 0.95, fill=NAVY_LIGHT, line=None, content=c, size=18, color=NAVY, bold=True)
segs = [(0.6, 7.26, NAVY, "A — 60%", "49,491 emails", "train Naive Bayes and DistilBERT"),
        (7.86, 2.42, PRIMARY, "B — 20%", "16,497", "train the fusion · choose thresholds"),
        (10.28, 2.42, QUAR, "C — 20%", "16,498", "final test, never used before")]
for x, w, col, head, n, role in segs:
    box(s, x, 3.3, w, 1.35, fill=col, line=None, shape=MSO_SHAPE.RECTANGLE,
        content=[[(head, {"bold": True, "size": 24, "color": WHITE})], [(n, {"size": 18, "color": WHITE})]])
    text(s, x, 4.8, w, 1.0, role, size=18, align=PP_ALIGN.CENTER)
text(s, 0.6, 6.05, 12.1, 0.6, "Stratified by source and label  ·  each split has a single role", size=20, color=MUTED,
     align=PP_ALIGN.CENTER)

# ══════════════════════════════════════════════════════════════════════════
# 8. Agent 1
# ══════════════════════════════════════════════════════════════════════════
s = add(8, "Agent 1 — Naive Bayes on headers & metadata", 1.0,
        "The first agent turns the headers into a short text: the subject, plus tokens for the sender domain, the top-level "
        "domain, whether a sender exists, and how many links the email has. A Multinomial Naive Bayes learns which tokens are "
        "typical of phishing. It is fast and reaches an F1 of 0.955 on the test split, with 765 errors. But it depends on the "
        "headers: on Ling, which has no headers, it finds only 71 percent of the phishing emails. One vector is not enough.")
text(s, 0.6, 1.4, 6.6, 0.5, "Headers become a short document:", size=20, color=MUTED)
box(s, 0.6, 1.95, 6.6, 2.35, fill=LIGHT, line=BORDER, align=PP_ALIGN.LEFT,
    content=[[("verify your account", {"bold": True})], [("senderdomain_paypa1_secure_com", {})], [("sendertld_com", {})],
             [("hassender_yes  urlcount_few", {})]], size=18, font=MONO, color=NAVY)
text(s, 0.6, 4.55, 6.6, 1.6, [[("Multinomial Naive Bayes", {"bold": True, "color": NAVY})],
                              "unigrams + bigrams, α tuned by 5-fold cross-validation"], size=20)
kpi(s, 7.75, 1.45, 5.0, 1.55, "0.955", "F1 on split C", NAVY, NAVY_LIGHT)
kpi(s, 7.75, 3.2, 5.0, 1.55, "765", "errors on 16,498 emails", NAVY, NAVY_LIGHT)
kpi(s, 7.75, 4.95, 5.0, 1.55, "71.4%", "phishing recall on Ling (no headers)", BLOCK, BLOCK_BG)

# ══════════════════════════════════════════════════════════════════════════
# 9. Agent 2
# ══════════════════════════════════════════════════════════════════════════
s = add(9, "Agent 2 — DistilBERT reads the body in context", 1.25,
        "The second agent reads the body with DistilBERT, a smaller and faster version of BERT obtained by knowledge "
        "distillation. Thanks to attention, it reads each word in context: 'verify your account immediately' and 'I will verify "
        "the figures tomorrow' share a word but not a meaning. We fine-tuned it for two epochs on 47,016 emails, on a free Tesla "
        "T4 GPU on Kaggle, in about 21 minutes. It is by far the strongest single vector: F1 0.993 and only 114 errors, and it "
        "raises Ling from 71 to 94.5 percent.")
box(s, 0.6, 1.45, 7.6, 0.95, fill=BLOCK_BG, line=None, align=PP_ALIGN.LEFT,
    content=[[("“Please verify your account immediately”", {"bold": True, "color": BLOCK}), ("   → phishing", {"color": BLOCK})]], size=20)
box(s, 0.6, 2.55, 7.6, 0.95, fill=DELIVER_BG, line=None, align=PP_ALIGN.LEFT,
    content=[[("“I will verify the figures tomorrow”", {"bold": True, "color": DELIVER}), ("   → legitimate", {"color": DELIVER})]], size=20)
for i, c in enumerate(["2 epochs", "47,016 emails", "Tesla T4 · 20.6 min", "512 tokens"]):
    box(s, 0.6 + i * 1.94, 3.85, 1.8, 1.0, fill=NAVY_LIGHT, line=None, content=c, size=18, color=NAVY, bold=True)
text(s, 0.6, 5.15, 7.6, 1.3, [[("fine-tuned ", {}), ("distilbert-base-uncased", {"font": MONO, "color": NAVY}),
                              (" · reads words in context with attention", {})]], size=20)
kpi(s, 8.75, 1.45, 4.0, 1.55, "0.993", "F1 on split C", NAVY, NAVY_LIGHT)
kpi(s, 8.75, 3.2, 4.0, 1.55, "114", "errors", NAVY, NAVY_LIGHT)
kpi(s, 8.75, 4.95, 4.0, 1.55, "94.5%", "phishing recall on Ling", DELIVER, DELIVER_BG)

# ══════════════════════════════════════════════════════════════════════════
# 10. Agent 3 - native chart
# ══════════════════════════════════════════════════════════════════════════
s = add(10, "Agent 3 — URL model and the cost of real time", 1.0,
        "The third agent scores links. When an email arrives we only have the URL text: we cannot visit every page. So Model A "
        "uses character n-grams of the URL with Complement Naive Bayes. As a reference, Model B uses all page features, like "
        "obfuscated JavaScript and HTTPS, but needs to visit the page. The chart shows the gap: ROC-AUC 0.943 against 0.999, "
        "and PR-AUC 0.634 against 0.988. That gap is the cost of real time. And on email links, Model A transfers poorly, "
        "because web pages and email links are different populations.")
cd = CategoryChartData()
cd.categories = ["ROC-AUC", "PR-AUC"]
cd.add_series("Model A — URL text (real time)", (0.9426, 0.6343))
cd.add_series("Model B — all page features (offline)", (0.9992, 0.9877))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.35), Inches(7.2), Inches(5.5), cd)
ch = gf.chart
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.BOTTOM
ch.legend.include_in_layout = False
ch.legend.font.size = Pt(16)
ch.legend.font.name = FONT
ch.value_axis.maximum_scale = 1.15          # head room so the labels above the bars are never clipped
ch.value_axis.minimum_scale = 0.0
ch.value_axis.has_major_gridlines = False
ch.value_axis.visible = False               # values are written on the bars instead
ch.category_axis.tick_labels.font.size = Pt(20)
ch.category_axis.tick_labels.font.name = FONT
plot = ch.plots[0]
plot.gap_width = 60
plot.overlap = -8
values = {0: ("0.943", "0.634"), 1: ("0.999", "0.988")}
for k, (ser, col) in enumerate(zip(plot.series, [QUAR, NAVY])):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = col
    for idx, label in enumerate(values[k]):
        # Custom text labels: always written with a decimal point, whatever the Windows region settings
        dl = ser.points[idx].data_label
        dl.position = XL_LABEL_POSITION.OUTSIDE_END
        tf = dl.text_frame
        tf.text = label
        _style_run(tf.paragraphs[0].runs[0], 20, col, bold=True)
box(s, 8.3, 1.45, 4.45, 1.55, fill=QUAR_BG, line=None, align=PP_ALIGN.LEFT,
    content=[[("Model A", {"bold": True, "color": QUAR, "size": 22})], [("URL text only · used by the firewall", {})]], size=18)
box(s, 8.3, 3.15, 4.45, 1.55, fill=NAVY_LIGHT, line=None, align=PP_ALIGN.LEFT,
    content=[[("Model B", {"bold": True, "color": NAVY, "size": 22})], [("visits the page · offline only", {})]], size=18)
box(s, 8.3, 4.85, 4.45, 1.75, fill=LIGHT, line=BORDER, align=PP_ALIGN.LEFT,
    content=[[("On email links", {"bold": True, "color": NAVY, "size": 20})],
             [("mean score 0.061 (phishing) vs 0.025 → weak transfer", {})]], size=18)

# ══════════════════════════════════════════════════════════════════════════
# 11. Fusion
# ══════════════════════════════════════════════════════════════════════════
s = add(11, "Decision agent — Logistic Regression fusion", 1.0,
        "The decision agent combines the three scores. Probabilities like 0.99999 are squashed against 1, so we convert each "
        "one to log-odds, which is the natural scale for Logistic Regression. The URL feature is set to zero when there is no "
        "link, and we add a has-link indicator. The model is trained on split B, on scores the base models never saw during "
        "training. The learned weights tell a clear story: it trusts DistilBERT most, then Naive Bayes, and almost ignores the "
        "weak URL vector. Nobody told it that: it learned it from the data.")
text(s, 0.6, 1.4, 5.6, 0.5, "4 features, trained on split B:", size=20, color=MUTED)
feats = [("nb_logit", "log-odds of nb_score"), ("bert_logit", "log-odds of bert_score"),
         ("url_logit", "log-odds, 0 if no link"), ("has_url", "1 if there is a link")]
for i, (f, d) in enumerate(feats):
    y = 1.95 + i * 1.0
    box(s, 0.6, y, 5.6, 0.85, fill=LIGHT, line=None, align=PP_ALIGN.LEFT,
        content=[[(f + "  ", {"font": MONO, "bold": True, "color": NAVY}), (d, {"size": 18})]], size=18)
picture(s, ASSETS / "fusion_weights.png", 6.6, 1.4, 6.2, 3.6)
box(s, 6.6, 5.3, 6.2, 1.35, fill=NAVY, line=None,
    content=[[("DistilBERT +4.76  ·  Naive Bayes +2.67", {"bold": True, "color": WHITE, "size": 20})],
             [("URL +0.13 → almost ignored", {"color": RGBColor(0xCB, 0xD5, 0xE1), "size": 18})]])
text(s, 0.6, 6.05, 5.6, 0.6, "Logistic Regression · C chosen by 5-fold CV", size=18, color=MUTED)

# ══════════════════════════════════════════════════════════════════════════
# 12. Decision policy
# ══════════════════════════════════════════════════════════════════════════
s = add(12, "Decision policy — two thresholds", 1.25,
        "The fused probability goes on this scale. We chose the two thresholds on split B, with out-of-fold scores, and never "
        "looked at C. The high threshold, 0.92, is the lowest value where at least 99.8 percent of blocked emails are really "
        "phishing. The low threshold, 0.12, keeps missed attacks under 0.3 percent. On the test split: 98.65 percent of phishing "
        "is blocked, only 17 attacks reach the inbox, only 17 legitimate emails are blocked, and just 1.24 percent of the traffic "
        "needs a human. With a single 0.5 threshold we would miss 36 attacks and wrongly reject 54 legitimate emails.")
x0, wbar = 0.9, 11.5
zones = [(0.0, 0.12, DELIVER, "Deliver"), (0.12, 0.92, QUAR, "Quarantine"), (0.92, 1.0, BLOCK, "Block")]
for a, b, col, label in zones:
    box(s, x0 + a * wbar, 1.75, (b - a) * wbar, 0.75, fill=col, line=None, shape=MSO_SHAPE.RECTANGLE,
        content=label if (b - a) > 0.1 else "", size=20, color=WHITE, bold=True)
text(s, x0 + 0.92 * wbar - 0.2, 1.3, 1.6, 0.42, "Block", size=18, color=BLOCK, bold=True)
for t in (0.12, 0.92):
    box(s, x0 + t * wbar - 0.025, 1.6, 0.05, 1.05, fill=TEXT, line=None, shape=MSO_SHAPE.RECTANGLE)
    text(s, x0 + t * wbar - 0.9, 2.7, 1.8, 0.45, f"{'t_low' if t < 0.5 else 't_high'} = {t:.2f}", size=18, bold=True,
         align=PP_ALIGN.CENTER)
text(s, x0 - 0.3, 2.7, 0.8, 0.4, "0", size=16, color=MUTED, align=PP_ALIGN.CENTER)
text(s, x0 + wbar - 0.4, 2.7, 0.8, 0.4, "1", size=16, color=MUTED, align=PP_ALIGN.CENTER)
cards = [("98.65%", "of phishing blocked", BLOCK, BLOCK_BG), ("17", "attacks delivered (0.20%)", DELIVER, DELIVER_BG),
         ("17", "legitimate blocked (0.21%)", BLOCK, BLOCK_BG), ("1.24%", "of traffic to quarantine", QUAR, QUAR_BG)]
for i, (v, l, col, bg) in enumerate(cards):
    kpi(s, 0.6 + i * 3.08, 3.55, 2.9, 1.75, v, l, col, bg)
text(s, 0.6, 5.65, 12.1, 0.9, [[("vs a single 0.5 threshold:  ", {"color": MUTED}),
                               ("missed attacks 36 → 17  ·  wrongly rejected 54 → 17", {"bold": True, "color": NAVY})]],
     size=20, align=PP_ALIGN.CENTER)

# ══════════════════════════════════════════════════════════════════════════
# 13. Results
# ══════════════════════════════════════════════════════════════════════════
s = add(13, "Results on 16,498 unseen emails", 1.25,
        "Here is the final exam, on split C. Each vector alone, then the fusion. The URL model alone is weak, because emails "
        "without links get a score of zero. Naive Bayes makes 765 errors, DistilBERT 114, and the fusion only 90: 21 percent "
        "fewer than our best single model. The ROC curves on the right confirm it. The fusion also fixes the source bias: on "
        "Ling, the phishing recall goes from 71.4 percent with Naive Bayes to 94.5 with DistilBERT and 97.8 after fusion.")
rows = [("Model", "F1", "ROC-AUC", "Errors"),
        ("URL model (links)", "0.052", "0.549", "8,403"),
        ("Naive Bayes (metadata)", "0.955", "0.992", "765"),
        ("DistilBERT (body)", "0.993", "0.9995", "114"),
        ("Fusion — LogReg", "0.995", "0.9996", "90")]
tbl = s.shapes.add_table(len(rows), 4, Inches(0.6), Inches(1.45), Inches(6.9), Inches(3.6)).table
widths = [3.15, 1.0, 1.55, 1.2]
for j, w in enumerate(widths):
    tbl.columns[j].width = Inches(w)
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        cell = tbl.cell(i, j)
        cell.text = val
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
        r = p.runs[0]
        header, fusion = i == 0, i == len(rows) - 1
        _style_run(r, 18, WHITE if header else (NAVY if fusion else TEXT), bold=header or fusion)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY if header else (NAVY_LIGHT if fusion else (WHITE if i % 2 else LIGHT))
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Inches(0.12)
picture(s, ASSETS / "roc_curves.png", 7.85, 1.35, 4.95, 4.3)
box(s, 0.6, 5.55, 6.9, 1.1, fill=DELIVER_BG, line=None,
    content=[[("Ling phishing recall:  ", {"color": TEXT}), ("71.4% → 94.5% → 97.8%", {"bold": True, "color": DELIVER})]], size=20)
text(s, 7.85, 5.8, 4.95, 0.8, [[("Fusion: ", {}), ("21% fewer errors", {"bold": True, "color": NAVY}),
                               (" than DistilBERT alone", {})]], size=20, align=PP_ALIGN.CENTER)

# ══════════════════════════════════════════════════════════════════════════
# 14. Error analysis
# ══════════════════════════════════════════════════════════════════════════
s = add(14, "Error analysis — what slips through", 1.0,
        "We looked at every mistake on the test split. The 17 attacks that reached the inbox are mostly polite commercial "
        "messages: a hotel advertisement, a virtual conference, an MBA seminar. There is no urgency and no threat, so all three "
        "vectors were fooled together. They are spam more than social engineering. On the other side, many of the 17 blocked "
        "legitimate emails look exactly like spam, for example 'Double Your Sales'. These are probably labelling errors in the "
        "dataset rather than errors of the firewall.")
cols = [("17 attacks delivered (missed)", DELIVER, DELIVER_BG,
         ["“chicago meeting site”", "“virtual conference and technology showcase”", "“the professional mba seminar”"],
         "Polite commercial spam · no urgency"),
        ("17 legitimate blocked", BLOCK, BLOCK_BG,
         ["“Double Your Sales - Get 100 Free Sales Leads”", "“Over 250 Items On Sale…”", "“Don't be Chicken - Try Office Live…”"],
         "Look like spam → probable label noise")]
for i, (head, col, bg, items, concl) in enumerate(cols):
    x = 0.6 + i * 6.2
    box(s, x, 1.45, 5.9, 0.85, fill=col, line=None, content=head, size=24, color=WHITE, bold=True)
    box(s, x, 2.3, 5.9, 3.1, fill=bg, line=None, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE,
        content=[[(t, {"italic": True})] for t in items], size=19)
    text(s, x, 5.6, 5.9, 0.9, concl, size=21, bold=True, color=col, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)

# ══════════════════════════════════════════════════════════════════════════
# 15. Web application
# ══════════════════════════════════════════════════════════════════════════
s = add(15, "The web application", 1.0,
        "Everything is packaged in a Flask web application with three pages. On the Analyze page, you paste an email and see "
        "the verdict, the three agent scores, the policy scale and the reasons. The Live inbox replays forty unseen emails: each "
        "one is analysed live and lands in the right folder. The Performance page shows the results and the figures. Now let us "
        "show it live.")
picture(s, ASSETS / "app-analyze.png", 0.6, 1.4, 6.0, 4.4)
picture(s, ASSETS / "app-inbox.png", 6.75, 1.4, 6.0, 4.4)
text(s, 0.6, 5.85, 6.0, 0.45, "Analyze: verdict, scores, reasons", size=18, color=MUTED, align=PP_ALIGN.CENTER)
text(s, 6.75, 5.85, 6.0, 0.45, "Live inbox: 40 emails analysed live", size=18, color=MUTED, align=PP_ALIGN.CENTER)
box(s, 4.67, 6.3, 4.0, 0.62, fill=BLOCK, line=None, content="▶  LIVE DEMO", size=20, color=WHITE, bold=True)

# ══════════════════════════════════════════════════════════════════════════
# 16. Engineering quality
# ══════════════════════════════════════════════════════════════════════════
s = add(16, "Engineering quality", 0.75,
        "We wanted the demo to be trustworthy, not just pretty. A parity test runs our local engine on the forty demo emails "
        "and compares it with the Kaggle scores: forty out of forty identical decisions, with a maximum difference of 0.00063. "
        "It analyses one email in about 285 milliseconds on a laptop CPU. The API validates every input and the interface "
        "escapes all email text, so a malicious email cannot inject code into the page. Finally, the code, the four notebooks "
        "and the documentation are organised in a version-controlled repository.")
tiles = [("40 / 40", "identical decisions vs Kaggle (max diff 0.00063)", DELIVER, DELIVER_BG),
         ("≈ 285 ms", "per email on a laptop CPU", NAVY, NAVY_LIGHT),
         ("Safe input", "validation + HTML escaping", QUAR, QUAR_BG),
         ("Documented", "4 notebooks · engine · docs · READMEs", PRIMARY, NAVY_LIGHT)]
for i, (v, l, col, bg) in enumerate(tiles):
    x = 0.6 + (i % 2) * 6.2
    y = 1.5 + (i // 2) * 2.6
    kpi(s, x, y, 5.9, 2.3, v, l, col, bg)

# ══════════════════════════════════════════════════════════════════════════
# 17. Limitations & future work
# ══════════════════════════════════════════════════════════════════════════
s = add(17, "Limitations and future work", 1.0,
        "We want to be honest about the limits. Some corpora are entirely phishing and some labels look wrong, so part of the "
        "high scores may come from differences between corpora. The emails are old, from the 2000s, and attacks have changed "
        "since. The URL model suffers from domain shift, and DistilBERT reads only the first 512 tokens of English text. Next "
        "steps: train the link agent on real email links, evaluate on recent and carefully labelled phishing, analyse HTML, "
        "attachments and authentication headers, and deploy with monitoring.")
for i, (head, col, bg, items) in enumerate([
        ("Limitations", BLOCK, BLOCK_BG, ["Source bias & label noise", "Old corpora (2000s emails)", "URL model domain shift",
                                          "512 tokens · English only"]),
        ("Future work", DELIVER, DELIVER_BG, ["Train link agent on email links", "Recent, clean phishing data",
                                              "HTML · attachments · auth headers", "Production deployment + drift monitoring"])]):
    x = 0.6 + i * 6.2
    box(s, x, 1.45, 5.9, 0.85, fill=col, line=None, content=head, size=24, color=WHITE, bold=True)
    for k, it in enumerate(items):
        box(s, x, 2.5 + k * 1.08, 5.9, 0.92, fill=bg, line=None, align=PP_ALIGN.LEFT, content=it, size=20)

# ══════════════════════════════════════════════════════════════════════════
# 18. Conclusion
# ══════════════════════════════════════════════════════════════════════════
s = add(18, "Conclusion", 1.0,
        "To conclude: we built a multi-agent firewall where three agents look at three different parts of an email, and a "
        "decision agent fuses them. On sixteen thousand unseen emails it makes only 90 errors, fewer than any single model, and "
        "it fixes the bias of the metadata model. It blocks 98.65 percent of malicious emails and sends only 1.24 percent to a "
        "human. And it runs live, reproducing the training results exactly. Thank you for your attention; we are happy to take "
        "your questions.")
takeaways = [("4 agents", "3 detection agents + 1 decision agent", NAVY, NAVY_LIGHT),
             ("90 errors", "on 16,498 unseen emails, fewer than any single vector", DELIVER, DELIVER_BG),
             ("98.65% blocked", "only 1.24% of the traffic needs a human", BLOCK, BLOCK_BG)]
for i, (v, l, col, bg) in enumerate(takeaways):
    kpi(s, 0.6 + i * 4.1, 1.5, 3.9, 2.4, v, l, col, bg)
box(s, 0.6, 4.4, 12.1, 2.2, fill=NAVY, line=None,
    content=[[("Thank you", {"bold": True, "size": 40, "color": WHITE})],
             [("Questions?", {"size": 26, "color": RGBColor(0xCB, 0xD5, 0xE1)})]])

prs.save(OUT)
print("saved", OUT, "|", len(prs.slides), "slides")

# ── Speaker script (same notes + timing + likely questions) ──
QA = [
    ("Why DistilBERT and not BERT or a larger model?",
     "A firewall must analyse every email in real time. DistilBERT keeps most of BERT's language understanding while being "
     "about 40% smaller and 60% faster (Sanh et al.). It already reaches F1 0.993 with 114 errors, and it runs in about "
     "285 ms per email on a laptop CPU."),
    ("Why Logistic Regression for the fusion?",
     "The brief asks for it, and it fits the task: it learns one weight per vector, its weights are interpretable "
     "(DistilBERT +4.76, Naive Bayes +2.67, URL +0.13), and it outputs a probability that the policy can threshold. "
     "With only four features, a more complex model is not needed."),
    ("How did you avoid data leakage?",
     "Three splits with one role each: A trains the base models, B trains the fusion and chooses the thresholds, C is only "
     "used for the final evaluation. The split is stratified by source and label and saved once for all notebooks. There are "
     "no duplicate emails, the date is excluded, and the thresholds use out-of-fold scores on B."),
    ("Why two thresholds instead of one?",
     "Blocking a legitimate email and delivering an attack are both costly. Two thresholds let confident cases be decided "
     "automatically and send only the uncertain ones (1.24%) to a human. Compared with one 0.5 threshold, missed attacks go "
     "from 36 to 17 and wrongly rejected emails from 54 to 17."),
    ("Why is the URL model so weak on emails?",
     "Domain shift: it is trained on crawled web pages, but applied to links found in emails. Enron and Ling have no links "
     "at all, and an email without links gets a score of 0. On webpages it is decent (ROC-AUC 0.943). The fusion learned to "
     "give it a small weight."),
    ("Why not use the page features that work so well (Model B)?",
     "They require visiting the page or querying WHOIS, which is too slow and risky for every incoming link. Model B "
     "(ROC-AUC 0.999) measures what real time costs us; it could be used later, for example when a user clicks a link."),
    ("Are your results too good to be true?",
     "Part of the performance may come from differences between corpora (source bias), and some labels look wrong. That is "
     "why we evaluated per source, removed corpus artifacts and excluded the date. The results hold on every source after "
     "fusion (recall ≥ 97.8%), but the real test would be recent emails from a real mailbox."),
    ("What does label 1 mean exactly?",
     "Malicious email in a broad sense: phishing and spam. The Naive Bayes tokens show typical spam vocabulary on the "
     "positive side, and the missed attacks are mostly commercial spam."),
    ("Is it really real time?",
     "Yes for one email at a time: about 285 ms on a laptop CPU, with the models loaded once at start-up. The link model only "
     "reads the URL text, no network access is needed."),
    ("Where is the multi-agent architecture in the code?",
     "Each detection agent is an independent component of the engine with its own input, preprocessing and model, and it "
     "only communicates a probability to the decision agent (fusion + policy). They share no state and could run in "
     "parallel; in the current code they are called one after the other."),
]
total = sum(m for _, m, _ in NOTES.values())
lines = ["# Speaker script — Multi-Vector Anti-Phishing Firewall", "",
         f"18 slides · target total **{total:.0f} minutes** (plus the live demo, about 2–3 minutes, on slide 15).", "",
         "| # | Slide | Time |", "|---|---|---|"]
lines += [f"| {k} | {NOTES[k][0]} | {NOTES[k][1]:g} min |" for k in sorted(NOTES)]
lines += ["", "---", ""]
for k in sorted(NOTES):
    t, m, n = NOTES[k]
    lines += [f"## Slide {k} — {t}  ({m:g} min)", "", n, ""]
lines += ["---", "", "## Likely questions and answers", ""]
for q, a in QA:
    lines += [f"**{q}**", "", a, ""]
(HERE / "speaker-script.md").write_text("\n".join(lines), encoding="utf-8")
print("saved speaker-script.md | total", total, "min")
