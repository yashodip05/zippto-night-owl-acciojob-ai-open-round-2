# Zippto Night Owl: are late-night orders making or losing money?

**AccioJob India AI Open — Round 2, Data Analyst (Gen AI) Build**
Yashodip Kamble · Dataset: ~300,000 orders, 16 weeks, 4 cities ·
Night delivery launched 28 Sep 2026 (8 weeks ago in the data)

## Answer in one line

Night orders earn **+₹45.87/order before** the fixed cost of keeping stores
open and **lose −₹24.36/order after it**, while day orders earn **+₹94.88/order**.
The problem is fixed-cost coverage in the two smaller cities, not the basket —
and free delivery should end: it buys decaying repeat frequency at ₹25/order
with no conversion or AOV gain.

## Definitions locked (used everywhere: report, dashboard, SQL)

- **Night** = 00:00–04:00 IST; **since launch** = ≥ 28 Sep 2026 00:00 IST
  (56 nights, 28 Sep–22 Nov).
- `legacy_pos` timestamps are UTC (trailing `Z`) → converted +5:30 to IST;
  `app` timestamps are IST as stamped.
- Duplicate = extra row with the same `order_id` (one app copy, one legacy
  copy of the same order). Kept the app copy.
- Test orders (`is_test`) removed after dedupe. Cancelled excluded from
  order metrics.
- Refunds are separate negative rows, id = original + `-R`, stamped
  **exactly 6 hours after** the original. They are attributed back to the
  original order's city / night-day / since-launch status. (Using the refund
  row's own stamp would misclassify every night refund as day.)
- Net revenue = 0.22 × (GMV − discount) + delivery fee. Packaging ₹7/order.
  Rider cost by IST hour (₹58 night 00–04, ₹42 at 04–06 & 22–24, ₹34 otherwise).
- Night store cost: ₹2,300 × 16 night-enabled stores × 56 nights =
  **₹20,60,800** (896 store-nights, **0 zero-order store-nights**), spread over
  29,343 night orders = ₹70.23/order.
- Refund margin adjustment = 0.22 × refund GMV (negative; refund rows carry
  discount 0, fee 0), attributed to the original order. Headline margins
  include it; excl-refund variants are given for Q6.

All 8 internal cross-checks pass (raw = deduped + duplicates; status split
sums; night + day = since-launch; experiment orders = night orders; city net
GMV sums; hour bands sum; weekly night sum; every refund links to a
delivered order). Reproduce with `python3 analysis.py`.

---

## M1 — Data quality

| Issue | Rows affected | Fix |
|---|---|---|
| Raw rows | 340,249 (DELIVERED 321,328 / REFUNDED 10,128 / CANCELLED 8,793) | — |
| UTC timestamps (`legacy_pos`, `Z` suffix) | 102,224 (30.0%); app/IST 238,025 | Convert UTC→IST (+5:30) before hour-banding |
| City spellings | 13 raw variants; 102,359 non-canonical rows (Bombay 15,687, mumbai 15,577, `bengaluru ` 11,624, Bangalore 11,578, BLR 11,501, Gurgaon 9,228, gurugram 9,088, `hyderabad ` 9,041, Hyd 9,035) | Map to Bengaluru/Mumbai/Gurugram/Hyderabad; 0 unmapped |
| Duplicate order rows | **3,702** extra rows / 3,702 ids (DELIVERED 3,477, REFUNDED 123, CANCELLED 102); only 1,133 are exact full-row dupes — the rest differ by timestamp format/city spelling | Dedupe on `order_id`, keep app copy → 336,547 rows |
| Test orders | 917 raw (886 delivered, 31 cancelled); 900 after dedupe; their customer_ids are orphans (917 rows not in customers.csv) | Remove → 335,647 rows |
| Refunds as negative rows | 10,128 raw → 10,005 clean; all link to a delivered order; mean refund = 60.0% of original GMV (partial refunds) | Keep separate, attribute to original |
| Cancelled | 8,793 raw → 8,661 clean | Excluded from delivered metrics |
| Missing values | `delivered_minutes` missing 18,921 = exactly cancelled+refunded; `promo_code` missing 280,899 = no promo | No imputation; on-time % on delivered only |
| Orphans / anomalies | store/rider orphans 0; discount > GMV on 163 delivered rows (small baskets, promo cap) | Kept; immaterial, flagged |

**Clean delivered orders (all 16 weeks): 316,981.** Clean refunds 10,005,
cancelled 8,661.

