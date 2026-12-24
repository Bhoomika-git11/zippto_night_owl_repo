# Zippto Night Owl
Do midnight-to-4 AM deliveries make money, and did free delivery help?

1. Unzip the dataset CSVs and JSON into `raw/` (not committed).
2. `pip install -r requirements.txt`
3. `python build.py` cleans the data and answers the 12 questions (`sql/`, DuckDB).
4. `python analysis/experiment.py` runs unit economics, the experiment, novelty and forecast.
5. `python analysis/crosscheck.py` re-checks headline numbers in pandas.
6. `streamlit run app.py` opens the dashboard (uses the committed `data/*.parquet`).

`make_report.py` builds `report.pdf`.

## Ask the data
Needs `ANTHROPIC_API_KEY` in Streamlit secrets (never commit it). Set a spend limit on the key, since the app is public and the 10-question cap is per session only.
