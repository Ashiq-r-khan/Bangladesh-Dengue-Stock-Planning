from pathlib import Path
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
TAB, PRO, OUT = ROOT / "outputs/tables", ROOT / "data/processed", ROOT / "outputs/powerbi"
OUT.mkdir(parents=True, exist_ok=True)
rc = lambda f: pd.read_csv(TAB / f)
rp = lambda f: pd.read_parquet(PRO / f)
day = lambda s: pd.to_datetime(s).dt.strftime("%Y-%m-%d")
dictionary, relationships = [], []


def save(name, df, key, source):
    for c in [c for c in df.columns if c.endswith("week") or c == "week_start"]:
        df[c] = day(df[c])
    df.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8")
    dictionary.extend({"table": name, "column": c, "type": str(df[c].dtype), "is_key": int(c in key), "rows": len(df), "source": source} for c in df.columns)


def link(fact, col, dim, dim_col=None):
    relationships.append({"from_table": fact, "from_column": col, "to_table": dim, "to_column": dim_col or col, "cardinality": "many to one", "filter_direction": "single"})


demand_basis = dict(rc("03_yearly_demand.csv")[["product", "basis"]].drop_duplicates().values)
sim_basis = dict(rc("05_current_plan.csv")[["product", "basis"]].drop_duplicates().values)
units = dict(rc("03_yearly_demand.csv")[["product", "unit"]].drop_duplicates().values)

actual = rp("demand_actual.parquet").dropna(subset=["demand"]).drop(columns="split")
actual["basis"] = actual["product"].map(demand_basis)
forecast = rp("demand_forecast.parquet")
forecast["basis"] = forecast["product"].map(demand_basis)
for c in ["lag_filled"]:
    forecast[c] = forecast[c].astype(int)
next4 = rc("03_next_four_weeks.csv")
plan = rc("05_current_plan.csv")
keys = ["rule", "lead_time", "division", "product", "level", "order_week"]
stock = rp("simulation.parquet")
policy = rp("stock_policy.parquet")
for d in (stock, policy):
    d["order_week"] = day(d["order_week"])
stock = stock.merge(policy[keys + ["ss"]], on=keys, how="left", validate="one_to_one")
stock["basis"] = stock["product"].map(sim_basis)
allocation = rc("07_current_allocation.csv")
kpi = rc("06_kpi.csv")
curve = rc("06_z_curve.csv")
matched = rc("06_matched_stock.csv")
season = rc("06_in_season.csv")
compare = rc("06_comparisons.csv")
verdict = rc("06_verdict.csv")
concentration = rc("06_concentration.csv")
supply = rc("07_fixed_supply_kpi.csv")
assert supply.loc[supply.weeks_cap_binds.isna(), "case"].eq("no cap").all()
supply["weeks_cap_binds"] = supply.weeks_cap_binds.fillna(0)
weekly = rc("07_fixed_supply_weekly.csv")
cap_key = ["epi_year", "lead_time", "product", "rule"]
weekly["epi_year"] = weekly.epi_year.astype(int)
cap = weekly[weekly.case == "capped"][cap_key + ["national_cap", "basis"]].drop_duplicates()
assert not cap.duplicated(cap_key).any()
weekly = weekly.drop(columns="national_cap")
for d in (plan, stock, allocation):
    for c in ["order_now", "used_filled_forecast"]:
        if c in d:
            d[c] = d[c].astype(int)
weekly["cap_binds"] = weekly.cap_binds.astype(int)
for d in (compare,):
    for c in ["reachable_a", "reachable_b", "small_gap", "a_beats_b", "measures_disagree"]:
        d[c] = d[c].astype(int)
verdict["measures_disagree"] = verdict.measures_disagree.astype(int)
for d in (matched, season):
    d["reachable"] = d.reachable.astype(int)

with open(ROOT / "config/assumptions.yaml", encoding="utf-8") as f:
    config = yaml.safe_load(f)
rows = []
for section, items in config.items():
    if section == "sources":
        continue
    for name, v in items.items():
        single = v.get("value", v.get("by_year"))
        rows.append({"section": section, "assumption": name,
                     "low": str(v.get("low", "")) or "-", "base": str(v.get("base", single)), "high": str(v.get("high", "")) or "-",
                     "unit": v.get("unit", ""), "kind": v["kind"], "checked": "yes" if v.get("checked") else "no",
                     "source": config["sources"].get(v.get("source"), v.get("source", "")), "note": v.get("note", "") or "-"})
assumptions = pd.DataFrame(rows)

population = rp("population.parquet").sort_values("division")
divisions = pd.concat([population.assign(is_total=0, division_order=range(1, 9)),
                       pd.DataFrame([{"division": "National", "population_2022": population.population_2022.sum(), "is_total": 1, "division_order": 9}])])
products = pd.DataFrame({"product": ["saline", "ors", "repellent"], "product_label": ["IV saline", "ORS", "Repellent (simulated)"], "product_order": [1, 2, 3]})
products["unit"] = products["product"].map(units)
products["demand_basis"] = products["product"].map(demand_basis)
rules = pd.DataFrame({"rule": ["forecast_range", "forecast_rmse", "repeat_last_week", "same_week_last_year"],
                      "rule_label": ["Forecast, range buffer", "Forecast, past error buffer", "Repeat last week", "Same week last year"],
                      "rule_type": ["forecast", "forecast", "simple", "simple"], "rule_order": [1, 2, 3, 4]})
