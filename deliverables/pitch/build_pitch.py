"""Build Project18_Pitch.pptx (16:9, sales-pitch version) and pitch-script.md with python-pptx.

Same visual identity and build approach as ../presentation/build_presentation.py (the academic deck,
which is left untouched and serves as the technical backup). Every number comes from the project:
notebooks, data/model_comparison_C.csv, the report and tests/check_parity.py.
Run with the tools environment (not the project .venv):

    ..\\..\\..\\_workspace\\tools-venv\\Scripts\\python.exe build_pitch.py
"""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from lxml import etree

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
OUT = HERE / "Project18_Pitch.pptx"

# ── Visual identity (same colors as the web application and the academic deck) ──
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
SOFT = RGBColor(0xCB, 0xD5, 0xE1)
FONT = "Segoe UI"
FONT_BOLD = "Segoe UI Semibold"
MONO = "Consolas"
FOOTER = "Multi-Vector Anti-Phishing Firewall  ·  Project 18"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
SLIDE_W = 13.333


# ══════════════════════════════════════════════════════════════════════════
# Helpers (copied from the academic build script, so both decks look the same)
# ══════════════════════════════════════════════════════════════════════════
def _style_run(run, size, color, bold=False, font=None, italic=False):
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.bold = bold
    run.font.italic = italic
    run.font.name = font or (FONT_BOLD if bold else FONT)


