# 🦉 Zippto Night Owl

**Should a 10-minute grocery app keep delivering from midnight to 4 AM?**

### 🔗 [Live dashboard](https://zipptonightowlrepo-2mnxnkggujb2ajpkxygczg.streamlit.app/) · 📄 [Report and CFO memo](report.pdf)

## The decision
1. **End free night delivery** and charge ₹25.
2. **Keep nights in Bengaluru and Mumbai.**
3. **Stop the current night setup in Gurugram and Hyderabad.**

## Key findings (since launch, 28 Sep 2026)

| Metric | Night | Day |
|---|---|---|
| Contribution margin per order | **-₹21.52** | ₹97.17 |
| Average order value | ₹475.08 | ₹575.30 |
| On-time delivery | 80.31% | 66.58% |
| Refund rate | 2.72% | 1.81% |

- **Store cost drives the loss.** A night order earns ₹48.71 before ₹70.23 of store cost.
- **The free-delivery lift faded.** Night orders per user rose 14.9% over 8 weeks, but the lift fell from 36.6% in week 1 to 0.0% in week 8.
- **Caveat:** margin follows the cost sheet and does not deduct refunds. Deducting them in full gives -₹34.44 per night order, and Bengaluru and Mumbai may not be profitable even at ₹25.

## How it works

```mermaid
flowchart LR
  A[Raw CSVs] --> B[DuckDB cleaning]
  B --> C[12 business answers]
  B --> D[Economics and A/B test]
  B --> E[Streamlit dashboard]
  C --> F[Report and CFO memo]
  D --> F
```

**Cleaning:** 340,249 raw rows to 316,981 delivered orders. Removed 3,702 duplicates, unified city spellings, converted UTC to IST, excluded test and cancelled orders, and linked refunds to their orders.

## Also included
- 4-week night demand forecast
- Day-time ordering behaviour of night users
- "Ask the data" page: keyword-based, no AI model, limited set of questions

## Run it
Unzip the dataset into `raw/`, then:

```bash
pip install -r requirements.txt
python build.py
python analysis/experiment.py
python analysis/crosscheck.py
streamlit run app.py
```

## Project layout
| Path | Contents |
|---|---|
| `sql/` | Cleaning and question queries |
| `analysis/` | Experiment, forecast and cross-check |
| `app.py`, `pages/` | Dashboard |
| `data/` | Cleaned data used by the dashboard |

*Built with AI assistance (Claude). See the AI judgment section of the report.*
