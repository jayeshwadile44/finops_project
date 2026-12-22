"""Launch the local dashboard, optionally using isolated synthetic statements."""
import argparse
import calendar
import os
from pathlib import Path

from fpdf import FPDF


def sample(month, costs):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    total = sum(costs)
    name = calendar.month_name[month]
    lines = [
        "Synthetic AWS statement for demonstration only",
        "Account number: 000000000000", f"Statement Number: DEMO{month}",
        f"Statement Date: {name} {calendar.monthrange(2026, month)[1]}, 2026",
        f"billing period {name} 1 - {name} {calendar.monthrange(2026, month)[1]}, 2026",
        f"Total for this statement in USD USD {total:.2f}",
        f"000 INR {total * 85:,.2f}", "1 USD = 85.00 INR", "Detail"
    ]
    for label, cost in zip(["Elastic Compute Cloud", "Simple Storage Service", "Virtual Private Cloud",
                            "CloudWatch", "Relational Database Service"], costs, strict=True):
        base = round(cost / 1.18, 2)
        lines.extend([f"Amazon {label} USD {cost:.2f}", f"Charges USD {base:.2f}", f"GST USD {cost-base:.2f}"])
    for line in lines:
        pdf.cell(0, 8, line, new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def demo():
    from app.main import CloudPulseApp, available
    from app.utils.config import Config
    for month, costs in enumerate([(120, 55, 35, 10, 60), (130, 60, 45, 15, 65),
                                   (180, 65, 48, 18, 70), (160, 70, 45, 12, 75)], 1):
        key = f"2026-{month:02d}"
        folder = Path(Config.INPUT_DIR) / key if month < 4 else Path("runtime/samples")
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"demo-{key}.pdf"
        if not path.exists():
            path.write_bytes(sample(month, costs))
        if month < 4 and key not in available():
            CloudPulseApp().process_month(key)


if __name__ == "__main__":
    import uvicorn
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if not Path("frontend/dist/index.html").exists():
        parser.error("Run npm --prefix frontend run build first.")
    if args.demo:
        os.environ.update(INPUT_DIR="runtime/demo/cloudpulse/input", OUTPUT_DIR="runtime/demo/cloudpulse/output",
                          FINOPS_DEMO="1", KNOWLEDGE_BASE="runtime/demo/cloudpulse/history.json")
        demo()
    uvicorn.run("backend.main:app", host="127.0.0.1", port=args.port)
