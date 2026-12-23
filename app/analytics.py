"""Month-on-month analysis of cost rows. Missing months stay missing; they are never counted as zero."""
import calendar
from collections import defaultdict
from datetime import date

from app.advisor import actionable, category, playbook
from app.billing import item_id

FILTERS = ("provider", "project", "service", "family", "region", "team")


def shift(month, delta):
    year, number = map(int, month.split("-"))
    index = year * 12 + number - 1 + delta
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def label(month):
    return f"{calendar.month_abbr[int(month[5:])]} {month[:4]}"


def net(row):
    return float(row["cost"]) + float(row["credits"])


def totals(rows, key):
    out = defaultdict(float)
    for r in rows:
        out[r[key]] += net(r)
    return out


def ranked(mapping):
    return [dict(name=k, value=round(v, 2)) for k, v in sorted(mapping.items(), key=lambda kv: -kv[1])]


def percent(new, old):
    return round((new - old) / old * 100, 1) if old and old > 0 else None


def forecast(points):
    """Straight-line fit through the known months (x, y). None with fewer than three."""
    if len(points) < 3:
        return None
    n = len(points)
    mx = sum(x for x, _ in points) / n
    my = sum(y for _, y in points) / n
    spread = sum((x - mx) ** 2 for x, _ in points)
    slope = sum((x - mx) * (y - my) for x, y in points) / spread
    return round(max(0.0, my + slope * (max(x for x, _ in points) + 1 - mx)), 2)


def partial_month(rows, month):
    """True when daily data stops well before the end of the month."""
    days = {int(r["usage_date"][8:]) for r in rows if r["usage_date"].startswith(month)}
    if len(days) < 2:
        return False
    year, number = map(int, month.split("-"))
    return max(days) < calendar.monthrange(year, number)[1] - 2


