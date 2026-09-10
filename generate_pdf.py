import markdown
import os
from fpdf import FPDF
from fpdf.html import HTMLMixin

class PDF(FPDF, HTMLMixin):
    pass

def generate(md_path, pdf_path):
    if not os.path.exists(md_path):
        print(f"Not found: {md_path}")
        return
        
    with open(md_path, "r", encoding="utf-8") as f:
        text = f.read()
    
    # Convert markdown to HTML (enable tables and other features)
    html = markdown.markdown(text, extensions=["tables"])
    
    # Fallback to remove characters not supported by standard 14 FPDF fonts
    html = html.replace('₹', 'INR ')
    html = html.replace('■', '-')
    
    pdf = PDF()
    pdf.add_page()
    pdf.set_font("helvetica", size=10)
    
    try:
        pdf.write_html(html)
        pdf.output(pdf_path)
        print(f"Successfully generated {pdf_path}")
    except Exception as e:
        print(f"Failed generating {pdf_path}: {e}")

generate(r"data\output\2025-12\analysis.md", r"data\output\2025-12\analysis.pdf")
generate(r"data\output\2025-11\analysis.md", r"data\output\2025-11\analysis.pdf")
