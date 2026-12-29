"""Scoring of the simulated rules, plan decisions 6 to 26. Every constant comes from config/assumptions.yaml.

Fill rates are always reported next to average stock. Stock and lead times are simulated.
"""
import numpy as np
import pandas as pd

from demand import LEVELS, actual_demand
from inventory_sim import run, to_frame
from stock_policy import RULES, policy

KEY = ["rule", "epi_year", "lead_time", "product", "level"]
SUMS = ["demand", "supplied", "short", "stockout_weeks", "division_weeks", "average_stock", "closing_stock_end"]
RANGE, RMSE, SIMPLE = RULES[0], RULES[1], RULES[2:]


def kpi(sim, cfg, drop=None):
    """One row per rule, year, lead time, product, level and division, plus the national total. drop: demand weeks left out, by lead time."""
    if drop:
        gone = pd.MultiIndex.from_tuples([(lead, pd.Timestamp(w)) for lead, weeks in drop.items() for w in weeks])
        sim = sim[~pd.MultiIndex.from_arrays([sim.lead_time, sim.order_week]).isin(gone)]
    sim = sim.sort_values("order_week").assign(stockout=lambda s: s.short > cfg["scoring"]["stockout_threshold"]["value"])
    t = sim.groupby([*KEY, "division"], as_index=False).agg(demand=("demand", "sum"), supplied=("supplied", "sum"), short=("short", "sum"), stockout_weeks=("stockout", "sum"),
                                                          division_weeks=("stockout", "size"), average_stock=("closing_stock", "mean"), closing_stock_end=("closing_stock", "last"), stock_weeks=("closing_stock", "sum"))
    t = pd.concat([t, t.groupby(KEY, as_index=False)[[*SUMS, "stock_weeks"]].sum().assign(division="National")], ignore_index=True)
    c = cfg["cost"]
    for case in LEVELS:
        price = t["product"].map({"saline": c["saline_mrp"]["value"], "ors": c["ors_price"]["value"], "repellent": c["repellent_price"][case]})
        suffix = "" if case == "base" else f"_{case}_cost"
        t["holding_cost" + suffix] = t.stock_weeks * price * c["holding_rate"][case]
        t["shortage_cost" + suffix] = t.short * price * c["shortage_premium"][case]
    return t.assign(fill_rate=t.supplied / t.demand, service_level_reached=1 - t.stockout_weeks / t.division_weeks).drop(columns="stock_weeks")


def pick(block, product, level="base"):
    """The block cut to one product and level, so a matching run is quick."""
    keep = (block["series"].get_level_values("product") == product) & (block["series"].get_level_values("level") == level)
    return {**block, "series": block["series"][keep], "start": block["start"][keep], **{c: block[c][:, keep] for c in ("demand_lr", "ss", "ss_correlated", "demand")}}


def stock(block, z_ratio, weeks=None):
    """National closing stock on hand, averaged over the weeks of the block, or over those marked in weeks."""
    closing = run(block, z_ratio)["closing_stock"].sum(axis=1)
    return closing.mean() if weeks is None else closing[weeks].mean()


def solve(block, target, z_max, service_z, weeks=None):
    """z between 0 and z_max whose average stock is closest to target. Stock only, never service."""
    low, high = 0.0, float(z_max)
    if target <= stock(block, 0, weeks): return 0.0
    if target >= stock(block, high / service_z, weeks): return high
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if stock(block, mid / service_z, weeks) < target else (low, mid)
    return (low + high) / 2


def matched(blocks, cfg, months=None):
    """KPIs at matched stock in the test year, for both references, both lead times and each number of opening weeks.

    months=(first, last) matches on the stock of those months only, at the base opening stock. KPIs still cover every week.
    """
    test, service_z = cfg["forecast"]["test_year"]["value"], cfg["inventory"]["service_z"]["value"]
    opening, s = cfg["inventory"]["opening_stock"], cfg["scoring"]
    by = {(b["rule"], b["lead_time"]): b for b in blocks if b["epi_year"] == test}
    out = []
    for lead in sorted({k[1] for k in by}):
        span = None if months is None else by[RANGE, lead]["weeks"].month.to_series().between(*months).to_numpy()
        for weeks in sorted({opening[x] for x in LEVELS}) if months is None else [opening["base"]]:
            for product in by[RANGE, lead]["series"].get_level_values("product").unique():
                cut = {rule: pick(by[rule, lead], product) for rule in RULES}
                cut = {rule: {**b, "start": b["start"] * weeks / opening["base"]} for rule, b in cut.items()}
                for reference in (RANGE, RMSE):
                    target = stock(cut[reference], 1.0, span)
                    for rule in RULES:
                        z = service_z if rule == reference else solve(cut[rule], target, s["match_z_max"]["value"], service_z, span)
                        rows = kpi(to_frame(cut[rule], run(cut[rule], z / service_z)), cfg)
                        gap = stock(cut[rule], z / service_z, span) / target - 1
                        out.append(rows.assign(reference=reference, opening_weeks=weeks, z=z, reference_stock=target, stock_gap=gap, reachable=abs(gap) <= s["match_tolerance"]["value"]))
    return pd.concat(out, ignore_index=True)


