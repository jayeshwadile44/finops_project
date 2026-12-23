"""Management deck (PowerPoint), engineering workbook (Excel), summary PDF and CSV."""
import csv
import io
from datetime import date

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

from app.analytics import label

NAVY, INK, MUTED, LINE, PALE = "14213D", "1F2937", "6B7280", "E5E7EB", "F5F7FB"
BLUE, GREEN, ORANGE, WHITE = "2F6FDB", "0E8A63", "C2571A", "FFFFFF"
SERIES = ["2F6FDB", "14A38B", "8B6CE0", "E39B2D", "D9577A", "3AA7D0", "9AA4B5"]
rgb = RGBColor.from_string


def money(value, currency):
    if value is None:
        return "n/a"
    sign = "-" if value < 0 else ""
    return f"{sign}{currency} {abs(value):,.2f}"


def safe(text):
    """Stop spreadsheet programs running a billing label as a formula."""
    text = str(text)
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


# ====================================================================== PowerPoint
def text_box(slide, x, y, w, h, text, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    for i, line in enumerate(text if isinstance(text, list) else [text]):
        p = frame.paragraphs[0] if not i else frame.add_paragraph()
        p.text, p.alignment, p.space_after = line, align, Pt(6)
        p.font.size, p.font.bold, p.font.color.rgb, p.font.name = Pt(size), bold, rgb(color), "Calibri"
    return box


def rect(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def new_slide(deck, title, takeaway, footer):
    slide = deck.slides.add_slide(deck.slide_layouts[5])
    heading = slide.shapes.title
    heading.left, heading.top, heading.width, heading.height = Inches(.6), Inches(.35), Inches(12.1), Inches(.6)
    heading.text = title
    p = heading.text_frame.paragraphs[0]
    p.alignment, p.font.size, p.font.bold, p.font.color.rgb = PP_ALIGN.LEFT, Pt(28), True, rgb(NAVY)
    rect(slide, .6, 1.02, .9, .06, BLUE)
    text_box(slide, .6, 1.18, 12.1, .7, takeaway, 15, MUTED)
    text_box(slide, .6, 7.0, 12.1, .3, footer, 9, MUTED)
    return slide


def card(slide, x, y, w, title, value, note, color=NAVY):
    rect(slide, x, y, w, 1.55, PALE)
    rect(slide, x, y, .06, 1.55, color)
    text_box(slide, x + .15, y + .12, w - .25, .3, title.upper(), 10, MUTED, True)
    text_box(slide, x + .15, y + .45, w - .25, .55, value, 22 if len(value) < 15 else 18, color, True)
    text_box(slide, x + .15, y + 1.08, w - .25, .4, note, 11, MUTED)


def table(slide, x, y, widths, rows, size=12, row_height=.38):
    shape = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)),
                                   Inches(row_height * len(rows)))
    grid = shape.table
    for i, width in enumerate(widths):
        grid.columns[i].width = Inches(width)
    for r, values in enumerate(rows):
        for c, value in enumerate(values):
            cell = grid.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(NAVY if r == 0 else PALE if r % 2 == 0 else WHITE)
            cell.text = str(value)
            p = cell.text_frame.paragraphs[0]
            p.font.size, p.font.bold = Pt(size), r == 0
            p.font.color.rgb = rgb(WHITE if r == 0 else INK)
    return grid


def chart(slide, kind, categories, series, x, y, w, h, legend=False, labels=False):
    data = CategoryChartData()
    data.categories = categories
    for name, values in series:
        data.add_series(name, values)
    frame = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), data).chart
    frame.font.size, frame.font.color.rgb = Pt(11), rgb(INK)
    frame.has_legend = legend
    if legend:
        frame.legend.position, frame.legend.include_in_layout = XL_LEGEND_POSITION.BOTTOM, False
    for i, plotted in enumerate(frame.plots[0].series):
        plotted.format.fill.solid()
        plotted.format.fill.fore_color.rgb = rgb(SERIES[i % len(SERIES)])
    frame.value_axis.has_major_gridlines = True
    frame.value_axis.major_gridlines.format.line.color.rgb = rgb(LINE)
    frame.value_axis.tick_labels.number_format = "#,##0"
    frame.value_axis.tick_labels.number_format_is_linked = False
    if labels:
        plot = frame.plots[0]
        plot.has_data_labels = True
        plot.data_labels.number_format = "#,##0"
        plot.data_labels.number_format_is_linked = False
        plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    return frame


