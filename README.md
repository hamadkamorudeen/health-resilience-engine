# Health System Resilience Engine
**Team 275 · Team Pulse · Oloyede Abiola · Adamu Nasiru Jamai · Hamad Kamorudeen**

**Live app:** https://health-resilience-engine-m9slebzvgvrvvxfra26ibb.streamlit.app/

**Pitch deck:** [docs/Health_Resilience_Engine_Deck.pdf](docs/Health_Resilience_Engine_Deck.pdf)

**10Alytics Global Hackathon 2026 · Track 1: Health · SDG 12 (Responsible Consumption and Production)**

> **Synthetic data notice:** the dataset was simulated for a training challenge. Findings describe this scenario and are not real-world evidence.

## The problem
Health systems must serve more patients while using fewer resources. Which of 32 countries are most strained, which recovered from the pandemic shock, and which get the most from their spending and staff? And how much hospital capacity can be unlocked **without building a single bed**?

## What this app does
| Tab | Question answered |
|---|---|
| 1 · The story | How did ICU, ED and elective care absorb and recover from the shock? |
| 2 · Country scorecard | Strain index vs recovery score for 32 countries |
| 3 · Efficiency frontier | Who beats expectation given spend and workforce? |
| 4 · Workforce | Burnout/vacancy trends, what drives ED speed, a burnout what-if |
| 5 · Hidden capacity | Bed-days and beds unlockable by closing length-of-stay and readmission gaps (adjustable) |
| 6 · UK spotlight | UK vs EU members, and the fast-recovering Nordics and Germany |
| 7 · Disease trends | CVD, diabetes, cancer (with the "recorded ≠ true" caveat) |
| 8 · Method | Every formula, assumption and null result |

## Headline findings (this dataset)
- ICU occupancy returned to baseline by **2023 Q2**, but ED 4-hour performance is still about **9.6 points** below pre-pandemic and **all 32 countries** remain over 5 points short.
- ED performance bottomed in **2022 Q3 (64.6%)**, after the acute phase. Elective waits peaked at **17.1 weeks in 2021 Q1**.
- Within a region, ED 4-hour performance falls about **1 point per 1-point rise in burnout** (within-region R² 0.57).
- Closing within-country length-of-stay and readmission gaps could free about **4.9% of occupied bed-days** (full gap), about 190 M bed-days a year; the app lets you choose how much to capture.
- UK elective waits are **+99% vs 2019** against **+28%** for EU members; UK vacancy rate is 13.6% vs 7.2%.
- Reported honestly as null: length of stay and readmissions did not move with the pandemic; no staffing link for ICU occupancy.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
Data lives in `data/`. `pipeline.py` builds all indices; `analysis.ipynb` reproduces every number.

## Deploy (free, public link)
1. Push this folder to a public GitHub repository.
2. Go to share.streamlit.io, sign in with GitHub, choose the repo, main file `app.py`, Deploy.

## Repository layout
```
app.py            Streamlit dashboard
pipeline.py       indices, waste estimate, workforce model, headlines
analysis.ipynb    executed notebook (EDA, models, charts)
data/             the five source CSVs
outputs/          processed CSVs (country indices, region capacity estimates, time series)
docs/             pitch deck (PDF and PowerPoint)
```

## Limits
- No supplies, procurement, energy or waste-tonnage fields exist in the data, so supply waste and emissions are **not measured**. The emissions line appears only if the user enters their own kg CO2e per bed-day.
- Efficiency regression uses 32 countries: a ranking aid, not a causal estimate.
- Workforce what-if uses associations, not proven causation.
