# How much monitoring does India need to measure its air?

Comparing six sampling designs on 7,136 city-days of CPCB PM2.5 data from 2019.

Air-quality monitoring is expensive, so agencies sample days instead of measuring every day. This project treats the full 2019 CPCB daily PM2.5 record for Indian cities as a known population. It draws samples of the same size (n = 446) under six designs and checks each estimate against the true value.

This was a group mini-project for the Sampling Techniques course (STA405-6). I led the stratified-sampling unit and wrote the Python analysis: data cleaning, estimation, ANOVA, F-tests and the comparison table.

![Relative efficiency of each design](outputs/figures/f3_relative_efficiency.png)

## Key results

| Design | Estimated mean PM2.5 (µg/m³) | Relative efficiency vs SRSWOR |
|---|---|---|
| SRSWOR | 59.07 | 1.00 |
| SRSWR | 56.12 | 0.94 |
| Stratified, proportional allocation | 61.55 | 1.23 |
| Stratified, Neyman allocation | 61.89 | 1.35 |
| **Systematic (k = 16)** | **58.71** | **4.66** |
| Cluster (city-month) | 52.39 | 0.05 |

True population mean: **58.96 µg/m³**. 34% of city-days were above the 60 µg/m³ national 24-hour limit.

- **Systematic sampling was 4.7× as efficient as simple random sampling.** PM2.5 within a city moves slowly and follows the seasons, so an evenly spaced schedule covers that trend well.
- **Stratifying by season** (winter, pre-monsoon, monsoon, post-monsoon) with Neyman allocation cut variance by about 35%. Winter PM2.5 runs about 3× monsoon levels.
- **Cluster sampling did badly.** Days within one city-month are close to copies of each other (design effect ≈ 18.5), so 433 clustered days carry about as much information as 24 random ones.
- In a **500-run Monte Carlo simulation**, all six designs were close to unbiased, but their precision differed about 9-fold.
- CPCB's twice-weekly monitoring schedule (NAMP) is already a systematic design. The results support keeping a fixed schedule within each city, with cities as strata.

## Method

1. **Frame**: CPCB daily city-level readings (29,531 rows, 26 cities, 2015–2020), cleaned to 7,136 city-days with valid PM2.5 for 2019.
2. **Sample size**: planned from the 2018 data (S = 56.54) for a ±5 µg/m³ margin at 95% confidence. This gives n = 446, which fits a systematic interval of k = 16.
3. **Designs**: SRSWOR, SRSWR, stratified (proportional and Neyman), systematic and cluster sampling.
4. **Evaluation**: estimates of the mean and of the exceedance proportion, standard errors, confidence intervals, relative efficiency, ANOVA and F-tests, plus a 500-repetition simulation.

## Figures

| | |
|---|---|
| ![Season boxplot](outputs/figures/f1_season_boxplot.png) | ![Cluster heatmap](outputs/figures/f2_cluster_heatmap.png) |
| ![Confidence intervals](outputs/figures/f4_ci_forest.png) | ![Monte Carlo](outputs/figures/f6_monte_carlo.png) |

## Run it

```bash
pip install pandas numpy scipy matplotlib openpyxl
```

Download `city_day.csv` from the Kaggle dataset [Air Quality Data in India](https://www.kaggle.com/datasets/rohanrao/air-quality-data-in-india) (data sourced from CPCB). Put it in `data/`, then run:

```bash
python analysis.py
```

The script writes `outputs/results.json`, the tables in `outputs/tables/`, the figures in `outputs/figures/` and the workbook `outputs/Annexure.xlsx`. The random seed is fixed (2026), so results can be reproduced.

## Repository layout

```
analysis.py          full analysis pipeline
outputs/figures/     charts used in the report
outputs/tables/      strata, clusters, comparison, simulation and sample-size tables
diagrams/            method and data-flow diagrams (HTML sources and PNG)
```

## Data

Source: Central Pollution Control Board (CPCB), via the Kaggle dataset linked above. The raw data is not included in this repository.