def presentation(data, company="", note="", edition_title="Cloud"):
    k, cur = data["kpis"], data["currency"]
    deck = Presentation()
    deck.slide_width, deck.slide_height = Emu(12192000), Emu(6858000)
    deck.slide_height = Inches(7.5)
    deck.slide_width = Inches(13.333)
    span = f"{k['first']} to {data['end_label']}"
    scope = ", ".join(f"{a}: {b}" for a, b in data["filters"].items()) or "All uploaded costs"
    footer = f"CloudPulse | {span} | {scope} | Figures from uploaded billing files"

    cover = deck.slides.add_slide(deck.slide_layouts[6])
    rect(cover, 0, 0, 13.333, 7.5, NAVY)
    rect(cover, .9, 2.35, 1.2, .08, "5B9BFF")
    text_box(cover, .85, 2.6, 11.5, .9, "Monthly cloud cost review", 44, WHITE, True)
    text_box(cover, .9, 3.65, 11.5, .5, f"{company + ' | ' if company else ''}{edition_title} | {data['end_label']}", 22, "BFD3FF")
    text_box(cover, .9, 6.4, 11.5, .4, f"Review period: {span}. Prepared {date.today():%d %B %Y}.", 13, "BFD3FF")

    change = k["change"]
    trend = ("No earlier month to compare" if change is None else
             f"{'Up' if change > 0 else 'Down'} {money(abs(change), cur)}" + (f" ({abs(k['change_pct']):.1f}%)" if k["change_pct"] is not None else ""))
    slide = new_slide(deck, "Executive summary", data["insights"][0], footer)
    card(slide, .6, 2.0, 2.9, f"Spend in {data['end_label']}", money(k["latest"], cur), trend,
         ORANGE if change and change > 0 else GREEN)
    card(slide, 3.67, 2.0, 2.9, f"Last {k['months']} months", money(k["total"], cur), f"Average {money(k['average'], cur)} a month", BLUE)
    card(slide, 6.74, 2.0, 2.9, "Next month estimate", money(k["forecast"], cur) if k["forecast"] is not None else "Not enough data",
         "Straight-line trend, not a commitment", NAVY)
    card(slide, 9.81, 2.0, 2.9, "Savings to investigate", money(k["save_high"], cur), f"Upper estimate a month; lower {money(k['save_low'], cur)}", GREEN)
    text_box(slide, .6, 3.95, 12, .35, "What management should know", 17, NAVY, True)
    points = data["insights"][1:] + [a["text"] + f" (+{money(a['extra'], cur)})" for a in data["anomalies"][:2]]
    text_box(slide, .6, 4.45, 12, 2.4, ["•  " + p for p in points] + ([f"•  Note from the team: {note}"] if note else []), 14)

    known = [s for s in data["series"] if not s["missing"]]
    takeaway = f"{len(known)} months of billing. " + ("Latest month is above the period average." if k["latest"] > k["average"]
                                                      else "Latest month is at or below the period average.")
    slide = new_slide(deck, f"Billing trend: last {k['months']} months", takeaway, footer)
    chart(slide, XL_CHART_TYPE.COLUMN_CLUSTERED, [s["label"] for s in known], [("Net spend " + cur, [s["total"] for s in known])],
          .6, 1.9, 8.6, 4.9, labels=True)
    rows = [["Month", "Spend", "Change"]]
    before = None
    for s in data["series"][-12:]:
        delta = "-" if s["missing"] or before is None else f"{s['total'] - before:+,.0f}"
        rows.append([s["label"], "No bill" if s["missing"] else f"{s['total']:,.0f}", delta])
        before = s["total"]
    table(slide, 9.5, 2.0, [1.25, 1.1, .9], rows[-7:] if len(rows) <= 7 else [rows[0]] + rows[-12:], 11, .36)

    top = data["services"][:6]
    slide = new_slide(deck, "Where the money goes",
                      f"The top {len(top)} services make up "
                      f"{sum(s['share'] for s in top):.0f}% of {data['end_label']} spend.", footer)
    others = [sum((s["values"][i] or 0) for s in data["services"][6:]) for i, m in enumerate(data["period"])]
    keep = [i for i, s in enumerate(data["series"]) if not s["missing"]]
    stacked = [(s["name"][:34], [s["values"][i] for i in keep]) for s in top]
    if any(others):
        stacked.append(("Other services", [others[i] for i in keep]))
    chart(slide, XL_CHART_TYPE.COLUMN_STACKED, [s["label"] for s in known], stacked, .6, 1.9, 7.4, 4.95, legend=True)
    table(slide, 8.2, 2.0, [3.3, .9, .65], [["Service", cur, "Share"]] +
          [[s["name"][:44], f"{s['latest']:,.0f}", f"{s['share']:.0f}%"] for s in top], 11, .5)

    movers = data["movers"][:6]
    if movers:
        slide = new_slide(deck, "What changed this month", data["insights"][2] if len(data["insights"]) > 2 else data["insights"][0], footer)
        table(slide, .6, 2.0, [5.0, 1.9, 1.9, 1.9, 1.4], [["Service", "Previous month", data["end_label"], "Change", "Change %"]] +
              [[m["name"][:55], f"{m['previous']:,.2f}", f"{m['latest']:,.2f}", f"{m['change']:+,.2f}",
                "new" if m["change_pct"] is None else f"{m['change_pct']:+.1f}%"] for m in movers], 13, .46)
        if data["anomalies"]:
            text_box(slide, .6, 5.45, 12, .35, "Unusual against history", 15, ORANGE, True)
            text_box(slide, .6, 5.85, 12, 1.0, ["•  " + a["text"] + f": {money(a['latest'], cur)} against a usual {money(a['usual'], cur)}"
                                                for a in data["anomalies"][:2]], 13)

    if len(data["clouds"]) > 1:
        slide = new_slide(deck, "Cost by cloud provider", "Each provider's share of the latest month and its trend.", footer)
        names = [c["name"] for c in data["clouds"]]
        chart(slide, XL_CHART_TYPE.COLUMN_CLUSTERED, [s["label"] for s in known],
              [(n, [s["clouds"].get(n, 0) for s in known]) for n in names], .6, 1.9, 8.8, 4.95, legend=True)
        table(slide, 9.7, 2.0, [1.3, 1.6], [["Cloud", cur]] + [[c["name"], f"{c['value']:,.0f}"] for c in data["clouds"]], 13, .45)

    budget = k["budget"]
    slide = new_slide(deck, "Business impact", "What the current run rate means if nothing changes.", footer)
    card(slide, .6, 2.0, 3.9, "Annualised run rate", money(k["annual"], cur), f"{data['end_label']} x 12", BLUE)
    card(slide, 4.72, 2.0, 3.9, "Possible yearly saving", money(k["save_low"] * 12, cur),
         f"Up to {money(k['save_high'] * 12, cur)} if every review succeeds", GREEN)
    if budget:
        gap = k["latest"] - budget
        card(slide, 8.84, 2.0, 3.9, "Against monthly budget", money(abs(gap), cur),
             f"{'Over' if gap > 0 else 'Under'} a budget of {money(budget, cur)}", ORANGE if gap > 0 else GREEN)
    else:
        card(slide, 8.84, 2.0, 3.9, "Committed in action plan", money(k["planned"], cur), f"Per month. {k['done']} actions done.", NAVY)
    teams = [t for t in data["teams"] if t["name"] != "Unallocated"]
    where = data["teams"] if teams else data["projects"]
    text_box(slide, .6, 3.95, 6, .35, "Cost ownership by " + ("team" if teams else "account or project"), 15, NAVY, True)
    table(slide, .6, 4.4, [3.6, 1.6], [["Owner", cur]] + [[t["name"][:40], f"{t['value']:,.0f}"] for t in where[:5]], 12, .38)
    text_box(slide, 6.4, 3.95, 6.3, .35, "Risks if not addressed", 15, NAVY, True)
    risks = []
    if change and change > 0:
        risks.append(f"Repeating this month's increase would add about {money(change * 12, cur)} over a year.")
    if data["anomalies"]:
        risks.append(f"{len(data['anomalies'])} service(s) are running well above their usual level.")
    if not teams:
        risks.append("Costs are not tagged to teams, so accountability is unclear.")
    risks += data["warnings"][:2]
    text_box(slide, 6.4, 4.4, 6.3, 2.4, ["•  " + r for r in risks] or ["•  No material risk flagged from billing data."], 13)

    top_actions = [a for a in data["actions"] if a["status"] != "Dismissed"][:5]
    slide = new_slide(deck, "Decisions and plan for next month", "Approve owners for the highest-value reviews.", footer)
    table(slide, .6, 2.0, [4.2, 3.4, 1.0, 1.9, 1.6], [["Action", "Service (account / project)", "Priority", f"Saving / month ({cur})", "Status"]] +
          [[a["title"], f"{a['service'][:40]} ({a['project'][:24]})", a["priority"], f"{a['save_low']:,.0f} to {a['save_high']:,.0f}", a["status"]]
           for a in top_actions], 12, .5)
    text_box(slide, .6, 5.35, 12, 1.4, ["Asked of management:",
             "•  Name an owner and due date for each High priority action.",
             "•  Agree a monthly budget and review progress at the next meeting."], 14)
    slide.notes_slide.notes_text_frame.text = ("Savings are planning ranges from rules applied to billed cost. They are not "
                                               "measured from resource usage and must be confirmed by engineers.")
    out = io.BytesIO()
    deck.save(out)
    return out.getvalue()


