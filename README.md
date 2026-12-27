# Zippto Night Owl — are late-night orders making or losing money?

AccioJob India AI Open, Round 2 (Data Analyst Gen AI, Build).
Night delivery (00:00–04:00 IST) launched 28 Sep 2026 in 4 cities, with the
delivery fee waived for a random half of users. This project settles, with
data, whether nights make or lose money and whether free delivery pays.

**Headline:** night margin **−₹24.36/order** after night store cost
(+₹45.87 before it) vs day **+₹94.88/order**; free delivery lifts orders
+14.85%/user overall but with no conversion/AOV effect, −₹12.73 margin per
assigned user, and a lift that decays to ~0 by week 8.

## Live dashboard

https://zippto-night-owl-yashodip.streamlit.app/

## Run the dashboard locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Filters: city, hour band, week since launch, experiment group.
KPIs: orders, GMV, AOV, margin/order, repeat rate, on-time %.
Toggle allocates the fixed night store cost (₹70.23/night order).

## Reproduce the analysis

```bash
# place the raw dataset CSVs in data/ (orders.csv, customers.csv,
# stores.csv, riders.csv, experiment_assignment.csv, cost_sheet.json,
# cost_rider_by_hour.csv), then:
python3 analysis.py     # writes results/ (results.json, answers_12.csv, ...)
```

`analysis.py` runs 8 internal cross-checks and prints the headline answers.
The dashboard reads the compact cleaned file
`data/cleaned_orders_since_launch.csv.gz` (173,726 delivered orders since
launch), so it runs without the raw dataset.

## Repo structure

```
app.py            Streamlit dashboard (M5)
report.md         Full report: M1 data quality, M2 unit economics,
                  M3 12 questions, M4 experiment, M6 CFO memo, M7 AI judgment
queries.sql       The 12 questions in SQL (DuckDB/SQLite style, cleaned table)
analysis.py       Reproducible cleaning + analysis pipeline (all numbers)
requirements.txt  Python dependencies
data/             cleaned_orders_since_launch.csv.gz (dashboard input),
                  cleaned_all_statuses.csv.gz (SQL input)
results/          results.json, answers_12.csv, margin/experiment CSVs
```

## Definitions (locked)

Night = 00:00–04:00 IST; since launch = ≥ 28 Sep 2026. `legacy_pos`
timestamps are UTC → converted to IST; `app` timestamps are IST. Duplicates
deduplicated on `order_id` (3,702 rows; only 1,133 exact-row dupes). Test
orders removed; cancelled excluded. Refunds (negative rows, stamped +6h)
attributed to the original order. Net revenue = 0.22×(GMV−discount) +
delivery fee; packaging ₹7; rider cost by hour; night store cost
₹2,300 × 16 stores × 56 nights = ₹20,60,800. See `report.md` for caveats.
