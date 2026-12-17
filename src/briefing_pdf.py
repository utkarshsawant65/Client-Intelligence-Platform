"""Render a saved briefing.md as a readable PDF (for the UI download).

The PDF is a view of the verified Markdown, never a new text: same words, same figures, citations kept (small, grey).
DejaVu Sans is bundled in assets/fonts (free licence) because the built-in PDF fonts cannot print €, “ ” or →.
"""
import re

import markdown
from fpdf import FPDF, FontFace

from src.config import ROOT
from src.verifier import CITATION

FONTS = ROOT / "assets" / "fonts"
GREY, INK, ACCENT = "#94a3b8", "#0f172a", "#312e81"


def briefing_pdf(briefing_md: str) -> bytes:
    pdf = FPDF(format="A4")
    pdf.set_margins(18, 16, 18)
    pdf.set_auto_page_break(True, margin=16)
    for style, file in (("", "DejaVuSans.ttf"), ("B", "DejaVuSans-Bold.ttf"), ("I", "DejaVuSans-Oblique.ttf"),
                        ("BI", "DejaVuSans-Bold.ttf")):
        pdf.add_font("DejaVu", style, str(FONTS / file))
    pdf.add_page()
    pdf.set_font("DejaVu", size=10)
    pdf.write_html(_html(briefing_md), font_family="DejaVu", table_line_separators=True, li_prefix_color=ACCENT,
                   tag_styles={
        "h1": FontFace(color=INK, size_pt=17, emphasis="BOLD"),
        "h2": FontFace(color=ACCENT, size_pt=12.5, emphasis="BOLD"),
        "h3": FontFace(color=ACCENT, size_pt=11, emphasis="BOLD")})
    return bytes(pdf.output())


def _html(briefing_md: str) -> str:
    """Markdown → HTML; citations become small grey text so they stay visible but do not interrupt reading."""
    text = CITATION.sub(lambda m: f'<font color="{GREY}" size="7">[{m.group(1)}]</font>', briefing_md)
    html = markdown.markdown(text, extensions=["tables", "sane_lists"])
    html = re.sub(r"<(p|ul|ol)>", r'<\1 style="line-height: 1.35">', html)   # more air (fpdf2 ignores it on <li>)
    return html.replace("<table>", '<table width="55%">')                     # the confidence table is 2 short columns