# ====================================================================== Excel
HEAD = PatternFill("solid", fgColor=NAVY)
INPUT = PatternFill("solid", fgColor="FFF7E0")
EDGE = Border(bottom=Side(style="thin", color=LINE))


def sheet_table(ws, start, headers, rows, widths, money_cols=(), wrap=()):
    for c, title in enumerate(headers, 1):
        cell = ws.cell(start, c, title)
        cell.fill, cell.font = HEAD, Font(bold=True, color=WHITE)
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    for r, values in enumerate(rows, start + 1):
        for c, value in enumerate(values, 1):
            if isinstance(value, str) and not value.startswith("=FORMULA:"):
                value = safe(value)
            elif isinstance(value, str):
                value = "=" + value[9:]
            cell = ws.cell(r, c, value)
            cell.border = EDGE
            cell.alignment = Alignment(vertical="top", wrap_text=c in wrap)
            if c in money_cols:
                cell.number_format = '#,##0.00;[Red]-#,##0.00'
    for c, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(c)].width = width


def title_rows(ws, title, subtitle):
    ws["A1"], ws["A2"] = title, subtitle
    ws["A1"].font = Font(bold=True, size=16, color=NAVY)
    ws["A2"].font = Font(color=MUTED)
    ws.sheet_view.showGridLines = False


