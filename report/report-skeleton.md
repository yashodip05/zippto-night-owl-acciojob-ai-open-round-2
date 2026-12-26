# Zippto Night Owl — report skeleton (fill from real numbers only)

Deadline Sun 27 Dec 2026, 11:59pm IST · target submit Sat 26 Dec · 20-min AI walkthrough after.
Definitions to lock first and reuse everywhere: IST hour bands (00–04 = night),
refunds/test orders excluded from headline metrics, margin formula below.

## M1 Data quality (12)
Run `profile_dataset.py` on the unzipped data first, then complete:
| Issue | Rows affected | Fix | Count before | Count after |
|---|---|---|---|---|
| Exact duplicates | | | | |
| City spelling variants | | | | |
| UTC vs IST timestamps | | convert to IST before hour banding | | |
| Refunds (negative rows) | | flag, exclude from headlines | | |
| Test orders | | | | |

## M2 Unit economics (18)
Contribution margin/order = net revenue (GMV − discounts) − rider cost − packaging − store cost allocation.
| Hour band | City | Orders | AOV | Net revenue/order | Rider | Packaging | Store | Margin/order |
|---|---|---:|---:|---:|---:|---:|---:|---:|
Verdict: are nights (00–04) margin-positive, where, and driven by what?

## M3 The 12 questions (20)
| # | Question | Answer | Exact query (file/line) | Filters/definitions |
|---|---|---|---|---|

## M4 Free-delivery experiment (20)
1. Randomisation unit (user or order?) — this decides the test; never treat orders as independent if users were randomised.
2. Balance check: pre-period activity, city mix, customer mix by group.
3. Effects with significance + confidence intervals: conversion, frequency, AOV, margin/order.
4. Novelty effect: effect by week — does it fade?

## M5 Dashboard (12)
Orders, GMV, AOV, margin/order, repeat rate, on-time %. Filters: city, hour band, week,
experiment group, with drill-down. Test on the live public link, not just locally.

## M6 CFO memo (10) — write last, from computed numbers only
Decision in one line · 3 evidence points · risks/what would change the decision.

## M7 AI judgment (8)
Where AI helped · how each output was checked · one place AI was wrong and how it was caught.
(Already logged: dataset link returned 404, so no analysis was invented on guessed data.)

## Walkthrough prep
1. One cleaning decision you can defend (timezone is strongest).
2. How margin was computed, including cost-allocation choices.
3. Why the experiment result could be wrong (unit, novelty, contamination, CIs).
