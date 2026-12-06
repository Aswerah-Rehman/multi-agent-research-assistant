from fpdf import FPDF


def _clean(text: str) -> str:
    """The built-in PDF fonts only support Latin-1, so swap common symbols."""
    for old, new in {
        "*": "", "–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"',
    }.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


def markdown_to_pdf(markdown: str) -> bytes:
    pdf = FPDF()
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    def write(text: str, size: int, bold: bool = False, gap: int = 0):
        pdf.set_font("Helvetica", "B" if bold else "", size)
        pdf.multi_cell(0, size * 0.55, text, new_x="LMARGIN", new_y="NEXT")
        if gap:
            pdf.ln(gap)

    for raw in markdown.splitlines():
        line = _clean(raw.rstrip())
        if not line:
            pdf.ln(2)
        elif line.startswith("# "):
            write(line[2:], 17, bold=True, gap=4)
        elif line.startswith("## "):
            pdf.ln(3)
            write(line[3:], 13, bold=True, gap=1)
        elif line.startswith("- "):
            write("  - " + line[2:], 11)
        else:
            write(line, 11)

    return bytes(pdf.output())