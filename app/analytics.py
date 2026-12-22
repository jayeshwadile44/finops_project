"""Cost attribution on a stable workload key, using signed credits."""
from collections import defaultdict
from decimal import Decimal

from app.optimization import opportunities, category

DIMENSIONS = ("provider", "family", "project", "service", "sku", "region", "team", "unit")
ZERO = Decimal(0)


def aggregate(rows):
    cost = credit = ZERO
    units = defaultdict(Decimal)
    for row in rows:
        cost += Decimal(row["cost"])
        credit += Decimal(row["credits"])
        units[row["unit"]] += Decimal(row["quantity"])
    return dict(cost=cost, credits=credit, net=cost+credit, usage=dict(units))


def grouped(rows, dimension):
    result = defaultdict(list)
    for r in rows:
        result[r[dimension]].append(r)
    return sorted([dict(name=k, **aggregate(v)) for k,v in result.items()],
                  key=lambda r:r["net"], reverse=True)


def drivers(previous, current):
    def workloads(rows):
        groups = defaultdict(list)
        for r in rows:
            groups[tuple(r[d] for d in DIMENSIONS)].append(r)
        return {key:aggregate(values) for key,values in groups.items()}

    before, after = workloads(previous), workloads(current)
    effects = dict(volume=ZERO, rate=ZERO, credits=ZERO, added=ZERO, removed=ZERO, other=ZERO)
    changes = []
    for key in sorted(before.keys() | after.keys()):
        a, b = before.get(key), after.get(key)
        if a is None:
            effects["added"] += b["net"]
        elif b is None:
            effects["removed"] -= a["net"]
        else:
            effects["credits"] += b["credits"]-a["credits"]
            x, y = a["usage"][key[-1]], b["usage"][key[-1]]
            delta = b["cost"]-a["cost"]
            if x > 0 and y > 0 and key[-1] != "unknown":
                volume = (y-x)*a["cost"]/x
                effects["volume"] += volume
                effects["rate"] += delta-volume
            else:
                effects["other"] += delta
        old = a["net"] if a else ZERO
        new = b["net"] if b else ZERO
        changes.append({**dict(zip(DIMENSIONS,key)), "before":old, "after":new,"change":new-old})
    return dict(effects=effects, workloads=sorted(changes,key=lambda x:abs(x["change"]),reverse=True)[:20])


def summarize(rows, group, start, end, filters, analyst, username="owner"):
    portfolio=grouped([r for r in rows if (not start or start<=r["usage_date"][:7]) and
                       (not end or end>=r["usage_date"][:7])], "provider")
    currency=rows[0]["currency"] if rows else "USD"
    if filters.get("provider"):
        rows=[r for r in rows if r["provider"]==filters["provider"]]
    for row in rows:
        row["family"]=category(row["service"])
    months = sorted({r["usage_date"][:7] for r in rows})
    options = {key:sorted({r[key] for r in rows}) for key in DIMENSIONS}
    result = dict(months=months, options=options, currency=currency,portfolio=portfolio)
    selected = [r for r in rows if all(not value or r[k]==value for k,value in filters.items())
                and (not start or start<=r["usage_date"][:7]) and (not end or end>=r["usage_date"][:7])]
    by_month = defaultdict(list)
    for r in selected:
        by_month[r["usage_date"][:7]].append(r)
    periods = [m for m in months if (not start or m>=start) and (not end or m<=end)]
    series = [dict(name=m,**aggregate(by_month[m])) for m in periods]
    for point in series:
        point["clouds"]={r["name"]:r["net"] for r in grouped(by_month[point["name"]],"provider")}
    result.update(clouds=grouped(selected,"provider"),total=aggregate(selected), series=series, groups=grouped(selected,group),
                  daily=sorted(grouped(selected,"usage_date"),key=lambda v:v["name"]),
                  allocation=grouped(selected,"team"), services=grouped(selected,"service"),
                  unallocated=aggregate(r for r in selected if r["team"]=="Unallocated")["net"])
    result["families"] = [
        {"name":f, "clouds":{r["name"]:r["net"] for r in grouped([r for r in selected if r["family"]==f], "provider")}}
        for f in sorted({r["family"] for r in selected})
    ]
    result["coverage"]={m:sorted({r["provider"] for r in rows if r["usage_date"].startswith(m)}) for m in periods}
    if periods and analyst:
        result["opportunities"]=opportunities(by_month[periods[-1]],by_month[periods[-2]] if len(periods)>1 else [],username)
    if len(periods)>=2 and analyst:
        result["drivers"]=drivers(by_month[periods[-2]], by_month[periods[-1]])
    return result
