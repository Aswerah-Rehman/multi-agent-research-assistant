from tools.pdf_export import markdown_to_pdf


def test_pdf_is_valid_and_handles_special_characters():
    md = "# Title – with dash\n\n## Summary\nSome “quoted” text [1].\n\n- a bullet\n\n## References\n1. A. (2024). *Paper*. https://doi.org/10.1/x\n"
    pdf = markdown_to_pdf(md)
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 500