def workbook(data, rows, company="", edition_title="Cloud"):
    k, cur = data["kpis"], data["currency"]
    book = Workbook()
    summary = book.active
    summary.title = "Summary"
    actions = book.create_sheet("Action items")
    steps = book.create_sheet("How to fix")
    monthly = book.create_sheet("Monthly by service")
    unusual = book.create_sheet("Anomalies")
    detail = book.create_sheet("Cost lines")
    notes = book.create_sheet("Notes")

    headers = ["ID", "Priority", "Cloud", "Account / project", "Service", "Issue found", "Recommended action",
               f"Monthly cost ({cur})", "Target cut %", f"Planned saving ({cur})", f"Saving low ({cur})",
               f"Saving high ({cur})", "Effort", "Risk", "Suggested owner", "Assignee", "Due date", "Status", "Notes"]
    body = []
    for i, a in enumerate(data["actions"], 1):
        r = i + 3
        body.append([f"A{i:03d}", a["priority"], a["provider"], a["project"], a["service"], a["issue"], a["title"],
                     a["cost"], a["target"] / 100, f"=FORMULA:H{r}*I{r}", a["save_low"], a["save_high"], a["effort"], a["risk"],
                     a["owner_role"], a["assignee"], a["due"], a["status"], a["note"]])
    title_rows(actions, "Action items", "Yellow cells are for your team to fill in. Planned saving recalculates from the target %.")
    sheet_table(actions, 3, headers, body, [7, 9, 8, 22, 30, 48, 34, 16, 12, 17, 15, 15, 9, 9, 18, 16, 13, 13, 30],
                money_cols=(8, 10, 11, 12), wrap=(4, 5, 6, 7, 19))
    last = max(4, 3 + len(body))
    for r in range(4, 4 + len(body)):
        actions.cell(r, 9).number_format = "0%"
        for c in (9, 16, 17, 18, 19):
            actions.cell(r, c).fill = INPUT
    choices = DataValidation(type="list", formula1='"Open,Planned,In progress,Done,Dismissed"', allow_blank=False)
    share = DataValidation(type="decimal", operator="between", formula1="0", formula2="0.8")
    actions.add_data_validation(choices)
    actions.add_data_validation(share)
    choices.add(f"R4:R{last}")
    share.add(f"I4:I{last}")
    actions.freeze_panes = "F4"
    actions.auto_filter.ref = f"A3:S{last}"

    title_rows(steps, "How to fix", "One block per action. Run commands read-only first and confirm with the owner before changing anything.")
    how = []
    for i, a in enumerate(data["actions"], 1):
        how.append([f"A{i:03d}", a["service"], a["why"], "\n".join(f"{n}. {s}" for n, s in enumerate(a["steps"], 1)),
                    a["command"], a["verify"]])
    sheet_table(steps, 3, ["ID", "Service", "Why it costs", "Steps", "Starting command", "How to verify the saving"], how,
                [7, 30, 40, 75, 60, 40], wrap=(2, 3, 4, 5, 6))
    steps.freeze_panes = "B4"

    known = [(i, s) for i, s in enumerate(data["series"]) if not s["missing"]]
    n = len(known)
    title_rows(monthly, "Monthly by service", f"Net cost in {cur}. Totals and change are live formulas.")
    body = []
    for row_no, s in enumerate(data["services"], 4):
        first_col, last_col = get_column_letter(2), get_column_letter(1 + n)
        change = f"=FORMULA:{last_col}{row_no}-{get_column_letter(n)}{row_no}" if n > 1 else "n/a"
        body.append([s["name"]] + [s["values"][i] for i, _ in known] +
                    [f"=FORMULA:SUM({first_col}{row_no}:{last_col}{row_no})", change])
    total_row = 4 + len(body)
    body.append(["Total"] + [f"=FORMULA:SUM({get_column_letter(c)}4:{get_column_letter(c)}{total_row - 1})"
                             for c in range(2, n + 3)] + [""])
    sheet_table(monthly, 3, ["Service"] + [s["label"] for _, s in known] + ["Period total", "Last change"], body,
                [45] + [14] * (n + 2), money_cols=tuple(range(2, n + 4)))
    for c in range(1, n + 4):
        monthly.cell(total_row, c).font = Font(bold=True)
    monthly.freeze_panes = "B4"

    title_rows(summary, f"Engineering cost report | {company or edition_title}",
               f"{k['first']} to {data['end_label']} | {cur} | Prepared {date.today():%d %b %Y}")
    stats = [["Latest month spend", f"=FORMULA:'Monthly by service'!{get_column_letter(1 + n)}{total_row}"],
             ["Spend over the period", f"=FORMULA:'Monthly by service'!{get_column_letter(2 + n)}{total_row}"],
             ["Change from previous month", k["change"] if k["change"] is not None else "n/a"],
             ["Planned saving per month", f"=FORMULA:SUMIFS('Action items'!J4:J{last},'Action items'!R4:R{last},\"Planned\")"
                                          f"+SUMIFS('Action items'!J4:J{last},'Action items'!R4:R{last},\"In progress\")"],
             ["Saving range, low", f"=FORMULA:SUMIFS('Action items'!K4:K{last},'Action items'!R4:R{last},\"<>Dismissed\")"],
             ["Saving range, high", f"=FORMULA:SUMIFS('Action items'!L4:L{last},'Action items'!R4:R{last},\"<>Dismissed\")"],
             ["High priority actions", f"=FORMULA:COUNTIF('Action items'!B4:B{last},\"High\")"],
             ["Actions done", f"=FORMULA:COUNTIF('Action items'!R4:R{last},\"Done\")"]]
    sheet_table(summary, 4, ["Measure", "Value"], stats, [38, 22])
    for r in range(5, 11):
        summary.cell(r, 2).number_format = '#,##0.00;[Red]-#,##0.00'
    summary["A14"] = "Key findings"
    summary["A14"].font = Font(bold=True, color=NAVY)
    for r, line in enumerate(data["insights"] + data["warnings"], 15):
        summary.cell(r, 1, safe(line))
    if n:
        bars = BarChart()
        bars.title, bars.height, bars.width, bars.legend = f"Monthly spend ({cur})", 7.5, 17, None
        bars.add_data(Reference(monthly, min_col=2, max_col=1 + n, min_row=total_row), from_rows=True, titles_from_data=False)
        bars.set_categories(Reference(monthly, min_col=2, max_col=1 + n, min_row=3))
        bars.x_axis.delete = bars.y_axis.delete = False
        summary.add_chart(bars, "D4")

    title_rows(unusual, "Anomalies", "Services at least 25% above their earlier average in this period.")
    sheet_table(unusual, 3, ["Severity", "Service", f"Latest ({cur})", f"Usual ({cur})", f"Extra ({cur})", "What happened"],
                [[a["severity"], a["service"], a["latest"], a["usual"], a["extra"], a["text"]] for a in data["anomalies"]]
                or [["-", "None found", 0, 0, 0, "-"]], [10, 45, 16, 16, 16, 70], money_cols=(3, 4, 5))

    months = {s["month"] for _, s in known}
    grouped = {}
    for r in rows:
        if r["usage_date"][:7] in months and all(r.get(a) == b for a, b in data["filters"].items()):
            key = (r["usage_date"][:7], r["provider"], r["project"], r["service"], r["sku"], r["region"], r["team"])
            item = grouped.setdefault(key, [0.0, 0.0])
            item[0] += float(r["cost"])
            item[1] += float(r["credits"])
    lines = [list(k_) + [round(v[0], 6), round(v[1], 6)] for k_, v in sorted(grouped.items())][:50000]
    title_rows(detail, "Cost lines", "Monthly totals per workload, for pivot tables."
               + (" First 50,000 lines shown." if len(grouped) > 50000 else ""))
    sheet_table(detail, 3, ["Month", "Cloud", "Account / project", "Service", "SKU", "Region", "Team", f"Cost ({cur})", f"Credits ({cur})"],
                lines, [10, 8, 26, 40, 40, 16, 16, 16, 16], money_cols=(8, 9))
    detail.auto_filter.ref = f"A3:I{max(4, 3 + len(lines))}"
    detail.freeze_panes = "A4"

    title_rows(notes, "How to read this workbook", "")
    for r, line in enumerate(["Figures come only from the billing files uploaded to CloudPulse.",
                              "Savings ranges are planning assumptions by service type, not measured from resource usage.",
                              "Check utilisation, commitments and service levels before changing anything.",
                              "Status and notes typed here are not sent back to the dashboard. Update the dashboard too."], 3):
        notes.cell(r, 1, line)
    notes.column_dimensions["A"].width = 110
    for ws in book.worksheets:
        ws.page_setup.orientation, ws.page_setup.fitToHeight = "landscape", 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


