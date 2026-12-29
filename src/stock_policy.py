"""Safety stock and reorder points. Periodic review, protection period L + R. Every constant comes from config/assumptions.yaml.

Origin week W0 is the last week observed. The order is placed at the start of W1 and protects weeks W1 to W(L+R).
A horizon past the last observed week with no forecast repeats the one before it from the same origin, flagged in filled_horizon.
"""
import numpy as np
import pandas as pd

from demand import LEVELS

RULES = ["forecast_range", "forecast_rmse", "repeat_last_week", "same_week_last_year"]
KEYS = ["division", "product", "level"]
ORDER = ["rule", "lead_time", *KEYS, "origin_week"]
WEEK = pd.Timedelta(weeks=1)


def lead_times(cfg):
    return sorted({cfg["inventory"]["lead_time"][level] for level in LEVELS})


def policy(actual, forecast, cfg):
    """One row per rule, lead time, division, product, level and order week of the settings and test years."""
    inv, lags = cfg["inventory"], cfg["scenarios"]
    years = [cfg["forecast"]["settings_year"]["value"], cfg["forecast"]["test_year"]["value"]]
    a = actual.pivot(index="week_start", columns=KEYS, values="demand")
    year_of = actual.drop_duplicates("week_start").set_index("week_start").epi_year.sort_index()
    year_of.loc[a.index.max() + WEEK] = years[-1]
    origins = year_of.index[:-1][year_of.iloc[1:].isin(years)]
    z, window, minimum = inv["service_z"]["value"], inv["error_window_orders"]["value"], inv["error_min_orders"]["value"]
    quantiles = {(q, h): g.pivot(index="origin_week", columns=KEYS, values=q).reindex(index=a.index, columns=a.columns)
                 for h, g in forecast.groupby("horizon_weeks") for q in ("p50", "p90")}
    filled = {}
    for h in sorted({h for _, h in quantiles if h > 1}):
        unseen = np.asarray(a.index + h * WEEK > a.index.max())[:, None]
        for q in ("p50", "p90"):
            gap = quantiles[q, h].isna() & unseen
            quantiles[q, h] = quantiles[q, h].mask(gap, quantiles[q, h - 1])
        filled[h] = gap
    first = year_of[~year_of.duplicated() & year_of.isin(years)]
    before = a.rolling(inv["opening_stock_window_weeks"]["value"]).mean().shift(1)
    start = pd.DataFrame({year: inv["opening_stock"]["base"] * before.loc[week] for week, year in first.items()}).T
    start = start.rename_axis(index="epi_year", columns=KEYS).unstack().rename("start_stock").reset_index()
    out = []
    for lead in lead_times(cfg):
        p = lead + inv["review_period"]["value"]
        outcome = a.rolling(p).sum().shift(-p)
        p50 = sum(quantiles["p50", h] for h in range(1, p + 1))
        sigma = [(quantiles["p90", h] - quantiles["p50", h]) / inv["p90_z"]["value"] for h in range(1, p + 1)]
        expected = {"forecast_range": p50,
                    "forecast_rmse": p50,
                    "repeat_last_week": p * a.shift(lags["repeat_last_week_lag_weeks"]["value"] - 1),
                    "same_week_last_year": sum(a.shift(lags["same_week_lag_weeks"]["value"] - h) for h in range(1, p + 1))}
        for rule in RULES:
            parts = {"demand_lr": expected[rule], "filled_horizon": a.notna() & False}
            if rule.startswith("forecast"):
                for h in range(2, p + 1): parts["filled_horizon"] |= filled[h]
            if rule == "forecast_range":
                parts["ss"] = z * sum(s ** 2 for s in sigma) ** 0.5
                parts["ss_correlated"] = z * sum(sigma)
            else:
                error = outcome - expected[rule]
                stats = {c: (error[c].dropna() ** 2).rolling(window, min_periods=1).agg(["mean", "count"]).reindex(a.index).ffill().shift(p) for c in a.columns}
                parts["history_orders"] = pd.DataFrame({c: s["count"] for c, s in stats.items()}).fillna(0)
                parts["ss"] = z * pd.DataFrame({c: s["mean"] for c, s in stats.items()}) ** 0.5
                parts["ss"] = parts["ss"].where(parts["history_orders"] >= minimum)
            long = pd.concat({k: v.loc[origins].rename_axis(columns=KEYS).unstack() for k, v in parts.items()}, axis=1)
            out.append(long.rename_axis([*KEYS, "origin_week"]).reset_index().assign(rule=rule, lead_time=lead, protect_weeks=p))
    t = pd.concat(out, ignore_index=True)
    t["order_week"] = t.origin_week + WEEK
    t["epi_year"] = t.order_week.map(year_of)
    t["rop"] = t.demand_lr + t.ss
    t["missing_reason"] = np.select([t.demand_lr.isna(), t.ss.isna()], ["no forecast for a protected week", f"fewer than {minimum} past errors"], "")
    t = t.merge(start, on=["epi_year", *KEYS], how="left", validate="m:1")
    t["order_now_illustrative"] = (t.start_stock < t.rop).astype("boolean").mask(t.rop.isna())
    t["current"] = t.origin_week == origins.max()
    return t[[*ORDER, "order_week", "epi_year", "protect_weeks", "demand_lr", "ss", "rop", "ss_correlated", "history_orders", "missing_reason", "filled_horizon", "start_stock", "order_now_illustrative", "current"]].sort_values(ORDER).reset_index(drop=True)