def analyze(rows, saved=None, end=None, window=6, filters=None, analyst=True, budget=0, currency="USD"):
    saved, filters = saved or {}, {k: v for k, v in (filters or {}).items() if v}
    for r in rows:
        r["family"] = category(r["service"])
    options = {k: sorted({r[k] for r in rows}) for k in FILTERS}
    all_months = sorted({r["usage_date"][:7] for r in rows})
    selected = [r for r in rows if all(r[k] == v for k, v in filters.items())]
    result = dict(months=all_months, options=options, filters=filters, currency=currency, window=window, empty=True)
    if not all_months:
        return result
    end = end if end in all_months else all_months[-1]
    first = max(shift(end, 1 - window), all_months[0])
    period = [first]
    while period[-1] < end:
        period.append(shift(period[-1], 1))
    by_month = defaultdict(list)
    for r in selected:
        by_month[r["usage_date"][:7]].append(r)
    loaded = set(all_months)
    present = [m for m in period if m in loaded]
    current = by_month[end]
    previous_month = shift(end, -1)
    has_previous = previous_month in loaded
    previous = by_month[previous_month] if has_previous else []
    total_now = sum(map(net, current))
    total_before = sum(map(net, previous)) if has_previous else None

    series = []
    for m in period:
        items = by_month[m]
        ok = m in loaded
        series.append(dict(month=m, label=label(m), missing=not ok,
                           total=round(sum(map(net, items)), 2) if ok else None,
                           credits=round(sum(float(r["credits"]) for r in items), 2) if ok else None,
                           services={k: round(v, 2) for k, v in totals(items, "service").items()},
                           clouds={k: round(v, 2) for k, v in totals(items, "provider").items()}))
    window_total = sum(s["total"] or 0 for s in series)

    per_service = defaultdict(dict)
    for s in series:
        if not s["missing"]:
            for name, value in s["services"].items():
                per_service[name][s["month"]] = value
    services = []
    for name, values in per_service.items():
        latest = values.get(end, 0.0)
        before = values.get(previous_month, 0.0) if has_previous else None
        services.append(dict(name=name, family=category(name), values=[values.get(m, 0.0) if m in loaded else None for m in period],
                             latest=round(latest, 2), previous=None if before is None else round(before, 2),
                             change=None if before is None else round(latest - before, 2),
                             change_pct=None if before is None else percent(latest, before),
                             total=round(sum(values.values()), 2),
                             share=round(latest / total_now * 100, 1) if total_now > 0 else 0))
    services.sort(key=lambda s: (-s["latest"], -s["total"]))

    anomalies = []
    floor = max(1.0, total_now * 0.01)
    for s in services:
        history = [s["values"][i] for i, m in enumerate(period) if m < end and m in loaded]
        if not history or not actionable(s["name"]):
            continue
        usual = sum(history) / len(history)
        extra = s["latest"] - usual
        if extra >= floor and (usual == 0 or extra / usual >= 0.25):
            anomalies.append(dict(service=s["name"], latest=s["latest"], usual=round(usual, 2), extra=round(extra, 2),
                                  pct=percent(s["latest"], usual),
                                  severity="High" if extra >= max(10.0, total_now * 0.05) else "Medium",
                                  text=(f"{s['name']} is new in {label(end)}" if usual == 0 else
                                        f"{s['name']} is {extra / usual * 100:.0f}% above its {len(history)}-month average")))
    anomalies.sort(key=lambda a: -a["extra"])

    points = [(i, s["total"]) for i, s in enumerate(series) if not s["missing"]]
    partial = partial_month(selected, end)
    predicted = None if partial else forecast(points[-6:])
    warnings = []
    if partial:
        warnings.append(f"{label(end)} looks incomplete (daily data stops early), so month-on-month figures understate it.")
    gaps = [label(s["month"]) for s in series if s["missing"]]
    if gaps:
        warnings.append("No bill uploaded for " + ", ".join(gaps) + ". Upload it for a complete trend.")
    providers = {s["month"]: tuple(sorted(s["clouds"])) for s in series if not s["missing"]}
    if len(set(providers.values())) > 1 and "provider" not in filters:
        warnings.append("Not every month has the same clouds uploaded. A missing file can look like a saving.")
    if len(present) < window:
        warnings.append(f"{len(present)} of {window} months available. Upload older bills for a full review.")

    actions = []
    if analyst:
        spend, was = defaultdict(float), defaultdict(float)
        for r in current:
            spend[(r["provider"], r["project"], r["service"])] += net(r)
        for r in previous:
            was[(r["provider"], r["project"], r["service"])] += net(r)
        unusual = {a["service"] for a in anomalies}
        for (provider, project, service), cost in spend.items():
            if cost <= 0 or not actionable(service):
                continue
            key = item_id(provider, project, service)
            play = playbook(service, provider)
            state = saved.get(key, {})
            target = state.get("target", play["low_pct"])
            high = cost * play["high_pct"] / 100
            before = was.get((provider, project, service)) if has_previous else None
            growth = percent(cost, before) if before else None
            priority = ("High" if (high >= max(1.0, total_now * 0.05)) or (service in unusual and high >= floor * .2)
                        else "Medium" if high >= max(0.5, total_now * 0.01) else "Low")
            rise = "" if before is None else (" It is new this month." if not before else
                                             f" It was {before:,.2f} the month before ({growth:+.1f}%).")
            actions.append(dict(item=key, provider=provider, project=project, service=service, **play,
                                issue=f"{service} cost {currency} {cost:,.2f} in {label(end)}, "
                                      f"{cost / total_now * 100 if total_now > 0 else 0:.1f}% of spend.{rise}",
                                cost=round(cost, 2), previous=None if before is None else round(before, 2),
                                save_low=round(cost * play["low_pct"] / 100, 2), save_high=round(high, 2),
                                priority=priority, status=state.get("status", "Open"), target=target,
                                planned=round(cost * target / 100, 2), assignee=state.get("assignee", ""),
                                due=state.get("due", ""), note=state.get("note", "")))
        actions.sort(key=lambda a: ({"High": 0, "Medium": 1, "Low": 2}[a["priority"]], -a["save_high"], -a["cost"]))

    active = [a for a in actions if a["status"] != "Dismissed"]
    movers = sorted((s for s in services if s["change"]), key=lambda s: -abs(s["change"]))[:8]
    change = None if total_before is None else total_now - total_before
    insights = []
    if change is None:
        insights.append(f"Spend for {label(end)} was {currency} {total_now:,.2f}. Upload {label(previous_month)} to compare.")
    else:
        direction = "up" if change > 0 else "down"
        pct = percent(total_now, total_before)
        insights.append(f"Spend for {label(end)} was {currency} {total_now:,.2f}, {direction} {currency} {abs(change):,.2f}"
                        + (f" ({abs(pct):.1f}%)" if pct is not None else "") + f" on {label(previous_month)}.")
    if services and total_now > 0:
        insights.append(f"{services[0]['name']} is the largest service at {services[0]['share']:.0f}% of the latest month.")
    if movers and change:
        same = [m for m in movers if (m["change"] > 0) == (change > 0)]
        if same:
            insights.append(f"The biggest driver was {same[0]['name']} ({same[0]['change']:+,.2f}).")
    if active:
        insights.append(f"Reviewing the listed actions could reduce monthly spend by roughly {currency} "
                        f"{sum(a['save_low'] for a in active):,.0f} to {sum(a['save_high'] for a in active):,.0f}.")

    result.update(
        empty=not selected, end=end, end_label=label(end), period=period, series=series, services=services,
        movers=movers, anomalies=anomalies, actions=actions, warnings=warnings, insights=insights,
        clouds=ranked(totals(current, "provider")), families=ranked(totals(current, "family")),
        regions=ranked(totals(current, "region")), teams=ranked(totals(current, "team")),
        projects=ranked(totals(current, "project")),
        daily=[dict(day=k, value=round(v, 2)) for k, v in sorted(totals(
            [r for m in present for r in by_month[m]], "usage_date").items())],
        has_daily=len({r["usage_date"] for r in current}) > 1,
        kpis=dict(latest=round(total_now, 2), previous=None if total_before is None else round(total_before, 2),
                  change=None if change is None else round(change, 2),
                  change_pct=None if total_before is None else percent(total_now, total_before),
                  total=round(window_total, 2), average=round(window_total / len(present), 2) if present else 0,
                  credits=round(sum(float(r["credits"]) for r in current), 2), forecast=predicted,
                  annual=round(total_now * 12, 2), budget=budget,
                  save_low=round(sum(a["save_low"] for a in active), 2),
                  save_high=round(sum(a["save_high"] for a in active), 2),
                  planned=round(sum(a["planned"] for a in actions if a["status"] in ("Planned", "In progress")), 2),
                  done=sum(a["status"] == "Done" for a in actions), months=len(present),
                  first=label(present[0]) if present else label(first)))
    return result
