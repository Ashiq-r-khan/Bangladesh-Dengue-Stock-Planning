"""Unit demand for saline, ORS and repellent. Every constant comes from config/assumptions.yaml."""
import numpy as np
import pandas as pd
import yaml

LEVELS = ["low", "base", "high"]
QUANTILES = {"p10": "lower_80", "p50": "forecast", "p90": "upper_80"}
UNITS = {"saline": "bags", "ors": "sachets", "repellent": "coil packets"}


def load_config(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def saline(admitted, level, cfg):
    """IV saline bags: admissions x bags per admission."""
    return admitted * cfg["saline"]["bags_per_admission"][level]


def ors(admitted, discharged, level, cfg):
    """ORS sachets: (outpatients this week + patients admitted one lag earlier) x sachets per patient."""
    o = cfg["ors"]
    return (admitted * o["outpatient_multiplier"][level] + discharged) * o["sachets_per_patient"][level]


def repellent(admitted, base, households, level, cfg):
    """Coil packets (simulated): households x weekly rate x uplift that rises with case growth, capped."""
    r = cfg["repellent"]
    growth = (admitted / base.clip(lower=r["growth_base_floor"]["value"]) - 1).clip(lower=0)
    return households * r["baseline_weekly_rate"][level] * (1 + r["uplift_slope"][level] * growth).clip(upper=r["uplift_cap"][level])


def households(population, cfg):
    return population.set_index("division").population_2022 / pd.Series(cfg["repellent"]["household_size"]["by_division"])


def actual_demand(admissions, population, cfg):
    """Demand from actual admissions. Weeks without the lag or the full growth window stay missing."""
    a = admissions.sort_values(["division", "week_start"]).reset_index(drop=True)
    by = a.groupby("division").admitted
    window = cfg["repellent"]["growth_window_weeks"]["value"]
    discharged = by.shift(cfg["ors"]["discharge_lag_weeks"]["value"])
    base = by.transform(lambda s: s.rolling(window).mean().shift(1))
    homes = a.division.map(households(population, cfg))
    keys = a[["division", "week_start", "epi_year", "split"]]
    return pd.concat([keys.assign(product=product, level=level, demand=demand)
                      for level in LEVELS
                      for product, demand in (("saline", saline(a.admitted, level, cfg)),
                                              ("ors", ors(a.admitted, discharged, level, cfg)),
                                              ("repellent", repellent(a.admitted, base, homes, level, cfg)))], ignore_index=True)


def forecast_demand(forecasts, admissions, population, cfg):
    """Demand from the ensemble, using only actuals up to the origin week.

    A week before the target takes the actual if it is at or before the origin, else the forecast made at the same origin.
    If that forecast does not exist (first origins of the file), the origin week actual stands in and lag_filled is True.
    """
    f = forecasts.sort_values(["division", "origin_week", "horizon_weeks"]).reset_index(drop=True)
    actual = admissions.set_index(["division", "week_start"]).admitted
    made = f.set_index(["division", "origin_week", "horizon_weeks"])
    at_origin = actual.reindex(pd.MultiIndex.from_arrays([f.division, f.origin_week])).to_numpy()
    homes = f.division.map(households(population, cfg))

    def week_value(back, quantile):
        k = f.horizon_weeks - back
        seen = actual.reindex(pd.MultiIndex.from_arrays([f.division, f.origin_week + pd.to_timedelta(7 * k.clip(upper=0), unit="D")])).to_numpy()
        ahead = made[QUANTILES[quantile]].reindex(pd.MultiIndex.from_arrays([f.division, f.origin_week, k])).to_numpy()
        filled = (k > 0).to_numpy() & np.isnan(ahead)
        return pd.Series(np.where(k <= 0, seen, np.where(filled, at_origin, ahead))), filled

    window = range(1, cfg["repellent"]["growth_window_weeks"]["value"] + 1)
    parts = [week_value(j, "p50") for j in window]
    base = sum(v for v, _ in parts) / len(window)
    base_filled = np.any([x for _, x in parts], axis=0)
    lagged = {q: week_value(cfg["ors"]["discharge_lag_weeks"]["value"], q) for q in QUANTILES}
    keys = f[["division", "origin_week", "target_week", "horizon_weeks", "split"]]
    out = []
    for level in LEVELS:
        out.append(keys.assign(product="saline", level=level, lag_filled=False, **{q: saline(f[c], level, cfg) for q, c in QUANTILES.items()}))
        out.append(keys.assign(product="ors", level=level, lag_filled=lagged["p50"][1], **{q: ors(f[c], lagged[q][0], level, cfg) for q, c in QUANTILES.items()}))
        out.append(keys.assign(product="repellent", level=level, lag_filled=base_filled, **{q: repellent(f[c], base, homes, level, cfg) for q, c in QUANTILES.items()}))
    return pd.concat(out, ignore_index=True)
