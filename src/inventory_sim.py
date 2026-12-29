"""Weekly stock simulation: periodic review, order up to ROP, lost sales, fractional units. Every constant comes from config/assumptions.yaml.

Week t: the order placed in week t - L arrives, then the order is placed, then demand is served. Each year runs on its own.
"""
import numpy as np
import pandas as pd

from allocate import allocate
from stock_policy import KEYS, RULES

SERIES = ["rule", "lead_time", "epi_year"]
FLOWS = ["opening_stock", "arrivals", "position", "rop", "order_qty", "demand", "supplied", "short", "closing_stock", "on_order"]


def prepare(policy, actual, cfg):
    """One block per rule, lead time and year, as weeks x series arrays, so many runs at different z are quick."""
    settings, test = cfg["forecast"]["settings_year"]["value"], cfg["forecast"]["test_year"]["value"]
    t = policy[~policy.current & ~((policy.rule == RULES[1]) & (policy.epi_year == settings))]
    t = t.merge(actual[[*KEYS, "week_start", "demand"]], left_on=[*KEYS, "order_week"], right_on=[*KEYS, "week_start"], how="left", validate="m:1")
    bad = t[t.rop.isna() | t.demand.isna()]
    if len(bad):
        raise RuntimeError(f"CHECK FAILED: {len(bad)} rows have a missing reorder point or demand:\n{bad.head().to_string()}")
    blocks = []
    for key, g in t.groupby(SERIES, sort=True):
        wide = g.pivot(index="order_week", columns=KEYS, values=["demand_lr", "ss", "ss_correlated", "demand"])
        start = g.drop_duplicates(KEYS).set_index(KEYS).start_stock.reindex(wide["demand"].columns)
        blocks.append(dict(zip(SERIES, key), weeks=wide.index, series=wide["demand"].columns, start=start.to_numpy(float),
                           **{c: wide[c].to_numpy(float) for c in ("demand_lr", "ss", "ss_correlated", "demand")}))
    return blocks


def run(block, z_ratio=1.0, summed=False, cap=None):
    """Arrays of weeks x series. z_ratio is z / service_z. summed uses z x sum of sigma, forecast range rule only.

    cap limits the total ordered each week across the series, which must then be the divisions of one product and level.
    """
    demand, lead = block["demand"], block["lead_time"]
    out = {c: np.zeros(demand.shape) for c in FLOWS}
    out["rop"] = block["demand_lr"] + block["ss_correlated" if summed else "ss"] * z_ratio
    stock, order = block["start"], out["order_qty"]
    for t in range(len(demand)):
        arrivals = order[t - lead] if t >= lead else np.zeros_like(stock)
        on_hand = stock + arrivals
        position = on_hand + order[max(0, t - lead + 1):t].sum(axis=0)
        need = np.fmax(0, out["rop"][t] - position)
        order[t] = need if cap is None else allocate(need, cap)
        supplied = np.minimum(on_hand, demand[t])
        out["opening_stock"][t], out["arrivals"][t], out["position"][t], out["demand"][t] = stock, arrivals, position, demand[t]
        stock = on_hand - supplied
        out["supplied"][t], out["short"][t], out["closing_stock"][t] = supplied, demand[t] - supplied, stock
        out["on_order"][t] = order[max(0, t - lead + 1):t + 1].sum(axis=0)
    return out


def to_frame(block, out):
    keys, n = block["series"].to_frame(index=False), len(block["weeks"])
    return pd.concat([keys] * n, ignore_index=True).assign(order_week=np.repeat(block["weeks"], len(keys)), **{c: out[c].ravel() for c in FLOWS}, **{c: block[c] for c in SERIES})


def simulate(policy, actual, cfg, z=None, blocks=None, summed=False):
    """Long table of weekly rows. z defaults to the service z. Pass blocks from prepare() to reuse them across runs."""
    service_z = cfg["inventory"]["service_z"]["value"]
    z_ratio = 1.0 if z is None else z / service_z
    s = pd.concat([to_frame(b, run(b, z_ratio, summed)) for b in blocks or prepare(policy, actual, cfg) if not summed or b["rule"] == RULES[0]], ignore_index=True)
    s["order_now"] = (s.position < s.rop).astype("boolean").mask(s.rop.isna())
    return s[[*SERIES, *KEYS, "order_week", "opening_stock", "arrivals", "position", "rop", "order_now", *FLOWS[4:]]].sort_values([*SERIES, *KEYS, "order_week"]).reset_index(drop=True)


def current_plan(sim, policy, cfg, z=None):
    """The order week after the last observed one: simulated stock carried forward, no demand served."""
    service_z, test = cfg["inventory"]["service_z"]["value"], cfg["forecast"]["test_year"]["value"]
    on = ["rule", "lead_time", *KEYS]
    past = sim[sim.epi_year == test].sort_values("order_week")
    now = policy[policy.current]
    arriving = now[[*on, "order_week"]].assign(sent=now.order_week - pd.to_timedelta(7 * now.lead_time, unit="D"))
    arriving = arriving.merge(past[[*on, "order_week", "order_qty"]].rename(columns={"order_week": "sent", "order_qty": "arriving"}), on=[*on, "sent"], how="left", validate="1:1")
    p = now.merge(past.groupby(on, as_index=False)[["closing_stock", "on_order"]].last(), on=on, how="left", validate="1:1").merge(arriving[[*on, "arriving"]], on=on, validate="1:1")
    used = policy[(policy.epi_year == test) & ~policy.current].groupby(on, as_index=False).filled_horizon.any().rename(columns={"filled_horizon": "used_filled_forecast"})
    p = p.merge(used, on=on, validate="1:1")
    p["on_hand"], p["on_order"] = p.closing_stock + p.arriving, p.on_order - p.arriving
    p["position"] = p.on_hand + p.on_order
    p["rop"] = p.demand_lr + p.ss * (1.0 if z is None else z / service_z)
    p["order_now"] = p.position < p.rop
    p["order_qty"] = np.maximum(0, p.rop - p.position)
    return p[[*on, "order_week", "on_hand", "on_order", "position", "demand_lr", "ss", "rop", "order_now", "order_qty", "used_filled_forecast"]].sort_values(on).reset_index(drop=True)