def concentration(blocks, at_stock, cfg):
    """Where the saline units saved by the RMSE forecast rule over repeat last week fall, at matched stock: by week, and leaving one division out."""
    test, service_z, threshold = cfg["forecast"]["test_year"]["value"], cfg["inventory"]["service_z"]["value"], cfg["scoring"]["stockout_threshold"]["value"]
    top, pair = cfg["scoring"]["concentration_top_weeks"]["value"], (RMSE, SIMPLE[0])
    used = at_stock[(at_stock.opening_weeks == cfg["inventory"]["opening_stock"]["base"]) & (at_stock["product"] == "saline") & (at_stock.division == "National")]
    out = []
    for (reference, lead), g in used.groupby(["reference", "lead_time"]):
        z = g.set_index("rule").z
        a, b = (to_frame(cut, run(cut, z[cut["rule"]] / service_z)) for cut in (pick(x, "saline") for rule in pair for x in blocks if (x["rule"], x["lead_time"], x["epi_year"]) == (rule, lead, test)))
        saved = b.groupby("order_week").short.sum() - a.groupby("order_week").short.sum()
        def row(part, item, keep_a, keep_b, units):
            return {"reference": reference, "lead_time": lead, "part": part, "item": item, "units_saved": units, "share_of_net": units / saved.sum(),
                    "fill_gap_points": (keep_a.supplied.sum() - keep_b.supplied.sum()) / keep_a.demand.sum() * 100, "stockout_weeks_gap": int((keep_a.short > threshold).sum() - (keep_b.short > threshold).sum())}
        best = saved.nlargest(top)
        out += [row("all", "all weeks and divisions", a, b, saved.sum()), row("top weeks", f"{top} weeks with the most units saved", a[a.order_week.isin(best.index)], b[b.order_week.isin(best.index)], best.sum())]
        out += [row("week", str(w.date()), a[a.order_week == w], b[b.order_week == w], u) for w, u in saved.items()]
        for d in sorted(a.division.unique()):
            keep_a, keep_b = a[a.division != d], b[b.division != d]
            out.append(row("without division", d, keep_a, keep_b, keep_b.short.sum() - keep_a.short.sum()))
    return pd.DataFrame(out)


def curve(blocks, cfg):
    test, service_z = cfg["forecast"]["test_year"]["value"], cfg["inventory"]["service_z"]["value"]
    base = [pick(b, p) for b in blocks if b["epi_year"] == test for p in b["series"].get_level_values("product").unique()]
    return pd.concat([kpi(to_frame(b, run(b, z / service_z)), cfg).assign(z=z) for b in base for z in cfg["scoring"]["z_curve"]["value"]], ignore_index=True)


def compare(t, a, b, keys, cfg):
    """Rule a against rule b on every combination of keys: national gaps and the count of divisions where each is ahead on fill rate."""
    cols = ["fill_rate", "stockout_weeks", "average_stock"] + (["reachable"] if "reachable" in t else [])
    m = t[t.rule == a][[*keys, "division", *cols]].merge(t[t.rule == b][[*keys, "division", *cols]], on=[*keys, "division"], suffixes=("_a", "_b"), validate="1:1")
    gap = (m.fill_rate_a - m.fill_rate_b).where(lambda g: g.abs() > 1e-9, 0.0)
    divisions = m.assign(divisions_a_ahead=gap > 0, divisions_b_ahead=gap < 0, divisions_tied=gap == 0)[m.division != "National"]
    n = m[m.division == "National"].drop(columns="division").merge(divisions.groupby(keys, as_index=False)[["divisions_a_ahead", "divisions_b_ahead", "divisions_tied"]].sum(), on=keys, validate="1:1")
    fill, outs = (n.fill_rate_a - n.fill_rate_b).where(lambda g: g.abs() > 1e-9, 0.0), n.stockout_weeks_a - n.stockout_weeks_b
    return n.assign(rule_a=a, rule_b=b, fill_gap_points=fill * 100, stockout_weeks_gap=outs, small_gap=fill.abs() < cfg["scoring"]["small_fill_gap"]["value"],
                    a_beats_b=(fill > 0) & (outs <= 0), measures_disagree=np.sign(fill) * np.sign(outs) > 0)


def verdict(m, cfg):
    """Decision 18 by product, reference, lead time and opening weeks."""
    keys = ["reference", "lead_time", "opening_weeks", "product"]
    pairs = pd.concat([compare(m, RMSE, b, keys, cfg) for b in SIMPLE] + [compare(m, RANGE, RMSE, keys, cfg)], ignore_index=True)
    core = pairs[pairs.rule_a == RMSE].groupby(keys, as_index=False).agg(beats=("a_beats_b", "all"), reachable_a=("reachable_a", "all"), reachable_b=("reachable_b", "all"), measures_disagree=("measures_disagree", "any"))
    core["verdict"] = np.select([~(core.reachable_a & core.reachable_b), core.beats], ["cannot be judged, stock not reachable", "forecasts help"], "forecasts do not win")
    return pairs, core[[*keys, "verdict", "measures_disagree"]]


def missed_outbreak(admissions, forecast, population, cfg, year, scale):
    """Policy and demand for one year with only that year's admissions scaled. Forecast demand stays as made."""
    scaled = admissions.assign(admitted=admissions.admitted.where(admissions.epi_year != year, admissions.admitted * scale))
    demand = actual_demand(scaled, population, cfg)
    table = policy(demand, forecast, cfg)
    return table[table.epi_year == year], demand