levels = pd.DataFrame({"level": ["low", "base", "high"], "level_label": ["Low", "Base", "High"], "level_order": [1, 2, 3]})
leads = pd.DataFrame({"lead_time": [1, 2], "lead_label": ["1 week", "2 weeks"]})
z = pd.DataFrame({"z": sorted(curve.z.unique())})
z["is_operating"] = (z.z == config["inventory"]["service_z"]["value"]).astype(int)
years = pd.concat([actual[["week_start", "epi_year"]], stock[["order_week", "epi_year"]].set_axis(["week_start", "epi_year"], axis=1)])
years["week_start"] = day(years.week_start)
weeks = pd.DataFrame({"week_start": sorted(set(years.week_start) | set(day(forecast.target_week)))}).merge(years.drop_duplicates(), how="left")
last = day(actual.week_start).max()
weeks["epi_year"] = weeks.epi_year.ffill().astype(int)
weeks["week_label"] = pd.to_datetime(weeks.week_start).dt.strftime("%d %b %Y")
weeks["week_of_year"] = weeks.groupby("epi_year").cumcount() + 1
weeks["period"] = (weeks.week_start > last).map({True: "forecast only", False: "observed"})
weeks["is_last_observed"] = (weeks.week_start == last).astype(int)

save("dim_division", divisions, ["division"], "data/processed/population.parquet")
save("dim_product", products, ["product"], "outputs/tables/03_yearly_demand.csv")
save("dim_week", weeks, ["week_start"], "weeks present in the fact tables")
save("dim_rule", rules, ["rule"], "labels written in src/export_powerbi.py")
save("dim_level", levels, ["level"], "labels written in src/export_powerbi.py")
save("dim_lead", leads, ["lead_time"], "labels written in src/export_powerbi.py")
save("dim_z", z, ["z"], "outputs/tables/06_z_curve.csv")

facts = {
    "fact_demand_actual": (actual, ["division", "week_start", "product", "level"], "data/processed/demand_actual.parquet (rows with missing demand dropped)"),
    "fact_demand_forecast": (forecast, ["division", "origin_week", "target_week", "product", "level"], "data/processed/demand_forecast.parquet"),
    "fact_next_four_weeks": (next4, ["division", "target_week", "product", "level"], "outputs/tables/03_next_four_weeks.csv"),
    "fact_current_plan": (plan, ["rule", "lead_time", "division", "product", "level", "order_week"], "outputs/tables/05_current_plan.csv"),
    "fact_stock_weekly": (stock, keys, "data/processed/simulation.parquet, ss from stock_policy.parquet"),
    "fact_allocation_current": (allocation, ["supply_share", *keys], "outputs/tables/07_current_allocation.csv"),
    "fact_fixed_supply_kpi": (supply, ["case", "rule", "epi_year", "lead_time", "product", "level", "division"], "outputs/tables/07_fixed_supply_kpi.csv"),
    "fact_fixed_supply_weekly": (weekly, ["case", "rule", "epi_year", "lead_time", "product", "division", "order_week"], "outputs/tables/07_fixed_supply_weekly.csv"),
    "fact_supply_cap": (cap, cap_key, "outputs/tables/07_fixed_supply_weekly.csv (capped rows)"),
    "fact_backtest_kpi": (kpi, ["scenario", "variant", "rule", "epi_year", "lead_time", "product", "level", "division"], "outputs/tables/06_kpi.csv"),
    "fact_z_curve": (curve, ["rule", "epi_year", "lead_time", "product", "level", "division", "z"], "outputs/tables/06_z_curve.csv"),
    "fact_matched_stock": (matched, ["reference", "opening_weeks", "rule", "epi_year", "lead_time", "product", "level", "division"], "outputs/tables/06_matched_stock.csv"),
    "fact_in_season": (season, ["window", "reference", "rule", "epi_year", "lead_time", "product", "level", "division"], "outputs/tables/06_in_season.csv"),
    "fact_comparisons": (compare, ["reference", "lead_time", "opening_weeks", "product", "rule_a", "rule_b"], "outputs/tables/06_comparisons.csv"),
    "fact_verdict": (verdict, ["reference", "lead_time", "opening_weeks", "product"], "outputs/tables/06_verdict.csv"),
    "fact_concentration": (concentration, ["reference", "lead_time", "part", "item"], "outputs/tables/06_concentration.csv"),
    "ref_assumptions": (assumptions, ["section", "assumption"], "config/assumptions.yaml"),
}
for name, (df, key, source) in facts.items():
    save(name, df, key, source)
    for col, dim in [("division", "dim_division"), ("product", "dim_product"), ("rule", "dim_rule"), ("level", "dim_level"), ("lead_time", "dim_lead"), ("z", "dim_z")]:
        if col in df and name.startswith("fact") and not (name in ("fact_matched_stock", "fact_in_season") and col == "z"):
            link(name, col, dim)
    if "rule_a" in df:
        link(name, "rule_a", "dim_rule", "rule")
    for col in ["week_start", "target_week", "order_week"]:
        if col in df and name.startswith("fact"):
            link(name, col, "dim_week", "week_start")
            break
pd.DataFrame(relationships).to_csv(OUT / "_relationships.csv", index=False)
pd.DataFrame(dictionary).to_csv(OUT / "_table_dictionary.csv", index=False)
print({n: len(v[0]) for n, v in facts.items()}, len(relationships))