def _fill(tf, content, size, color, bold, align, font, italic=False, spacing=None):
    paragraphs = content if isinstance(content, list) else [content]
    for i, para in enumerate(paragraphs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            p.line_spacing = spacing
        runs = para if isinstance(para, list) else [(para, {})]
        for t, st in runs:
            r = p.add_run()
            r.text = t
            _style_run(r, st.get("size", size), st.get("color", color), st.get("bold", bold),
                       st.get("font", font), st.get("italic", italic))


def text(slide, x, y, w, h, content, size=20, color=TEXT, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, font=None, spacing=1.0, italic=False):
    """Text box. content: str, or list of paragraphs; a paragraph is a str or a list of
    (text, {size, color, bold, font, italic}) runs."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    _fill(tf, content, size, color, bold, align, font, italic, spacing)
    return tb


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
        _fill(tf, content, size, color, bold, align, font)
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


def picture(slide, path, x, y, w, h):
    """Insert an image fitted (and centered) inside the box, aspect ratio kept."""
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    pic = slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                                   Inches(pw), Inches(ph))
    pic.line.color.rgb = BORDER
    pic.line.width = Pt(0.75)
    return pic


def kpi(slide, x, y, w, h, value, label, color, bg, value_size=34):
    """Card with a big number on top and a label below (left color border)."""
    box(slide, x, y, w, h, fill=bg, line=None)
    box(slide, x, y, 0.09, h, fill=color, line=None, shape=MSO_SHAPE.RECTANGLE)
    text(slide, x + 0.25, y + 0.1, w - 0.35, h * 0.5, value, size=value_size, color=color, bold=True,
         anchor=MSO_ANCHOR.MIDDLE)
    text(slide, x + 0.25, y + h * 0.52, w - 0.35, h * 0.44, label, size=18, color=TEXT, anchor=MSO_ANCHOR.TOP)


def footer(s, number, dark=False):
    col = SOFT if dark else MUTED
    text(s, 0.55, 7.04, 7, 0.35, FOOTER, size=12, color=col, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 11.8, 7.04, 1.0, 0.35, str(number), size=12, color=col, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)


NOTES = {}   # slide number -> (title, minutes, notes, transition); also written to pitch-script.md
COUNTER = [0]


def register(title, minutes, notes, transition):
    COUNTER[0] += 1
    NOTES[COUNTER[0]] = (title, minutes, notes, transition)
    return COUNTER[0]


def content_slide(title, minutes, notes, transition=""):
    """White slide with the navy title bar, footer and slide number."""
    number = register(title, minutes, notes, transition)
    s = prs.slides.add_slide(BLANK)
    box(s, 0, 0, SLIDE_W, 1.0, fill=NAVY, line=None, shape=MSO_SHAPE.RECTANGLE)
    box(s, 0, 1.0, SLIDE_W, 0.06, fill=PRIMARY, line=None, shape=MSO_SHAPE.RECTANGLE)
    text(s, 0.55, 0.12, 12.2, 0.78, title, size=30, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    footer(s, number)
    s.notes_slide.notes_text_frame.text = notes
    return s


def dark_slide(title, minutes, notes, transition=""):
    """Full navy slide (title, closing, section divider)."""
    number = register(title, minutes, notes, transition)
    s = prs.slides.add_slide(BLANK)
    box(s, 0, 0, SLIDE_W, 7.5, fill=NAVY, line=None, shape=MSO_SHAPE.RECTANGLE)
    footer(s, number, dark=True)
    s.notes_slide.notes_text_frame.text = notes
    return s


def h_bar(s, x, y, w, label, value_text, frac, col):
    """Label + value on one line, then a horizontal progress bar (frac in 0..1)."""
    text(s, x, y, w * 0.72, 0.42, label, size=18)
    text(s, x + w * 0.62, y, w * 0.38, 0.42, value_text, size=18, bold=True, color=col, align=PP_ALIGN.RIGHT)
    box(s, x, y + 0.48, w, 0.26, fill=BORDER, line=None, shape=MSO_SHAPE.RECTANGLE)
    if frac > 0:
        box(s, x, y + 0.48, max(w * frac, 0.04), 0.26, fill=col, line=None, shape=MSO_SHAPE.RECTANGLE)


# ══════════════════════════════════════════════════════════════════════════
# 1. Title
# ══════════════════════════════════════════════════════════════════════════
s = dark_slide("Title", 0.5,
               "Good morning. We are Sifi Ahmed Chafie and Badachi Sohaib. Today we present our project as a product: "
               "a firewall that stops social-engineering emails before they reach your team. In the next fifteen minutes "
               "you will see the problem, the product working live, the results, and the honest limits. Let us start "
               "with a story.",
               "Let us start with an email that lands in an employee's inbox.")
text(s, 0.9, 0.85, 11.5, 0.5, "Multi-Vector Anti-Phishing Firewall", size=22, color=SOFT, bold=True)
box(s, 0.9, 1.55, 1.6, 0.07, fill=PRIMARY, line=None, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.9, 1.8, 11.6, 1.9, "Stops social-engineering emails before they reach your team", size=46, color=WHITE,
     bold=True, spacing=0.95)
for i, (label, col) in enumerate([("DELIVER", DELIVER), ("QUARANTINE", QUAR), ("BLOCK", BLOCK)]):
    box(s, 0.9 + i * 2.55, 4.15, 2.3, 0.62, fill=col, line=None, content=label, size=18, color=WHITE, bold=True)
text(s, 0.9, 5.45, 11.5, 0.55, "Sifi Ahmed Chafie   ·   Badachi Sohaib", size=24, color=WHITE, bold=True)
text(s, 0.9, 6.05, 11.5, 0.45, "Project 18  ·  Data Mining  ·  2026–2027", size=18, color=SOFT)

# ══════════════════════════════════════════════════════════════════════════
# 2. The problem, as a story
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("Monday morning: an employee opens this email", 1.25,
                  "Imagine it is Monday morning. An employee opens this email. It looks like it comes from PayPal, it says "
                  "the account will be suspended within 24 hours, and it asks to confirm a password and billing details. "
                  "There is no virus here: the danger is the message itself. It plays on three levers: urgency, fear, and "
                  "trust in a well-known brand. One click, and the attacker has what they came for.",
                  "So why does a normal filter not catch an email like this?")
box(s, 0.6, 1.45, 7.0, 5.2, fill=WHITE, line=BORDER)
text(s, 0.95, 1.7, 6.4, 1.1, [
    [("From  ", {"color": MUTED}), ("PayPal Security <security@paypa1-login.com>", {})],
    [("Subject  ", {"color": MUTED}), ("Urgent: your account will be suspended", {"bold": True})],
], size=18)
box(s, 0.95, 2.9, 6.3, 0.03, fill=BORDER, line=None, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.95, 3.1, 6.3, 2.2, [
    "Your account will be suspended within 24 hours unless you verify your identity immediately.",
    "",
    "Click here to confirm your password and billing information:",
], size=19)
box(s, 0.95, 5.45, 6.3, 0.75, fill=NAVY_LIGHT, line=None, content="http://paypa1-login.com/verify",
    size=19, color=PRIMARY, font=MONO)
for i, (head, sub) in enumerate([("Urgency", "act within 24 hours"), ("Fear", "account closure"),
                                 ("Trust", "a well-known brand")]):
    y = 1.45 + i * 1.12
    box(s, 8.1, y, 4.65, 0.95, fill=NAVY_LIGHT, line=None,
        content=[[(head + "  ", {"bold": True, "size": 24, "color": NAVY}), (sub, {"size": 18})]])
box(s, 8.1, 4.95, 4.65, 1.7, fill=BLOCK_BG, line=None,
    content=[[("One click away", {"bold": True, "size": 24, "color": BLOCK})],
             [("from giving away a password and billing details", {"size": 18})]])

# ══════════════════════════════════════════════════════════════════════════
# 3. Why classic filters miss it
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("Why classic filters miss it", 1.0,
                  "A filter that relies on one signal, such as the link or a list of bad words, is easy to fool. Social "
                  "engineering spreads its tricks across three places. The sender address paypa1-login.com looks almost "
                  "real. The language uses urgency and fear, which no antivirus can see. And the link can look harmless: "
                  "our own link detector gave this link a score of only 0.02 percent. We make no claim about any specific "
                  "commercial product; our point is that any single signal can be fooled, so we check all three.",
                  "So here is what we built.")
text(s, 0.6, 1.4, 12.1, 0.6, "The tricks hide in three places:", size=22, color=MUTED)
cards = [("1", "Sender", "paypa1-login.com looks almost real"),
         ("2", "Language", "urgency and fear: no virus to detect"),
         ("3", "Links", "our own link check scored it 0.02%")]
for i, (num, head, sub) in enumerate(cards):
    x = 0.6 + i * 4.1
    box(s, x, 2.2, 3.9, 2.85, fill=WHITE, line=BORDER)
    box(s, x + 1.55, 2.45, 0.8, 0.8, fill=NAVY, line=None, shape=MSO_SHAPE.OVAL, content=num, size=24,
        color=WHITE, bold=True)
    text(s, x + 0.2, 3.4, 3.5, 0.55, head, size=26, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    text(s, x + 0.25, 4.0, 3.4, 0.95, sub, size=19, align=PP_ALIGN.CENTER)
box(s, 0.6, 5.5, 12.1, 1.05, fill=NAVY, line=None,
    content="Any single signal can be fooled  →  we check all three", size=24, color=WHITE, bold=True)

# ══════════════════════════════════════════════════════════════════════════
# 4. Our solution in one picture
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("Our solution: three detectors, one decision", 1.25,
                  "Here is the product in one picture. Every incoming email is checked by three independent detectors: one "
                  "reads the sender and the metadata, one reads the language of the message, and one checks the links. "
                  "Each detector gives a score, and one decision step combines the three scores. The result is one of three "
                  "actions: deliver to the inbox, hold in quarantine for a person to review, or block. Green, orange and "
                  "red: you will see these colours again in the demo.",
                  "Rather than talk about it, let us show it working.")
box(s, 0.5, 3.2, 2.2, 1.3, fill=WHITE, line=NAVY, dash=True,
    content=[[("Incoming", {"bold": True})], [("email", {"bold": True})]], size=22, color=NAVY)
dets = [("Sender & metadata", 1.55), ("Message language", 3.3), ("Links", 5.05)]
for label, y in dets:
    box(s, 3.4, y, 3.3, 1.15, fill=WHITE, line=NAVY, line_w=1.75, content=label, size=22, color=NAVY, bold=True)
    arrow(s, 2.7, 3.85, 3.4, y + 0.575)
    arrow(s, 6.7, y + 0.575, 7.4, 3.85)
box(s, 7.4, 3.1, 2.4, 1.5, fill=NAVY, line=None,
    content=[[("One decision", {"bold": True, "size": 22, "color": WHITE})],
             [("combines 3 scores", {"size": 18, "color": SOFT})]])
outs = [("Deliver", "to the inbox", DELIVER, DELIVER_BG, 1.65), ("Quarantine", "held for review", QUAR, QUAR_BG, 3.3),
        ("Block", "rejected", BLOCK, BLOCK_BG, 4.95)]
for head, sub, col, bg, y in outs:
    box(s, 10.4, y, 2.4, 1.1, fill=bg, line=col, line_w=1.75,
        content=[[(head, {"bold": True, "size": 22, "color": col})], [(sub, {"size": 18})]])
    arrow(s, 9.8, 3.85, 10.4, y + 0.55)

# ══════════════════════════════════════════════════════════════════════════
# 5. Live demo
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("Live demo", 4.0,
                  "Now the live demo. First, on the Analyze page, we paste the PayPal email you just saw: the firewall "
                  "blocks it and explains why. Second, the Live inbox: forty emails the system has never seen arrive one by "
                  "one and are sorted live into Inbox, Quarantine and Blocked. Every score is computed live; nothing is "
                  "pre-recorded. Watch the three detector bars and the final decision.",
                  "That was the product. Now, how exactly does it decide?")
for i, (head, img, cap) in enumerate([("1 · Analyze", "app-analyze.png", "The PayPal email  →  BLOCK"),
                                      ("2 · Live inbox", "app-inbox.png", "40 unseen emails, sorted live")]):
    x = 0.6 + i * 6.2
    text(s, x, 1.3, 5.9, 0.55, head, size=24, bold=True, color=NAVY)
    picture(s, ASSETS / img, x, 1.9, 5.9, 3.85)
    text(s, x, 5.85, 5.9, 0.5, cap, size=20, align=PP_ALIGN.CENTER)
box(s, 4.67, 6.4, 4.0, 0.58, fill=BLOCK, line=None, content="▶  LIVE DEMO  ·  3–4 min", size=20, color=WHITE, bold=True)

# ══════════════════════════════════════════════════════════════════════════
# 6. How it decides
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("How it decides: three outcomes", 1.0,
                  "How does it decide? The combined score is a probability between 0 and 100 percent that the email is "
                  "malicious. Below 12 percent, the email is safe and goes to the inbox. From 92 percent, it is dangerous "
                  "and is blocked. In between, the system is unsure, so it holds the email for a person to review instead "
                  "of guessing. We set these two thresholds on separate data, never on the emails we use to report results.",
                  "So how well does this work on emails it has never seen?")
text(s, 0.9, 1.35, 11.5, 0.5, "Probability that the email is malicious", size=20, color=MUTED)
x0, wbar = 0.9, 11.5
for a, b, col in [(0.0, 0.12, DELIVER), (0.12, 0.92, QUAR), (0.92, 1.0, BLOCK)]:
    box(s, x0 + a * wbar, 1.95, (b - a) * wbar, 0.75, fill=col, line=None, shape=MSO_SHAPE.RECTANGLE)
for t in (0.12, 0.92):
    box(s, x0 + t * wbar - 0.025, 1.8, 0.05, 1.05, fill=TEXT, line=None, shape=MSO_SHAPE.RECTANGLE)
    text(s, x0 + t * wbar - 0.8, 2.9, 1.6, 0.45, f"{t * 100:.0f}%", size=20, bold=True, align=PP_ALIGN.CENTER)
text(s, x0 - 0.4, 2.9, 0.8, 0.45, "0%", size=18, color=MUTED, align=PP_ALIGN.CENTER)
text(s, x0 + wbar - 0.5, 2.9, 1.0, 0.45, "100%", size=18, color=MUTED, align=PP_ALIGN.CENTER)
outcomes = [("Safe", "→ delivered to the inbox", DELIVER, DELIVER_BG),
            ("Unsure", "→ held for a person to review", QUAR, QUAR_BG),
            ("Dangerous", "→ blocked", BLOCK, BLOCK_BG)]
for i, (head, sub, col, bg) in enumerate(outcomes):
    x = 0.6 + i * 4.1
    box(s, x, 3.75, 3.9, 1.75, fill=bg, line=col, line_w=1.75,
        content=[[(head, {"bold": True, "size": 28, "color": col})], [(sub, {"size": 19})]])
text(s, 0.6, 5.9, 12.1, 0.6, "Thresholds tuned on separate data, never on the test emails",
     size=20, color=MUTED, align=PP_ALIGN.CENTER)

# ══════════════════════════════════════════════════════════════════════════
# 7. Results in business terms
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("Results on 16,498 emails it had never seen", 1.5,
                  "Here are the results on 16,498 emails the system had never seen. 98.65 percent of malicious emails are "
                  "blocked automatically. Only 0.21 percent of legitimate emails are blocked by mistake: 17 out of 7,920. "
                  "And only 1.24 percent of all traffic needs a human look. On the right, the number of errors on the same "
                  "emails: 765 with the sender detector alone, 114 with the language detector alone, and only 90 when we "
                  "combine all three. One honest detail: in this dataset, malicious means phishing and spam together.",
                  "Why does combining the detectors make such a difference?")
kpis = [("98.65%", "of malicious emails blocked", BLOCK, BLOCK_BG),
        ("0.21%", "of legitimate emails blocked (17 of 7,920)", DELIVER, DELIVER_BG),
        ("1.24%", "of all emails sent to human review", QUAR, QUAR_BG)]
for i, (v, l, col, bg) in enumerate(kpis):
    kpi(s, 0.6, 1.4 + i * 1.6, 5.6, 1.45, v, l, col, bg)
text(s, 6.8, 1.35, 6.0, 0.5, "Errors on the same emails (lower is better)", size=20, bold=True, color=NAVY)
cd = CategoryChartData()
cd.categories = ["All three combined", "Language only", "Sender & metadata only"]   # bar charts draw bottom-up
cd.add_series("Errors", (90, 114, 765))
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(6.7), Inches(1.9), Inches(6.1), Inches(3.9), cd)
ch = gf.chart
ch.has_legend = False
ch.has_title = False             # a single series would otherwise get an automatic "Errors" title
ch.value_axis.minimum_scale = 0
ch.value_axis.maximum_scale = 950
ch.value_axis.has_major_gridlines = False
ch.value_axis.visible = False
ch.category_axis.tick_labels.font.size = Pt(18)
ch.category_axis.tick_labels.font.name = FONT
ch.category_axis.format.line.color.rgb = BORDER
plot = ch.plots[0]
plot.gap_width = 55
ser = plot.series[0]
for idx, (label, col) in enumerate([("90", DELIVER), ("114", NAVY), ("765", MUTED)]):
    pt = ser.points[idx]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = col
    dl = pt.data_label
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.text_frame.text = label
    _style_run(dl.text_frame.paragraphs[0].runs[0], 22, col, bold=True)
text(s, 0.6, 6.3, 12.1, 0.55, "Errors at one 0.5 threshold  ·  “malicious” = phishing + spam (dataset label)",
     size=18, color=MUTED, align=PP_ALIGN.CENTER)

# ══════════════════════════════════════════════════════════════════════════
# 8. Why combining detectors wins
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("Why combining detectors wins", 1.0,
                  "Why does combining win? Look again at the PayPal email. The link detector was fooled: it scored the link "
                  "almost zero. But the sender and language detectors were both near 100 percent, so the combined score is "
                  "99.96 percent and the email is blocked. One fooled detector does not let the attack through. We see the "
                  "same effect on our weakest group of emails, which has no sender information: the sender detector alone "
                  "caught 71 percent of the phishing, the combined system catches 98 percent.",
                  "Good results are one thing; can it run in a real company?")
box(s, 0.6, 1.4, 6.3, 5.3, fill=LIGHT, line=None)
text(s, 0.9, 1.55, 5.7, 0.5, "The PayPal email", size=24, bold=True, color=NAVY)
h_bar(s, 0.9, 2.2, 5.7, "Sender & metadata", "100%", 1.0, BLOCK)
h_bar(s, 0.9, 3.05, 5.7, "Message language", "> 99.9%", 1.0, BLOCK)
h_bar(s, 0.9, 3.9, 5.7, "Link (fooled)", "0.02%", 0.0, MUTED)
box(s, 0.9, 5.0, 5.7, 1.4, fill=BLOCK, line=None,
    content=[[("Combined: 99.96%", {"bold": True, "size": 26, "color": WHITE})],
             [("→ BLOCKED", {"bold": True, "size": 20, "color": WHITE})]])
box(s, 7.3, 1.4, 5.45, 5.3, fill=LIGHT, line=None)
text(s, 7.6, 1.55, 4.9, 0.95, "Emails with no sender information", size=24, bold=True, color=NAVY)
text(s, 7.6, 2.55, 4.9, 0.5, "phishing caught", size=20, color=MUTED)
text(s, 7.6, 3.15, 2.0, 1.1, "71%", size=54, bold=True, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
text(s, 9.55, 3.15, 0.8, 1.1, "→", size=44, color=NAVY, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
text(s, 10.4, 3.15, 2.2, 1.1, "98%", size=54, bold=True, color=DELIVER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 7.6, 4.3, 2.0, 0.9, "sender detector alone", size=18, color=MUTED)
text(s, 10.4, 4.3, 2.2, 0.9, "all three combined", size=18, color=DELIVER, bold=True)
text(s, 7.6, 5.6, 4.9, 0.8, "Ling corpus · 71.4% → 97.8% recall", size=18, color=MUTED)

# ══════════════════════════════════════════════════════════════════════════
# 9. Speed & fit in a company
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("Fast enough, and where it would fit", 1.25,
                  "Speed: one email takes about 285 milliseconds on a normal laptop CPU, with no graphics card. With simple "
                  "maths, one process working non-stop could handle about 12,600 emails per hour: 3,600 seconds divided by "
                  "0.285. That is an estimate, not a load test. Below is where it would sit in a company: between the "
                  "internet and the company mail server, with a quarantine queue for the IT team. To be clear, this is the "
                  "target architecture; today the product runs as a web application with a simulated inbox.",
                  "Speed is good, but why should you trust what we built?")
kpi(s, 0.6, 1.35, 5.9, 1.75, "≈ 285 ms", "per email · laptop CPU · no GPU (measured)", NAVY, NAVY_LIGHT)
kpi(s, 6.85, 1.35, 5.9, 1.75, "≈ 12,600 / hour", "ESTIMATE, one process: 3,600 s ÷ 0.285 s", QUAR, QUAR_BG)
box(s, 0.6, 3.4, 12.15, 3.45, fill=None, line=QUAR, line_w=1.75, dash=True)
text(s, 0.85, 3.5, 11.6, 0.5, "TARGET ARCHITECTURE — not built yet", size=20, bold=True, color=QUAR)
flow = [("Internet", 0.95, 2.3, WHITE, NAVY), ("Our firewall", 4.05, 2.9, NAVY, WHITE),
        ("Company mail server", 7.75, 2.5, WHITE, NAVY), ("Employee inboxes", 11.0, 1.55, DELIVER_BG, DELIVER)]
for label, x, w, fill, col in flow:
    box(s, x, 4.15, w, 1.05, fill=fill, line=None if fill == NAVY else col, line_w=1.5,
        content=label, size=20, color=col, bold=True)
arrow(s, 3.25, 4.675, 4.05, 4.675)
arrow(s, 6.95, 4.675, 7.75, 4.675)
arrow(s, 10.25, 4.675, 11.0, 4.675)
arrow(s, 5.5, 5.2, 5.5, 5.6, color=QUAR)
box(s, 4.05, 5.6, 2.9, 1.0, fill=QUAR_BG, line=QUAR, line_w=1.5,
    content=[[("Quarantine", {"bold": True, "color": QUAR})], [("→ IT review", {"size": 18})]], size=20)

# ══════════════════════════════════════════════════════════════════════════
# 10. Trust & quality
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("Built to be trusted", 0.75,
                  "Why should you trust these numbers? First, we tested the running product against the training results: "
                  "forty out of forty identical decisions. Second, every input is validated and email text is escaped, so a "
                  "malicious email cannot inject code into the interface. Third, the code, the four notebooks and the "
                  "documentation are all written down. And the full development history is on GitHub.",
                  "Now the honest part: the risks.")
tiles = [("40 / 40", "same decisions as in training (parity test)", DELIVER, DELIVER_BG),
         ("Validated input", "size limits · HTML escaping", QUAR, QUAR_BG),
         ("Documented", "4 notebooks · engine · docs · report", NAVY, NAVY_LIGHT),
         ("Full history", "github.com/chafiesfgit/anti-phishing-firewall", PRIMARY, NAVY_LIGHT)]
for i, (v, l, col, bg) in enumerate(tiles):
    kpi(s, 0.6 + (i % 2) * 6.2, 1.5 + (i // 2) * 2.6, 5.9, 2.3, v, l, col, bg)

# ══════════════════════════════════════════════════════════════════════════
# 11. Honest risks -> mitigations
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("Honest risks, and how we would address them", 1.25,
                  "We want to be honest about the risks. The training data is old: public collections from the 2000s; we "
                  "would retrain on recent emails. The link detector is weak on email links because it learned from web "
                  "pages; we would train it on real email links. The dataset puts phishing and spam under one label; we "
                  "would separate them. And today the inbox is simulated; the next step is a pilot on a real mail server.",
                  "Which brings us to the roadmap.")
text(s, 0.6, 1.3, 5.6, 0.5, "Risk", size=22, bold=True, color=BLOCK)
text(s, 7.15, 1.3, 5.6, 0.5, "Mitigation", size=22, bold=True, color=DELIVER)
risks = [("Old training data (2000s)", "Retrain on recent emails"),
         ("Link detector weak on email links", "Train it on real email links"),
         ("Phishing and spam share one label", "Separate the two labels"),
         ("Simulated inbox, no mail server yet", "Pilot on a real mail server")]
for i, (r, m) in enumerate(risks):
    y = 1.9 + i * 1.22
    box(s, 0.6, y, 5.9, 1.0, fill=BLOCK_BG, line=None, content=r, size=20, align=PP_ALIGN.LEFT)
    arrow(s, 6.55, y + 0.5, 7.1, y + 0.5)
    box(s, 7.15, y, 5.6, 1.0, fill=DELIVER_BG, line=None, content=m, size=20, align=PP_ALIGN.LEFT, bold=True,
        color=DELIVER)

# ══════════════════════════════════════════════════════════════════════════
# 12. Roadmap
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("Roadmap", 1.0,
                  "Here is the roadmap. First, connect the firewall to a real company mail flow. Second, a feedback loop: "
                  "every quarantine decision made by a person becomes new training data. Third, modern training data. "
                  "Fourth, package everything in containers so it installs the same way everywhere. Fifth, a link model "
                  "trained on real email links. All of these are plans; none of them is built yet.",
                  "Before we close, the team behind it.")
steps = [("Mail-server integration", "real company mail flow"),
         ("Feedback loop", "human reviews retrain the models"),
         ("Modern training data", "recent, clean emails"),
         ("Container deployment", "same install everywhere"),
         ("URL model on email links", "trained on email links")]
cw, gap = 2.29, 0.165
box(s, 0.6, 2.33, 12.1, 0.06, fill=BORDER, line=None, shape=MSO_SHAPE.RECTANGLE)
for i, (head, sub) in enumerate(steps):
    x = 0.6 + i * (cw + gap)
    box(s, x + cw / 2 - 0.4, 1.95, 0.8, 0.8, fill=NAVY, line=None, shape=MSO_SHAPE.OVAL, content=str(i + 1),
        size=24, color=WHITE, bold=True)
    box(s, x, 3.05, cw, 2.55, fill=NAVY_LIGHT, line=None)
    text(s, x + 0.1, 3.2, cw - 0.2, 0.9, head, size=20, bold=True, color=NAVY, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    box(s, x + cw / 2 - 0.5, 4.2, 1.0, 0.04, fill=NAVY, line=None, shape=MSO_SHAPE.RECTANGLE)
    text(s, x + 0.1, 4.4, cw - 0.2, 1.05, sub, size=18, align=PP_ALIGN.CENTER)
text(s, 0.6, 6.0, 12.1, 0.55, "All five are plans — none is built yet", size=20, color=MUTED, align=PP_ALIGN.CENTER)

# ══════════════════════════════════════════════════════════════════════════
# 13. Team
# ══════════════════════════════════════════════════════════════════════════
s = content_slide("The team", 0.25,
                  "We are a team of two: Sifi Ahmed Chafie and Badachi Sohaib. We are fourth-year engineering students, "
                  "and this is Project 18 of our Data Mining module. Together we built the data pipeline, the models, the "
                  "application and the documentation you saw today. Everything is in one repository, with its full "
                  "history.",
                  "To close.")
for i, name in enumerate(["Sifi Ahmed Chafie", "Badachi Sohaib"]):
    x = 0.6 + i * 6.2
    box(s, x, 1.8, 5.9, 3.0, fill=NAVY_LIGHT, line=None)
    box(s, x, 1.8, 5.9, 0.12, fill=NAVY, line=None, shape=MSO_SHAPE.RECTANGLE)
    text(s, x + 0.3, 2.55, 5.3, 0.8, name, size=34, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    text(s, x + 0.3, 3.45, 5.3, 0.6, "4th-year engineering student", size=20, align=PP_ALIGN.CENTER)
text(s, 0.6, 5.4, 12.1, 0.6, "Project 18  ·  Data Mining  ·  Academic year 2026–2027", size=20, color=MUTED,
     align=PP_ALIGN.CENTER)

# ══════════════════════════════════════════════════════════════════════════
# 14. Closing
# ══════════════════════════════════════════════════════════════════════════
s = dark_slide("Closing", 0.75,
               "To sum up. Three detectors, one decision. On sixteen thousand emails it had never seen, it blocks 98.65 "
               "percent of malicious emails and blocks only 0.21 percent of legitimate ones. And it runs in about a third of "
               "a second per email on a laptop. Thank you; we are happy to take your questions.",
               "(Questions. For technical questions, jump to the Technical backup slides.)")
lines = [("Three detectors, one decision", NAVY_LIGHT),
         ("98.65% of malicious emails blocked · 0.21% false blocks", NAVY_LIGHT),
         ("≈ 0.3 s per email on a laptop CPU", NAVY_LIGHT)]
for i, ((line, _), col) in enumerate(zip(lines, [PRIMARY, BLOCK, DELIVER])):
    y = 1.0 + i * 1.05
    box(s, 0.9, y + 0.12, 0.12, 0.6, fill=col, line=None, shape=MSO_SHAPE.RECTANGLE)
    text(s, 1.25, y, 11.2, 0.85, line, size=28, color=WHITE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
box(s, 0.9, 4.55, 1.6, 0.07, fill=PRIMARY, line=None, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.9, 4.8, 11.5, 1.1, "Questions?", size=54, color=WHITE, bold=True)
text(s, 0.9, 5.95, 11.5, 0.5, "Thank you  ·  Sifi Ahmed Chafie  ·  Badachi Sohaib", size=20, color=SOFT)

# ══════════════════════════════════════════════════════════════════════════
# Appendix — Technical backup (from the academic deck)
# ══════════════════════════════════════════════════════════════════════════
s = dark_slide("Technical backup (divider)", 0,
               "These slides come from our technical presentation. We only show them if someone asks a technical "
               "question: the detailed architecture, how we split the data, what the decision model learned, the full "
               "results table, and the decision-policy figure.", "")
box(s, 0.9, 2.55, 1.6, 0.07, fill=PRIMARY, line=None, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.9, 2.8, 11.5, 1.1, "Technical backup", size=54, color=WHITE, bold=True)
text(s, 0.9, 3.95, 11.5, 0.6, "Architecture · data split · fusion weights · results · decision policy · demo screenshots",
     size=20, color=SOFT)

# A1. Architecture detail
s = content_slide("Technical backup — architecture detail", 0,
                  "Here are the technical names. The sender and metadata detector is a Multinomial Naive Bayes on the "
                  "subject, sender domain, top-level domain, presence of a sender and number of links. The language "
                  "detector is a fine-tuned DistilBERT that reads the first 512 tokens of the cleaned body. The link "
                  "detector is a Complement Naive Bayes on character n-grams of the URL text, so it never visits the page. "
                  "A Logistic Regression fuses the log-odds of the three scores, and the policy applies 0.12 and 0.92.")
box(s, 4.67, 1.3, 4.0, 0.9, fill=WHITE, line=NAVY, dash=True,
    content=[[("Incoming email", {"bold": True})], [("sender · subject · body", {"size": 18, "color": MUTED})]], size=20)
agents = [("Headers & metadata", "Multinomial Naive Bayes", "nb_score"),
          ("Body", "fine-tuned DistilBERT", "bert_score"),
          ("Links", "Complement NB on URLs", "url_score")]
for x, (head, sub, out) in zip([0.6, 4.67, 8.73], agents):
    box(s, x, 2.8, 4.0, 1.2, fill=WHITE, line=NAVY, line_w=1.75,
        content=[[(head + " agent", {"bold": True, "size": 20, "color": NAVY})], [(sub, {"size": 18})]])
    arrow(s, 6.67, 2.2, x + 2.0, 2.8)
    text(s, x + 0.5, 4.02, 3.0, 0.42, out, size=18, color=MUTED, font=MONO, align=PP_ALIGN.CENTER)
    arrow(s, x + 2.0, 4.45, 6.67, 4.75)
box(s, 3.47, 4.75, 6.4, 1.0, fill=NAVY, line=None,
    content=[[("Decision agent", {"bold": True, "size": 20, "color": WHITE})],
             [("Logistic Regression on log-odds + policy", {"size": 18, "color": SOFT})]])
for x, (head, rule, col, bg) in zip([1.0, 4.84, 8.67], [("Deliver", "p < 0.12", DELIVER, DELIVER_BG),
                                                         ("Quarantine", "0.12 – 0.92", QUAR, QUAR_BG),
                                                         ("Block", "p ≥ 0.92", BLOCK, BLOCK_BG)]):
    box(s, x, 6.15, 3.66, 0.78, fill=bg, line=col, line_w=1.75,
        content=[[(head + "   ", {"bold": True, "color": col, "size": 20}), (rule, {"size": 18, "color": col})]])
    arrow(s, 6.67, 5.75, x + 1.83, 6.15)

# A2. A/B/C split
s = content_slide("Technical backup — the A/B/C split", 0,
                  "We split the 82,486 emails once, stratified by source and label. Split A, sixty percent, trains the "
                  "Naive Bayes and DistilBERT detectors. Split B trains the fusion model and chooses the two thresholds. "
                  "Split C, 16,498 emails, is the final exam: it was never used for training or tuning. That is why the "
                  "results on the previous slides are honest test results, with no leakage.")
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

# A3. Fusion weights
s = content_slide("Technical backup — what the decision model learned", 0,
                  "The decision model is a Logistic Regression on four features: the log-odds of the three scores, with "
                  "the URL feature set to zero when there is no link, plus a has-link indicator. It was trained on split B, "
                  "on scores the detectors never saw during their own training. The learned weights show that it trusts "
                  "DistilBERT most, then Naive Bayes, and almost ignores the weak URL detector. Nobody set these weights "
                  "by hand: the model learned them from the data.")
text(s, 0.6, 1.4, 5.6, 0.5, "4 features, trained on split B:", size=20, color=MUTED)
feats = [("nb_logit", "log-odds of nb_score"), ("bert_logit", "log-odds of bert_score"),
         ("url_logit", "log-odds, 0 if no link"), ("has_url", "1 if there is a link")]
for i, (f, d) in enumerate(feats):
    box(s, 0.6, 1.95 + i * 1.0, 5.6, 0.85, fill=LIGHT, line=None, align=PP_ALIGN.LEFT,
        content=[[(f + "  ", {"font": MONO, "bold": True, "color": NAVY}), (d, {"size": 18})]], size=18)
picture(s, ASSETS / "fusion_weights.png", 6.6, 1.4, 6.2, 3.6)
box(s, 6.6, 5.3, 6.2, 1.35, fill=NAVY, line=None,
    content=[[("DistilBERT +4.76  ·  Naive Bayes +2.67", {"bold": True, "color": WHITE, "size": 20})],
             [("URL +0.13 → almost ignored  ·  has_url −0.18", {"color": SOFT, "size": 18})]])
text(s, 0.6, 6.05, 5.6, 0.6, "Logistic Regression · C chosen by 5-fold CV", size=18, color=MUTED)

# A4. Results table + ROC
s = content_slide("Technical backup — results table and ROC curves", 0,
                  "This is the full comparison on split C, at a 0.5 threshold. The URL detector alone is weak because an "
                  "email without links gets a score of zero. Naive Bayes makes 765 errors, DistilBERT 114 and the fusion 90, "
                  "which is 21 percent fewer than the best single detector. The ROC curves on the right confirm it. Source: "
                  "the file model_comparison_C.csv produced by notebook 04.")
rows = [("Model", "F1", "ROC-AUC", "Errors"),
        ("URL model (links)", "0.052", "0.549", "8,403"),
        ("Naive Bayes (metadata)", "0.955", "0.992", "765"),
        ("DistilBERT (body)", "0.993", "0.9995", "114"),
        ("Fusion — LogReg", "0.995", "0.9996", "90")]
tbl = s.shapes.add_table(len(rows), 4, Inches(0.6), Inches(1.45), Inches(6.9), Inches(3.6)).table
for j, w in enumerate([3.15, 1.0, 1.55, 1.2]):
    tbl.columns[j].width = Inches(w)
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        cell = tbl.cell(i, j)
        cell.text = val
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT
        header, fusion = i == 0, i == len(rows) - 1
        _style_run(p.runs[0], 18, WHITE if header else (NAVY if fusion else TEXT), bold=header or fusion)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY if header else (NAVY_LIGHT if fusion else (WHITE if i % 2 else LIGHT))
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Inches(0.12)
picture(s, ASSETS / "roc_curves.png", 7.85, 1.35, 4.95, 4.3)
box(s, 0.6, 5.55, 6.9, 1.1, fill=DELIVER_BG, line=None,
    content=[[("Ling phishing recall:  ", {"color": TEXT}), ("71.4% → 94.5% → 97.8%", {"bold": True, "color": DELIVER})]],
    size=20)
text(s, 7.85, 5.8, 4.95, 0.8, [[("Fusion: ", {}), ("21% fewer errors", {"bold": True, "color": NAVY}),
                               (" than DistilBERT alone", {})]], size=20, align=PP_ALIGN.CENTER)

# A5. Decision policy figure
s = content_slide("Technical backup — decision policy on split C", 0,
                  "This histogram shows the combined probability for every email of split C, on a logarithmic scale, with "
                  "the two thresholds. Most emails are far from both thresholds, which is why so few need review. The table "
                  "gives the exact counts: 7,798 legitimate emails delivered, 17 blocked; 8,462 phishing emails blocked, 17 "
                  "delivered; 204 emails in quarantine in total. The thresholds were chosen on split B with out-of-fold "
                  "scores, with targets of 99.8 percent block precision and at most 0.3 percent missed attacks.")
picture(s, ASSETS / "decision_policy.png", 0.6, 1.3, 12.1, 3.55)
prow = [("True class", "Deliver", "Quarantine", "Block"),
        ("Legitimate (7,920)", "7,798 (98.46%)", "105 (1.33%)", "17 (0.21%)"),
        ("Phishing (8,578)", "17 (0.20%)", "99 (1.15%)", "8,462 (98.65%)")]
tbl = s.shapes.add_table(3, 4, Inches(0.6), Inches(5.05), Inches(12.1), Inches(1.6)).table
for j, w in enumerate([3.4, 2.9, 2.9, 2.9]):
    tbl.columns[j].width = Inches(w)
head_cols = [WHITE, DELIVER, QUAR, BLOCK]
for i, row in enumerate(prow):
    for j, val in enumerate(row):
        cell = tbl.cell(i, j)
        cell.text = val
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
        _style_run(p.runs[0], 18, WHITE if i == 0 else TEXT, bold=(i == 0 or j == 0))
        cell.fill.solid()
        cell.fill.fore_color.rgb = (NAVY if j == 0 else head_cols[j]) if i == 0 else (WHITE if i % 2 else LIGHT)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Inches(0.12)

# B1/B2. Demo fallback screenshots
s = content_slide("Demo backup — Analyze page (PayPal email)", 0,
                  "If the live demo fails, we show this screenshot of the Analyze page instead. It is the same PayPal email, "
                  "analysed by the running application. The verdict is Block with a combined probability of 99.96 percent. "
                  "The sender detector says 100 percent, the language detector more than 99.9 percent, and the link detector "
                  "less than 0.1 percent. The reasons are listed under the decision scale.")
picture(s, ASSETS / "app-analyze.png", 0.6, 1.3, 8.9, 5.6)
for i, (v, l, col, bg) in enumerate([("BLOCK", "combined 99.96%", BLOCK, BLOCK_BG),
                                     ("100% · >99.9%", "sender · language", NAVY, NAVY_LIGHT),
                                     ("< 0.1%", "link detector (fooled)", MUTED, LIGHT)]):
    kpi(s, 9.8, 1.3 + i * 1.9, 2.95, 1.7, v, l, col, bg, value_size=26)

s = content_slide("Demo backup — Live inbox (40 unseen emails)", 0,
                  "This is the Live inbox after the full run of the forty unseen emails: 17 delivered, 6 in quarantine and "
                  "17 blocked, identical to the decisions computed during training. The forty emails were chosen to include "
                  "two missed attacks and two wrongly blocked emails on purpose, so the demo stays honest. On the right, the "
                  "detail window of one quarantined email shows the three detector scores and the reasons. In this run, "
                  "the average analysis time was about 300 milliseconds per email.")
picture(s, ASSETS / "app-inbox.png", 0.6, 1.3, 6.9, 5.6)
picture(s, ASSETS / "app-inbox-modal.png", 7.75, 1.3, 5.0, 3.2)
text(s, 7.75, 4.7, 5.0, 2.1, ["17 delivered · 6 quarantined · 17 blocked",
                              [("2 misses + 2 wrong blocks", {"color": MUTED})],
                              [("kept on purpose", {"color": MUTED})]],
     size=19, align=PP_ALIGN.CENTER)

prs.save(OUT)
print("saved", OUT.name, "|", len(prs.slides), "slides")


# ══════════════════════════════════════════════════════════════════════════
# pitch-script.md
# ══════════════════════════════════════════════════════════════════════════
PAYPAL = {
    "Sender": "PayPal Security <security@paypa1-login.com>",
    "Subject": "Urgent: your account will be suspended",
    "Body": ("Dear customer,\n\nWe detected unusual activity on your account. Your account will be suspended within "
             "24 hours unless you verify your identity immediately.\n\nClick here to confirm your password and billing "
             "information:\nhttp://paypa1-login.com/verify\n\nFailure to verify will result in permanent account "
             "closure.\n\nPayPal Security Team"),
}
MEETING = {
    "Sender": "Karim Benali <karim.benali@example.edu>",
    "Subject": "Meeting moved to Thursday",
    "Body": ("Hi everyone,\n\nThe project meeting is moved to Thursday at 10am in room B12, because the lab is booked on "
             "Wednesday.\n\nPlease bring your progress notes on the data preprocessing part. We will also plan the report "
             "structure.\n\nSee you Thursday,\nKarim"),
}


def email_block(e):
    return [f"- **Sender:** `{e['Sender']}`", f"- **Subject:** `{e['Subject']}`", "- **Body:**", "", "```text",
            e["Body"], "```", ""]


main = [k for k in sorted(NOTES) if k <= 14]
appendix = [k for k in sorted(NOTES) if k > 14]
total = sum(NOTES[k][1] for k in main)
L = ["# Pitch script — Multi-Vector Anti-Phishing Firewall", "",
     "Sales-pitch version of Project 18. The academic deck "
     "(`../presentation/Project18_Anti-Phishing_Firewall.pptx`) is unchanged and stays the technical backup.", "",
     f"**14 main slides · planned total {total:g} minutes, including a 4-minute live demo on slide 5.** "
     f"Appendix slides {appendix[0]}–{appendix[-1]} are shown only if someone asks.", "",
     "| # | Slide | Time | Cumulative |", "|---|---|---|---|"]
cum = 0.0
for k in main:
    cum += NOTES[k][1]
    L.append(f"| {k} | {NOTES[k][0]} | {NOTES[k][1]:g} min | {cum:g} min |")
L += ["", "Rule of thumb: if you are behind at slide 7, shorten slides 9 and 11 (the details are in "
      "`professional-qa.md`), never the demo or the closing.", "", "---", "",
      "## Before the presentation (10 minutes before)", "",
      "1. Open a terminal in `phishing-firewall` and start the app: `.\\.venv\\Scripts\\python.exe app.py`. "
      "Wait for `Firewall ready. Open http://127.0.0.1:5000 in your browser.` (the models take a few seconds to load).",
      "2. In the browser, open two tabs: **http://127.0.0.1:5000/** (Analyze) and **http://127.0.0.1:5000/inbox** "
      "(Live inbox). On the Live inbox tab click **Reset**; leave the speed on **1 s / email**.",
      "3. Run one analysis once (any email) so the first real analysis in front of the audience is fast.",
      "4. Open a text file with the PayPal email below, ready to copy (three separate copies: sender, subject, body).",
      "5. Zoom the browser to about 125% so the back of the room can read it. Turn off notifications.",
      "6. In PowerPoint, start the slide show; check that you can jump to a slide by typing its number + Enter.", "",
      "---", ""]
for k in main:
    t, m, n, tr = NOTES[k]
    L += [f"## Slide {k} — {t}  ({m:g} min)", "", "**Say:**", "", n, ""]
    if k == 5:
        L += ["**Do:** run the demo script below.", ""]
    if tr:
        L += [f"**Transition →** {tr}", ""]
L += ["---", "", "## Live demo script (slide 5, 3–4 minutes)", "",
      "| Time | Do | Say / point at |", "|---|---|---|",
      "| 0:00–0:15 | Leave the slide show (Alt+Tab) and switch to the **Analyze** tab. | “This is the firewall running "
      "on this laptop, no internet needed for the analysis.” |",
      "| 0:15–0:50 | Paste the PayPal **Sender**, **Subject** and **Body** (below) into the three fields. Click "
      "**Analyze**. | “This is exactly the email from the story.” |",
      "| 0:50–1:40 | Point at the red **BLOCK** banner, then the three **Detectors** bars, then the black marker on "
      "the **Decision policy** scale, then **Why?** | “Blocked, 99.96 percent. Sender: 100 percent. Language: more "
      "than 99.9. Links: less than 0.1 — the link detector was fooled, and the email is still blocked. The black "
      "marker sits far in the red zone. And here the system explains its decision in plain words.” |",
      "| 1:40–2:00 | *(Optional, only if on time)* Paste the meeting email (below), click **Analyze**. | “A normal "
      "email: **Deliver**, combined score about 0.08 percent.” |",
      "| 2:00–2:15 | Click **Live inbox** in the top menu. Speed stays at **1 s / email**. Click **Start simulation**."
      " | “Forty emails it has never seen. Each one is analysed live as it arrives.” |",
      "| 2:15–3:00 | Let it run (about 40 seconds). Point at the three folders filling up. | “Green is the inbox, "
      "orange is held for review, red is blocked. The ticks compare each decision with the true label.” |",
      "| 3:00–3:40 | When **Simulation summary** appears, point at the cards: **15 / 18** phishing blocked, **2** "
      "attacks delivered, **15 / 22** legitimate delivered, **2** legitimate blocked, **6** quarantined, average "
      "time. Click the card **“chicago meeting site”** (red ✗ in the Inbox) to open its details, then close it. | "
      "“We chose these forty emails to include two misses and two wrong blocks on purpose, so you see the "
      "weaknesses too. This miss is a polite hotel advertisement: no urgency, no threat — spam, not social "
      "engineering. On the full test set, misses are 0.20 percent.” |",
      "| 3:40–3:50 | Alt+Tab back to PowerPoint, go to slide 6. | “So how does it decide?” |", "",
      "Expected values (verified in the report and screenshots): PayPal → **Block**, combined 99.96%, sender 100.0%, "
      "language >99.9%, links <0.1%. Meeting → **Deliver**, combined 0.08%. Live inbox → **17 delivered / 6 "
      "quarantined / 17 blocked**. The average time shown by the app depends on the laptop (about 300 ms in our "
      "screenshot).", "",
      "### PayPal email (copy-paste)", ""]
L += email_block(PAYPAL)
L += ["### Meeting email (optional, copy-paste)", ""]
L += email_block(MEETING)
b1, b2 = appendix[-2], appendix[-1]
L += ["---", "", "## Fallback plan if the live demo fails", "",
      "Do not debug in front of the audience. Say: “The live system is not responding, so here are screenshots of "
      "the same run,” and continue.", "",
      f"1. In the slide show, type **{b1}** + Enter: **Demo backup — Analyze page**. Tell the same story as steps "
      "0:50–1:40 above (Block 99.96%, link detector fooled, still blocked).",
      f"2. Type **{b2}** + Enter: **Demo backup — Live inbox**. Say: 17 delivered, 6 quarantined, 17 blocked; two "
      "misses and two wrong blocks kept on purpose; the detail window shows the three scores and the reasons.",
      "3. Type **6** + Enter to come back to the main story. The fallback takes about 1.5 minutes instead of 4: use "
      "the time saved for questions.",
      "4. Second fallback, if PowerPoint itself has a problem: the same screenshots are in "
      "`deliverables/pitch/assets/` (`app-analyze.png`, `app-inbox.png`, `app-inbox-modal.png`).", "",
      "Typical failure causes to check *before* the presentation: the app was not started from the `.venv`; port 5000 "
      "is already used by another program; `models/distilbert_body/model.safetensors` is missing.", "",
      "---", "", "## Appendix slides (only if asked)", "",
      "| # | Slide | Use it when asked about |", "|---|---|---|"]
uses = {appendix[0]: "(section divider)", appendix[1]: "model names, how each detector works",
        appendix[2]: "data leakage, how the test set was protected", appendix[3]: "why Logistic Regression, weights",
        appendix[4]: "full metrics (F1, ROC-AUC), per-model comparison",
        appendix[5]: "how the thresholds were chosen, exact counts",
        b1: "demo fallback", b2: "demo fallback"}
L += [f"| {k} | {NOTES[k][0]} | {uses.get(k, '')} |" for k in appendix]
L += ["", "Speaker notes for these slides are in the .pptx (Notes pane).", ""]
(HERE / "pitch-script.md").write_text("\n".join(L), encoding="utf-8")
print("saved pitch-script.md | main slides", len(main), "| total", total, "min")
