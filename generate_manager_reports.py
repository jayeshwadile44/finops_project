import os
import json
import matplotlib.pyplot as plt
from pptx import Presentation
from pptx.util import Inches, Pt
from fpdf import FPDF

class PDF(FPDF):
    pass

def load_data(month_str):
    json_path = os.path.join("data", "output", month_str, "analysis.json")
    if not os.path.exists(json_path):
        return None
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def generate_pie_chart(data, output_img_path):
    services = data.get("top_services", [])
    if not services or all(float(s["total_usd"]) == 0 for s in services):
        fig, ax = plt.subplots(figsize=(6, 6))
        ax.text(0.5, 0.5, 'Spend is $0.00\nNo service data to chart', horizontalalignment='center', verticalalignment='center', fontsize=12, fontweight='bold')
        ax.axis('off')
        plt.savefig(output_img_path)
        plt.close()
        return

    labels = [s["service_name"] for s in services]
    sizes = [float(s["total_usd"]) for s in services]

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=140)
    ax.axis('equal')  # Equal aspect ratio ensures that pie is drawn as a circle.
    plt.title("Cloud Spend by Service", fontsize=14, fontweight='bold')
    plt.tight_layout()
    plt.savefig(output_img_path, dpi=150)
    plt.close()

def generate_pdf(data, img_path, output_pdf_path):
    pdf = PDF()
    pdf.add_page()
    
    month = data.get("month", "Unknown")
    
    # Title
    pdf.set_font("helvetica", 'B', 18)
    pdf.cell(0, 15, f"Executive Cloud Spend Report: {month}", new_x="LMARGIN", new_y="NEXT", align="C")
    
    # Billing Info
    pdf.set_font("helvetica", size=12)
    billing = data.get("billing_summary", {})
    pdf.cell(0, 8, f"Total Spend (USD): ${billing.get('total_usd', 0):.2f}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Total Spend (INR): Rs {billing.get('total_inr', 0):.2f}", new_x="LMARGIN", new_y="NEXT")
    
    pdf.ln(10)
    
    # Graphical Breakdown
    pdf.set_font("helvetica", 'B', 14)
    pdf.cell(0, 10, "High-Level Financial Service Breakdown:", new_x="LMARGIN", new_y="NEXT")
    
    # Insert Chart
    if os.path.exists(img_path):
        pdf.image(img_path, x=20, w=170)
        
    # Observations (No Recommendations)
    pdf.ln(5)
    pdf.set_font("helvetica", 'B', 14)
    obs_list = data.get("month_over_month_observations", [])
    if obs_list:
        pdf.cell(0, 10, "Financial Trends & Observations:", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("helvetica", size=12)
        for obs in obs_list:
            pdf.cell(0, 8, f"- {obs}", new_x="LMARGIN", new_y="NEXT")
    
    pdf.output(output_pdf_path)

def generate_pptx(data, img_path, output_pptx_path):
    prs = Presentation()
    month = data.get("month", "Unknown")
    
    # Slide 1: Title Slide
    title_slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(title_slide_layout)
    title = slide.shapes.title
    subtitle = slide.placeholders[1]
    
    title.text = f"Cloud Spend Executive Summary"
    subtitle.text = f"Billing Period: {month}\nGenerated automatically for management."
    
    # Slide 2: Overview Slide
    bullet_slide_layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(bullet_slide_layout)
    shapes = slide.shapes
    
    title_shape = shapes.title
    body_shape = shapes.placeholders[1]
    title_shape.text = "Monthly Financial Overview"
    
    tf = body_shape.text_frame
    billing = data.get("billing_summary", {})
    tf.text = f"Total Billed Amount: ${billing.get('total_usd', 0):.2f} USD"
    
    p = tf.add_paragraph()
    p.text = f"Total Equivalent INR: Rs {billing.get('total_inr', 0):.2f}"
    p.level = 0
    
    for obs in data.get("month_over_month_observations", []):
        p = tf.add_paragraph()
        p.text = str(obs)
        p.level = 1

    # Slide 3: Chart Slide
    blank_slide_layout = prs.slide_layouts[5] # Title only
    slide = prs.slides.add_slide(blank_slide_layout)
    slide.shapes.title.text = "Spend Distribution by Component"
    
    if os.path.exists(img_path):
        left = Inches(1.5)
        top = Inches(1.8)
        height = Inches(5.0)
        slide.shapes.add_picture(img_path, left, top, height=height)
        
    prs.save(output_pptx_path)

def process_month(month_str):
    print(f"Generating manager reports for {month_str}...")
    data = load_data(month_str)
    if not data:
        print(f"No JSON data found for {month_str}")
        return
        
    out_dir = os.path.join("data", "output", month_str)
    img_path = os.path.join(out_dir, "temp_chart.png")
    pdf_path = os.path.join(out_dir, "manager_report.pdf")
    pptx_path = os.path.join(out_dir, "manager_presentation.pptx")
    
    generate_pie_chart(data, img_path)
    generate_pdf(data, img_path, pdf_path)
    generate_pptx(data, img_path, pptx_path)
    
    if os.path.exists(img_path):
        os.remove(img_path)
        
    print(f"--> Generated {pdf_path}")
    print(f"--> Generated {pptx_path}")

if __name__ == "__main__":
    months = ["2025-11", "2025-12"]
    for m in months:
        process_month(m)