Two traps matter most. First, the UTC/IST mix: without converting
`legacy_pos` rows, a 01:00 IST night order stamped 19:30 UTC the previous
evening lands in the wrong hour band and the wrong day. Second, duplicates:
only 1,133 of the 3,702 duplicate rows are exact full-row duplicates, because
the two copies differ in timestamp format and city spelling — exact-row
dedupe would double-count 2,569 orders.

## M2 — Unit economics (since launch)

| | Night (00–04) | Day |
|---|---|---|
| Orders | 29,343 (16.89% of 173,726) | 144,383 |
| AOV (GMV) | ₹475.08 | ₹575.30 |
| Net revenue/order | ₹113.71 | ₹138.99 |
| Rider + packaging/order | ₹58 + ₹7 = ₹65.00 | ₹34.81 + ₹7 = ₹41.81 |
| Contribution/order before store cost (incl. refund adj.) | **+₹45.87** | **+₹94.88** |
| Night store cost/order | ₹70.23 | — |
| **Contribution margin/order (final)** | **−₹24.36** | **+₹94.88** |
| Total contribution | −₹7,14,893 | +₹1,36,99,482 |

Margin build-up per order: GMV → minus discount → 22% take-rate → plus
delivery fee = net revenue → minus rider cost (by hour) → minus packaging
₹7 → plus refund adjustment (0.22 × refund GMV, negative) → minus night
store cost allocation (night only).

Night orders are margin-positive before the fixed night-store cost and
margin-negative after it. The store cost (₹70.23/order at current volume) is
the whole story: break-even needs ≈45,000 night orders over 56 nights
(≈803/night vs actual 524/night), or store cost ≤ ~₹1,503/store/night, or
AOV/fee uplift of ~₹24/order.

By hour band (margin/order): 00–04 −₹24.36; 04–08 +₹96.36; 08–12 +₹95.06;
12–16 +₹96.50; 16–20 +₹95.24; 20–24 +₹92.95.

By city at night (margin/order): Bengaluru −₹4.69 (10,070 orders),
Mumbai −₹12.34 (8,973), Gurugram −₹53.49 (5,239),
**Hyderabad −₹54.67 (5,061) — most negative**. Day margin by city is
uniformly ~+₹95. The two smaller cities carry the same 4 night stores each
on ~half the night volume — fixed-cost dilution, not worse baskets
(night AOV ₹471–478 everywhere).

## M3 — The 12 questions

Method shorthand: cleaned delivered set `D`, since-launch subset `S`, night
subset `N`; refunds `R` attributed to the original order. Full SQL for each
question is in `queries.sql` (DuckDB/SQLite style on the cleaned table);
Python equivalents are in `analysis.py`.

| # | Question | Answer | Query (sketch) |
|---|---|---|---|
| 1 | Delivered orders after cleaning (16 wks) | **316,981** | `SELECT COUNT(*) FROM cleaned WHERE status='DELIVERED'` |
| 2 | Net GMV by city since launch | **Bengaluru ₹3,21,23,772 > Mumbai ₹2,91,64,027 > Gurugram ₹1,70,17,373 > Hyderabad ₹1,68,15,853** | delivered GMV + refund GMV (attributed to original city), `GROUP BY city ORDER BY 2 DESC` |
| 3 | Night share of orders since launch | **16.89%** (29,343 / 173,726) | `100.0*SUM(night)/COUNT(*) WHERE since_launch` |
| 4 | AOV night / day | **₹475.08 / ₹575.30** | `AVG(gmv) GROUP BY night` |
| 5 | On-time % night / day | **80.31% / 66.58%** | `100.0*AVG(delivered_minutes<=promised_minutes) GROUP BY night` |
| 6 | Margin/order night / day | **−₹24.36 / +₹94.88** (excl. refund adj.: −₹21.52 / +₹97.17) | see margin build-up in M2; night store cost ₹20,60,800 ÷ 29,343 |
| 7 | Most negative night city | **Hyderabad, −₹54.67/order** | M2 city table, `ORDER BY margin_per_order LIMIT 1` |
| 8 | Night repeat rate | **85.72%** (7,687 of 8,968 night customers ordered ≥2×) | per-customer night count, share with count ≥ 2 |
| 9 | Refund rate night / day | **2.72%** (₹3,78,998 / ₹1,39,40,154), **1.81%** (₹15,03,783 / ₹8,30,63,651) | −SUM(refund GMV) ÷ delivered GMV, by original night/day |
| 10 | Duplicate rows removed | **3,702** | raw rows − rows after dedupe on `order_id` |
| 11 | Raw UTC-stamped rows | **102,224** | `COUNT(*) WHERE source_system='legacy_pos'` (trailing `Z`) |
| 12 | Night orders/assigned user, free vs control | **0.747 vs 0.650, lift +14.85%** (15,754 vs 13,589 orders; 21,098 vs 20,902 users) | night orders ÷ assigned users per group (ITT) |

