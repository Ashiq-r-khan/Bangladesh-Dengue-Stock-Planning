# Step 1 findings: assumptions

Sources opened on 26 Dec 2026. Values live in `config/assumptions.yaml`.

## Checked against the source

| Item | Seen in source |
|---|---|
| 5,300 ml, 60 kg, maintenance 2,300 ml, 50 ml/kg deficit | DGHS guideline 2018 |
| Stay 6.63 days, DHF/DSS 38 of 302, ICU 12 of 302 | Sarker et al. 2023 |
| 1,000 ml bag, MRP Tk 91, Tk 120, Rajshahi shortage of about two weeks | New Age, 13 Oct 2026 |
| 2 million bags | The Daily Star, 19 Sep 2023 |
| Sales of anti-mosquito products more than doubled | The Daily Star, Jul 2023 |
| Household size, national and 8 divisions | BBS Census 2022 preliminary report |
| Home fluid 2,500 ml a day | DGHS pocket guideline |
| ORS MRP Tk 6 | One online pharmacy listing |
| 500 ml per ORS sachet | ORS product page |
| P10, P50, P90 are `lower_80`, `forecast`, `upper_80`. Ensemble values are medians of the members' values and bounds, not exact quantiles | Local copy of the dengue project: notebook 05, R scripts 08 and 09 |
| Coil survey: 44, 52, 5% weekly use bands and coils per day (mean 1.4) | Coil survey, Table 2 |
| Coil packet retail Tk 100 to 250 | Dhaka Tribune, 19 Jun 2023 |
| Coil market Tk 1,480 crore a year, repellent growth 18 to 20% | The Business Standard, 6 Sep 2020 |
| Coil market Tk 1,480 crore, coil packets Tk 50 to 80 | Dhaka Tribune, 3 Aug 2021 |
| 10 coil packet Tk 85 | Two online grocery listings, 26 Dec 2026 |
| 316,906 (2023) and 102,788 (2025) admissions | README of the local dengue project |

## Not checked

- Population is not in the YAML. Step 2 will use `census_2022_division.csv` from the dengue project (BBS preliminary report), so the HDX source was removed.
- `coils_per_user_week` is a midpoint estimate, not a published figure. The survey gives two readings, about 5 and about 9.8 a week.
- GitHub copy of the dengue repo not opened, the local copy was used.

## Assumed or simulated (no public source for the value)

Bags per admission, outpatient multiplier, sachets per patient, coils per unit, coil user share, baseline weekly rate, market growth since 2020, market reference year, uplift slope, growth window and growth base floor, the factor that reads "same order of magnitude" for the 2023 check, service level, lead time, review period, opening stock, supply capacity, holding rate, shortage premium range, order error window and minimum, starting stock window, missed outbreak and fixed supply definitions, long lead time, both benchmark lags.

Partly supported, `checked: true` covers only the sourced part: uplift cap (base 2 only), shortage premium (saline base 0.32 only), repellent price (base Tk 85 listed, low from the 2021 retail range, high judgement inside the 2023 outbreak range).

## Disagreements and gaps in the plan

1. **The 5,300 ml is oral plus IV fluid**, for the 48 hour critical phase. The plan treats it as the anchor for saline bags. Base 4 bags is a judgement, not a calculation.
2. **The 2023 check is not a like for like test.** Division admissions of 2023 x 3, 4, 6 bags give about 0.95, 1.26 and 1.90 million bags, all below the 2 million import. The import answered a market wide shortage, included 0.8 million glucose saline, and sat on top of domestic production. Ashik's reading: pass if within the same order of magnitude (factor of 10), with the gap stated. No value was changed to close it.
3. **Repellent doubling is mixed evidence.** The same article reports 5 to 7% from a manufacturer and about 10% for coils in village areas. The doubling comes from Dhaka markets, where one shop's coil sales rose about 3.5 times.
4. **Reorder point:** decided in the plan, the protection period is L + R with R = 1 week.
5. **Order quantity and benchmark rules:** defined in the plan under "Method decisions".
6. **Price sources are thin:** one pharmacy report for Tk 120, one online listing for ORS.
7. **Baseline repellent rate is recalibrated to the published coil market:** 0.068, 0.107, 0.162 packets per household per week, from 0.15, 0.30, 0.60. Still a proposal for Ashik, because growth after 2020 is extrapolated. The survey reading is rejected: its users are mostly young and urban and it implied several times the published market. Limits: one industry estimate of the market, its retail or trade basis unknown, unbranded coils (about 70%) may sell below Tk 85, and both listings are of one branded product. `repellent_price` for cost is now 50, 85 and 140. The value of 2025 demand against the 2020 market only restates the assumed growth, so it is not a check.
8. **2023-sized scenario:** decided in the plan. One factor per year over the same weeks, 3.075 for 2025 and 2.760 for 2026, used by a missed outbreak test (admissions only) and a fixed supply test (both scaled, supply capped at the unscaled peak week).
9. **Guideline inconsistency:** 50 ml/kg is stated as up to 50 kg, yet the table gives 5,300 ml at 60 kg.
10. **Growth base floor of 10 admissions a week:** accepted as an assumed modelling choice. The plan sets no floor.
11. **Death priority weight removed (plan decision 10).** The inputs hold deaths only nationally, so a division weight would have to be invented. `death_priority_weight` is no longer in the YAML, and short supply is split in proportion to need only.
