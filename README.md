# From Dengue Forecast to Stock Plan

Health product demand and distribution for Bangladesh's 8 divisions: weekly dengue admission forecasts turned into a stock and distribution plan for IV saline, ORS and mosquito repellent.

> **Stock, sales and lead times in this project are simulated.** Repellent demand is simulated too. Admissions, forecasts and population are public data. Every made-up number is listed in [`config/assumptions.yaml`](config/assumptions.yaml).

I am a working professional in sales, and I see how stock planning decides whether a product reaches the customer. In 2023 the government decided to import 2 million bags of IV fluid because saline ran short during the dengue outbreak ([The Daily Star, 19 September 2023](https://www.thedailystar.net/health/disease/news/tackling-dengue-govt-buy-2m-bags-iv-fluids-india-3423096)). In October 2026 Rajshahi Medical College Hospital had been short of saline for about two weeks, while dengue and diarrhoea cases were rising ([New Age, 13 October 2026](https://www.newagebd.net/post/miscellany/317744/saline-shortage-hits-rmch-patients-hard)). So I asked one question. How many units should a distributor hold and send to each division over the next 4 weeks, so that no division runs out at the peak and none is left with dead stock after it?

The forecasts come from my [dengue forecasting project](https://github.com/Ashiq-r-khan/Bangladesh-Dengue-Forecasting-Analysis). I did not build a new forecasting model.

## What I found

The test year is 2026, 39 weeks up to the week of 20 September 2026, with the season still running. Unless said otherwise the numbers are saline, base assumptions, 1 week lead time. It is one simulated season, so I claim no statistical significance.

**1. At the same average stock, the forecast rule with a past error buffer served a little more saline than repeating last week. The gain is small and comes from a few weeks.**
The forecast rule and the simple rules here use the same kind of safety stock, built from their own past errors. Matched to the same stock, the forecast rule's fill rate (share of demand served) was 1.31 to 2.18 points higher than repeating last week, with 1 to 6 fewer stockout weeks. The range depends on which rule's stock is used as the reference. The 3 best weeks give 84% and 64% of the units saved. Against same week last year the gap was 22.68 to 32.45 points. The matching uses the whole season's stock, which no planner knows in advance, so it compares rules and is not a setting to use.

The operating setting is z = 1.65 (95% service level), where each rule holds its own stock:

| Rule | Fill rate | Stockout weeks (of 312) | Average stock, bags | Stock at the last week, bags |
|---|---|---|---|---|
| Forecast, range buffer | 99.5% | 8 | 15,205 | 66,827 |
| Forecast, past error buffer | 94.3% | 25 | 8,565 | 6,731 |
| Repeat last week | 92.4% | 30 | 8,751 | 4,881 |
| Same week last year | 78.0% | 44 | 17,451 | 832 |

**2. In a test where the forecast misses a 2023 sized outbreak, repeating last week won by a wide margin.**
In this worst case admissions are 2.76 times the 2026 level and the forecasts are left as they were made. Repeat last week served 87.0% of saline demand, holding 8,481 bags on average. The forecast rules served 63.7% (range buffer, 1,355 bags) and 56.5% (past error buffer, 3,861 bags), and same week last year 50.0% (12,614 bags). Repeat last week sees a surge within a week. A forecast that never sees it keeps ordering for a normal year. A real forecast would be refitted as cases rose, so this is one sided on purpose.

**3. The forecast range buffer looks best at its own stock, but it is not clearly the better buffer in season.**
It reached 99.5% because it holds far more: 15,205 bags on average against 8,565. At the week of 20 September it held 66,827 bags against 44,628 demanded that week. Over all weeks at matched stock it beat the past error buffer by 1.45 to 3.07 points. Matched on June to September or July to September stock only, that lead mostly disappeared (between -0.49 and +0.95 points) and it had 6 to 16 more stockout weeks. I added this in season check after seeing the scores, so it decides nothing.

**4. If supply stops at this year's peak so far, no ordering rule saves the saline or ORS season.**
Here admissions and forecasts are both at 2023 size, and national weekly supply is capped at the 2026 peak week, 44,628 saline bags. With the forecast range rule, saline fill fell from 99.2% without the cap (29,628 bags held on average) to 71.6% with it (11,320 bags), and ORS from 99.3% to 71.8%. The other three rules served less saline, 49.0% to 64.6%. 97.5% of the unserved saline falls between 30 August and 20 September, when need was 4.7 to 8.4 times the cap. The 2026 saline and ORS caps are the demand of the last week of data, with the season still rising, so they are a peak so far and not a season peak.

**5. For the week of 27 September 2026 the plan orders 71,581 saline bags, 1,113,611 ORS sachets and 6,209,829 repellent coil packets.**
All 8 divisions are flagged to order. These rest on simulated stock and assumed demand, with 1 week lead time and the range buffer:

| Division | Saline, bags | ORS, sachets | Repellent, packets |
|---|---|---|---|
| Barishal | 7,417 | 116,916 | 300,090 |
| Chattogram | 14,737 | 222,176 | 1,409,631 |
| Dhaka | 30,503 | 464,734 | 1,630,463 |
| Khulna | 8,166 | 136,068 | 571,900 |
| Mymensingh | 2,892 | 47,620 | 391,392 |
| Rajshahi | 4,669 | 75,993 | 785,864 |
| Rangpur | 2,776 | 43,827 | 734,817 |
| Sylhet | 422 | 6,276 | 385,672 |

Division rows are rounded, so they can add up to 1 more or less than the total.

If only 80% of the need can be supplied, every division gets 80% of its own need and 14,316 saline bags stay unmet. Over the 4 weeks from 27 September 2026 the middle forecast adds up to 199,525 saline bags nationally.

**6. The result is not the same everywhere.**
At matched stock and a 2 week lead time, the past error forecast rule beat both simple rules in 18 of 18 runs, with saline 2.4 to 6.5 points above repeat last week. For repellent at 1 week lead it served more (+1.67 points) but had 2 more stockout weeks at the range buffer's stock. For ORS with 3 weeks of opening stock it did the same at the past error buffer's stock (+0.95 points, 1 more stockout week). 2025 cannot answer the question, because the past error buffer did not have enough history that year. The worst case in finding 2 still applies to all of this.

## Dashboard

Six report pages in Power BI. The dashboard only displays the tables in [`outputs/powerbi`](outputs/powerbi), so its numbers match this README. Open it as a [PDF](Dengue%20Stock%20Planning.pdf) or download the [Power BI file](dashboard/Dengue%20Stock%20Planning.pbix).

| | |
|---|---|
| ![Executive summary](images/01_executive_summary.png) | ![Demand forecast](images/02_demand_forecast.png) |
| Executive summary | Demand forecast |
| ![Stock and reorder](images/03_stock_and_reorder.png) | ![Allocation](images/04_allocation.png) |
| Stock and reorder | Allocation |
| ![Scenario backtest](images/05_scenario_backtest.png) | ![Assumptions](images/06_assumptions.png) |
| Scenario backtest | Assumptions |

## Why I did it this way

### Assumptions

"Checked" means the number was seen in the source while this was built. Where only one value is used, it is in the base column.

| Assumption | Low | Base | High | Source | Checked |
|---|---|---|---|---|---|
| Saline bags per admission | 3 | 4 | 6 | Assumed, anchored on the DGHS guideline | No |
| Fluid for a 60 kg adult over 48 hours, ml |  | 5,300 |  | [DGHS guideline 2018](https://www.rcmc.com.bd/wp-content/uploads/2019/01/Dengue-Guideline-2018-.pdf) | Yes |
| Saline bag size, ml |  | 1,000 |  | [New Age, 13 October 2026](https://www.newagebd.net/post/miscellany/317744/saline-shortage-hits-rmch-patients-hard) | Yes |
| Outpatients per admission (ORS) | 3 | 5 | 10 | Assumed | No |
| ORS sachets per patient | 4 | 10 | 15 | Assumed | No |
| Length of stay, days |  | 6.63 |  | [Sarker et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10723663/) | Yes |
| Coil packets per household per week | 0.068 | 0.107 | 0.162 | Simulated from a 2020 market figure ([The Business Standard](https://www.tbsnews.net/feature/panorama/how-much-do-we-spend-our-war-against-mosquitoes-128920)) | No |
| Coil market growth a year since 2020 | 0 | 0.095 | 0.19 | Assumed | No |
| Repellent uplift cap, times normal | 1.4 | 2 | 3 | Base from [The Daily Star, 10 July 2023](https://www.thedailystar.net/business/economy/news/mosquito-coils-sprays-nets-see-rising-demand-3366001), low and high assumed | Base only |
| Uplift per unit of case growth | 0.5 | 1 | 2 | Assumed | No |
| Service level |  | 0.95 |  | Assumed (z = 1.65) | No |
| Lead time, weeks | 1 | 1 | 2 | Simulated | No |
| Order review period, weeks |  | 1 |  | Simulated | No |
| Opening stock, weeks of demand | 1 | 2 | 3 | Simulated | No |
| Share of need that can be supplied | 0.6 | 0.8 | 1.0 | Simulated | No |
| Saline price, Tk per bag |  | 91 |  | [New Age, 13 October 2026](https://www.newagebd.net/post/miscellany/317744/saline-shortage-hits-rmch-patients-hard) | Yes |
| ORS price, Tk per sachet |  | 6 |  | One online pharmacy listing | Yes |
| Repellent price, Tk per packet | 50 | 85 | 140 | Base from two online grocery listings, low and high partly judgement | Base only |
| Shortage premium, share of price | 0.2 | 0.32 | 0.5 | Base from the saline prices in New Age, rest judgement | Base only |
| Holding cost, share of price per week | 0.0025 | 0.005 | 0.01 | Simulated | No |

The remaining smaller settings are in [`config/assumptions.yaml`](config/assumptions.yaml). The shop pages behind the ORS and repellent prices are not linked, because I name no shop in this project. Three limits of the sources: the Tk 120 shortage price is one patient relative's report of one pharmacy, the coil market figure is one industry estimate, and the household sizes come from the preliminary census report.

The three levels do not test saline service. Saline demand, forecasts and stock all scale together, so its fill rate is the same at low, base and high.

### 01 Inputs

I read the forecasts, admissions and population from one fixed commit of the forecasting project, so a rerun gets the same files. Nothing is refitted, because the question here is about stock and not about forecasting. Division totals are checked against that project by year and division. National admissions are 805 more than the divisions add up to: 791 from 2023 could not be assigned to a division, and 14 are small net differences in 2024 to 2026. I did not spread them over the divisions, so they create no demand.

### 02 Unit demand

One formula per product:

- Saline bags = admissions x bags per admission.
- ORS sachets = (admissions x outpatients per admission + admissions a week earlier) x sachets per patient.
- Repellent packets = households x weekly rate x uplift, where the uplift follows how fast cases are growing and is capped.

The 2023 check asks whether the saline formula is in a sensible range. It gives 0.95 to 1.90 million bags, against the 2 million import. I set the pass rule before computing: within a factor of 10. All levels pass and all are below the import. The import answered a shortage across the whole market, so it is not a measure of dengue use alone, and I changed nothing to close the gap.

### 03 Safety stock and reorder points

Orders go in every week, so stock has to cover the lead time plus one week. Unmet demand is lost, because a patient who needs saline today cannot wait for the next delivery. There are two forecast rules. One builds its buffer from the forecast range, as first planned. The other builds it from its own past errors, the same way as the two simple rules, so that the forecast itself can be compared fairly.

### 04 Allocation

When supply is short, each division gets the same share of its need. I dropped a death rate weight, because the data has deaths only nationally and a division weight would have to be invented. I also dropped the linear program: with equal weights every split that uses all the supply is equally good.

### 05 Backtest and scenarios

Time order only. 2025 is the year the forecast settings were chosen on, and 2026 is the test year. A rule ordering in week t uses only what was known at that week. A rule that holds more stock wins on fill rate almost by default, so every fill rate is shown with its stock and the rules are also compared at the same stock. The test for "forecasts help" was fixed before scoring: the past error forecast rule has to beat both simple rules with a higher fill rate and no more stockout weeks.

### Power BI

The notebooks write the results and the dashboard only displays them. Recomputing them in DAX would be a second version of the analysis that could drift away from the first.

## Files

| Step | What it does | File | Writes to `outputs/tables` |
|---|---|---|---|
| 01 | Load and check inputs | [`01_inputs_and_population.ipynb`](notebooks/01_inputs_and_population.ipynb) | `02_` |
| 02 | Unit demand | [`02_unit_demand.ipynb`](notebooks/02_unit_demand.ipynb) | `03_` |
| 03 | Safety stock and reorder points | [`03_safety_stock_reorder.ipynb`](notebooks/03_safety_stock_reorder.ipynb) | `04_` |
| 04 | Allocation and capped supply | [`04_allocation.ipynb`](notebooks/04_allocation.ipynb) | `07_` |
| 05 | Simulation, backtest, scenarios | [`05_backtest_scenarios.ipynb`](notebooks/05_backtest_scenarios.ipynb) | `05_`, `06_` |

[`src/export_powerbi.py`](src/export_powerbi.py) turns these results into the dashboard tables in `outputs/powerbi`.

## Limitations

- The distributor is simulated. There are no real sales, stock or lead time records, so the results say how the rules behave under these assumptions and not what happened in any shop or hospital.
- One test season, not finished. 2026 ends the week of 20 September, so stock left at that week is not dead stock at the end of a season.
- The data counts admissions only. Outpatient demand for ORS rests on an assumed multiplier.
- Repellent is the weakest part. Its demand is simulated, it follows case growth and hardly reacts to outbreak size (3.075 times the 2025 admissions changes its base demand by 2%), and only coils are modelled.
- Bags per admission is an assumption. The guideline's 5,300 ml is oral and IV fluid together.
- The population figures are from the preliminary report of the BBS Census 2022.
- 805 national admissions are in no division and create no demand.
- Notebooks 01 to 03 and the first version of 05 ran on Kaggle. Notebook 04 and the updated 05 ran on my own computer and have not been run on Kaggle.
- A planner would not know a year's peak week in advance, so the capped supply test is a stress test and not a plan.
- The cost figures price holding and shortage only. They do not price harm to patients and decide nothing.

## Project structure

```
Bangladesh-Dengue-Stock-Planning/
├── config/assumptions.yaml    every constant, with source or "assumed"
├── data/raw/                  download_manifest.csv (the downloads themselves are not in the repo)
├── data/processed/            cleaned tables and cleaning_log.csv
├── notebooks/                 01 to 05
├── src/                       demand, stock_policy, inventory_sim, backtest, allocate, export_powerbi
├── outputs/tables/            every result quoted here
├── outputs/powerbi/           tables the dashboard reads
├── dashboard/                 Power BI file
├── images/                    README screenshots
├── Dengue Stock Planning.pdf  the dashboard as a PDF
└── requirements.txt
```

## How to run

1. `pip install -r requirements.txt`
2. Run the notebooks from inside `notebooks/` in this order: 01, 02, 03, 05, then 04. Notebook 01 downloads the inputs, so it needs internet. Each notebook stops with a message if an earlier output is missing.
3. Run `python src/export_powerbi.py` to rebuild the dashboard tables. The Power BI file looks for them in the folder set in its `DataFolder` parameter, so change that to your own path before a refresh.
4. On Kaggle, turn Internet on for notebook 01, and attach a dataset holding `config/`, `src/` and `data/processed/` for the others.

## Data

- [Bangladesh Dengue Forecasting Analysis](https://github.com/Ashiq-r-khan/Bangladesh-Dengue-Forecasting-Analysis), commit `81d3461`: weekly admissions by division (from the DGHS dengue dashboard), 1 to 4 week ensemble forecasts with 80% ranges, and BBS Census 2022 preliminary population. Downloaded 26 December 2026.
- DGHS dengue guidelines, a published study and news reports for the assumptions, linked above and in `config/assumptions.yaml`.

## Author

**Md. Ashiqur Rahman Khan**, working professional in sales

[LinkedIn](https://www.linkedin.com/in/md-ashiqur-rahman-khan-b475b1316/)