## M4 — Experiment readout (free delivery vs control)

Unit of randomisation = assigned user; intention-to-treat throughout.

- **Balance:** groups 21,098 vs 20,902; city mix within 0.5pp; pre-launch
  orders/user 3.408 vs 3.414 (p=0.83), pre GMV/user ₹1,962 vs ₹1,973
  (p=0.53), pre AOV ₹575.66 vs ₹578.49 (p=0.13). One flag: pre-launch active
  share 86.82% vs 85.77% (+1.05pp, p=0.002) — small, and order/GMV balance
  is clean, but worth disclosing as a possible chance imbalance.
- **Conversion** (≥1 night order): 21.53% vs 21.18%, +0.35pp
  (95% CI −0.43 to +1.14pp, p=0.38) — **no significant conversion effect**.
- **Frequency:** 0.747 vs 0.650 orders/assigned user, +0.097
  (CI +0.067 to +0.126, p<0.001); per active user 3.47 vs 3.07
  (post-treatment conditioning — descriptive only). The lift is repeat
  frequency among existing night users, not new-user conversion.
- **AOV:** ₹475.54 vs ₹474.54, +₹0.99 (CI −₹4.19 to +₹6.18, p=0.71) — no effect.
- **Margin/order before store cost:** ₹34.43 vs ₹59.13, **−₹24.70**
  (CI −₹25.86 to −₹23.54) — almost exactly the ₹25 fee waived. After equal
  store-cost allocation: −₹35.80 vs −₹11.10.
- **Margin/assigned user before store cost:** ₹25.71 vs ₹38.44, −₹12.73
  (CI −₹14.35 to −₹11.12, p<0.001). Free delivery destroys margin per user
  despite +14.9% orders; GMV/user +₹46.57 does not cover the fee subsidy.
- **Novelty:** lift decays monotonically-ish — wk1 +36.6%, wk2 +27.2%,
  wk3 +12.0%, wk4 +14.4%, wk5 +10.2%, wk6 +12.5%, wk7 +7.5%, **wk8 −0.03%**.
  Weeks 1–4 +22.4% vs weeks 5–8 +7.5%. Classic novelty effect; the
  steady-state lift is ~0–7%, not 14.9%.

Could the experiment result be wrong? The frequency lift is real but
front-loaded; the headline +14.85% overstates the steady state. The small
pre-launch active-share imbalance (+1.05pp, p=0.002) could flatter the
treatment group slightly, but order/GMV balance is clean and the margin
conclusion (−₹25/order ≈ the fee) does not depend on it.

## M5 — Dashboard

Live Streamlit dashboard (`app.py`): filters for city, hour band, week since
launch and experiment group; KPI cards for orders, GMV, AOV, margin/order,
repeat rate and on-time %; drill-downs by hour band, city × night/day, week,
experiment group and hour, with a toggle for night store-cost allocation so
the +₹45.87 → −₹24.36 bridge is visible. Numbers match this report exactly
(same cleaned data file).

## M6 — CFO memo (1 page)

**Decision: keep night delivery, fix its fixed-cost footprint, and end
free delivery.**

Nights lose ₹24.36/order after store costs (≈₹7.1L over 8 weeks) while days
earn ₹94.88. But that loss is a fixed-cost allocation, not a broken basket:
each night order contributes +₹45.87 before store cost, night repeat rate
is 85.72%, on-time performance is better at night (80.31% vs 66.58%), and
Bengaluru is already near break-even (−₹4.69/order).

**Evidence**
1. **The store cost is the whole loss.** ₹70.23/order at 524 orders/night
   vs a +₹45.87 pre-store contribution. Break-even is ≈803 orders/night, or
   store cost ≤ ~₹1,503/store/night, or ~₹24/order of AOV/fee uplift.