# ====================================================================== PDF and CSV
def pdf(data, company=""):
    k, cur = data["kpis"], data["currency"]
    doc = FPDF()
    doc.add_page()
    latin = lambda s: str(s).encode("latin-1", "replace").decode("latin-1")

    def line(text, size=10, style="", h=6):
        doc.set_font("Helvetica", style, size)
        doc.multi_cell(0, h, latin(text), new_x="LMARGIN", new_y="NEXT")

    line(f"Cloud cost summary {company}".strip(), 16, "B", 9)
    line(f"{k['first']} to {data['end_label']} | {cur}")
    for text in data["insights"]:
        line("- " + text)
    for heading, rows in (("Monthly spend", [(s["label"], "No bill" if s["missing"] else f"{s['total']:,.2f}") for s in data["series"]]),
                          ("Top services", [(s["name"][:70], f"{s['latest']:,.2f}") for s in data["services"][:10]]),
                          ("Priority actions", [(f"{a['priority']}: {a['title']} ({a['service'][:40]})", f"{a['save_high']:,.2f}")
                                                for a in data["actions"][:8]])):
        doc.ln(3)
        line(heading, 12, "B", 8)
        doc.set_font("Helvetica", size=9)
        for name, value in rows:
            doc.cell(155, 6, latin(name), border="B")
            doc.cell(0, 6, latin(value), border="B", align="R", new_x="LMARGIN", new_y="NEXT")
    return bytes(doc.output())


def csv_file(data):
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["service", "currency"] + data["period"])
    for s in data["services"]:
        writer.writerow([safe(s["name"]), data["currency"]] + ["" if v is None else v for v in s["values"]])
    return out.getvalue().encode("utf-8-sig")
