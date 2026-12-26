# Zippto Night Owl — AccioJob India AI Open Round 2

**Track:** Data Analyst (Gen AI), Build · **Author:** Yashodip Kamble
**Deadline:** Sunday 27 December 2026, 11:59 PM IST

## The question
Zippto, a 10-minute grocery app, launched midnight–4 AM delivery in 4 cities
8 weeks ago and waived the delivery fee for a random half of users. The CFO
says nights burn cash; Growth says nights build habit. This project settles
it with data: **does midnight–4 AM delivery make or lose money, and did free
delivery help or hurt?**

## Deliverables (M1–M7)
| # | Item | Where |
|---|---|---|
| M1 | Data-quality audit: issue, rows affected, fix, before/after counts | `report/` |
| M2 | Contribution margin per order by hour band and city | `report/`, `sql/` |
| M3 | The 12 business questions, each with its exact query | `sql/`, `report/` |
| M4 | Free-delivery experiment readout: randomisation check, significance, CIs, novelty effect | `notebooks/`, `report/` |
| M5 | Live dashboard: orders, GMV, AOV, margin/order, repeat rate, on-time % (filters: city, hour band, week, experiment group) | `dashboard/` + live link below |
| M6 | One-page CFO memo: decision, 3 evidence points, risks | `report/` |
| M7 | AI judgment log: where AI helped, how it was checked, where it was wrong | `report/` |

**Live dashboard:** _link added once deployed and tested_
**Report:** _PDF added in `report/` once analysis is complete_

## Definitions (locked, used everywhere)
- All timestamps converted to **IST** before hour-banding; **night = 00:00–04:00 IST**.
- Refunds (negative rows) and test orders are flagged and excluded from headline metrics.
- **Contribution margin/order = net revenue (GMV − discounts) − rider cost − packaging − store cost allocation.**

## How to reproduce
1. Place the raw dataset CSVs in `data/raw/` (raw files are never edited).
2. `python notebooks/profile_dataset.py data/raw report/dataset_profile.md` — first-pass M1 profile.
3. Cleaning + analysis scripts/notebooks in `notebooks/`; queries in `sql/`.
4. Dashboard: `streamlit run dashboard/app.py` (see `dashboard/requirements.txt`).

## Status
Work in progress. Analysis starts from the official dataset only — no
numbers in this repo are estimated or invented.