2. **It is a two-city problem.** Hyderabad (−₹54.67) and Gurugram (−₹53.49)
   run the same 4 night stores as Bengaluru on half the volume; night AOV
   is ₹471–478 everywhere, so baskets are not the issue. Fewer night stores
   or city-selective nights in those two cities closes most of the gap.
3. **Free delivery does not pay.** +14.85% orders/user overall, but no
   conversion effect (+0.35pp, p=0.38), no AOV effect (+₹0.99, p=0.71),
   −₹12.73 margin/assigned user, and the lift decays from +36.6% in week 1
   to −0.03% in week 8. We are renting frequency that disappears.

**Risks**
- Night demand is decaying as novelty wears off (forecast slope
  −52 orders/week); break-even volume gets harder, not easier, without a
  reason to order.
- No daytime halo: night users' daytime ordering is identical to others'
  (3.439 vs 3.437 day orders/user; DiD ≈ 0), so "habit building" is not
  evidenced yet.
- Refund rate is higher at night (2.72% vs 1.81% of GMV) — quality/ops at
  night needs watching as volume scales.

**Ask:** approve (a) ending the free-delivery waiver, (b) reducing night
stores in Hyderabad/Gurugram (or pausing nights there) until volume covers
fixed cost, and (c) re-testing night economics after 4 weeks at the
steady-state (post-novelty) demand level.

## M7 — AI judgment

**Where AI helped.** AI (Muse) helped write the cleaning/analysis code
(`analysis.py`), the dashboard (`app.py`), this report's structure, and the
SQL in `queries.sql`; it also suggested the checks to run (duplicate-pair
timestamp differences, refund linkage, balance tests, novelty-by-week).

**How I checked it.** Every headline number is produced by one reproducible
script and verified by 8 internal cross-checks (raw = deduped + duplicates;
status split sums; night + day = since-launch; experiment orders = night
orders; city net GMV sums; hour bands sum; weekly night sum; every refund
links to a delivered order). Key definitions were verified against the data
itself: duplicate pairs differ by exactly 5:30 (confirming `legacy_pos`=UTC,
`app`=IST), pre-launch night delivered orders are 0 after conversion
(confirming the launch boundary), and refund stamps are exactly +6h after
the original order. Dashboard KPIs were checked against the report numbers
on the same cleaned file.

**One place it was wrong.** The first dataset link in the brief
(`.../releases/download/v1/zippto_night_owl_v1.zip`) returned 404, and the
initial assumption was that the dataset would simply download from the
brief; it only became available via the portal link (v1.1). A second wrong
assumption, caught by the data: treating duplicates as exact duplicate rows
would have removed only 1,133 rows — the real duplicates (3,702) differ in
timestamp format and city spelling, so dedupe must be on `order_id`.

## Bonus

- **Do night users order more during the day?** Night users (8,968) vs
  others (33,032): day orders/user since launch 3.439 vs 3.437; day
  GMV/user ₹1,977 vs ₹1,978. DiD (day orders/week, pre→post, adopters vs
  others) = **−0.007/week ≈ 0**. No evidence nights build a daytime habit;
  night demand looks incremental but not halo-generating. (Adoption is
  self-selected — descriptive, not causal.)
- **4-week night demand forecast** (OLS trend on 8 weekly totals, slope
  −52 orders/week): wk9 3,436 (PI 3,162–3,710), wk10 3,384 (3,091–3,678),
  wk11 3,332 (3,017–3,648), wk12 3,281 (2,942–3,620). Wide intervals; the
  trend is driven by novelty decay, so treat as an upper-bound planning
  number.

## Caveats

1. Refund attribution: headline numbers attribute refunds to the original
   order (stamp is +6h). Row-stamp attribution would change Q2/Q6/Q9 night
   splits.
2. Duplicate definition: same `order_id` across systems (3,702). Exact-row
   dedupe only (1,133) would double-count 2,569 orders.
3. UTC conversion assumes `legacy_pos`=UTC, `app`=IST (verified: duplicate
   pairs differ by exactly 5:30; pre-launch night delivered orders = 0 after
   conversion).
4. Store-night denominator: all 896 store-nights charged; 0 had zero
   orders, so including/excluding zero-order nights does not change Q6 here.
5. Experiment: user-level ITT; order-level AOV/margin CIs ignore within-user
   clustering (user-level versions in `results/results.json` agree).
   Active-user frequency conditions on post-treatment behaviour.
6. Margin includes refund adjustment 0.22×refund GMV; excl-refund Q6 given
   in M3.
