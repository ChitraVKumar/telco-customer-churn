# Telco Customer Churn Analysis

**Which customers leave a telecom company, what does it cost, and who should the retention team call first?**

An analysis of 7,043 customers using Python, SQL and Power BI, with a model that ranks customers by
their risk of leaving.

**[Read the full report](REPORT.md)** · [Open the notebook](churn_analysis.ipynb) · [See the SQL](sql/churn_kpis.sql) · [See the code](src/churn_analysis.py)

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-SQLite-003B57?logo=sqlite&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?logo=powerbi&logoColor=black)

![Churners reached by the model on test customers](images/model_gains.png)

## Key results

| | |
|---|---|
| **26.5% of customers left** | 1,869 of 7,043, taking **$139,131** a month with them (30.5% of monthly revenue). |
| **One segment causes 38% of the loss** | First-year fiber customers on monthly contracts are 13% of customers, and 70% of them left. |
| **Contracts matter most** | Churn is **42.7%** on month-to-month contracts, 11.3% on one-year and 2.8% on two-year. |
| **The model finds half the churners in 20% of customers** | Contacting the riskiest fifth reaches **51%** of churners. A simple contract-and-tenure rule reaches 43%. |
| **High bills are not the cause they seem to be** | Churners pay more overall, but less than other customers on the same internet service. |

## Power BI dashboard

![Telco Customer Churn Dashboard](images/dashboard.png)

`churn_dashboard.pbix` shows the churn rate and lost revenue by contract and tenure. Choosing a
payment method updates every visual. It is built on the cleaned table exported by the notebook, with
these DAX measures:

```DAX
Churn Rate = DIVIDE( SUM(telco_churn_clean[Churned]), COUNTROWS(telco_churn_clean) )

Revenue Lost = CALCULATE( SUM(telco_churn_clean[MonthlyCharges]), telco_churn_clean[Churned] = 1 )
```

## How it works

1. **Clean.** Fixes `TotalCharges`, which is stored as text and blank for 11 customers who have not been billed yet.
2. **Measure.** Calculates churn and lost revenue by contract, tenure, payment method, internet service and add-on.
3. **Cross-check.** Calculates the KPIs again in SQL from the raw file. Tests confirm that both versions agree.
4. **Predict.** Compares three models, then tests the chosen one on 1,761 customers it has not seen.
5. **Act.** Ranks current customers by risk in [`reports/customers_to_contact.csv`](reports/customers_to_contact.csv).

## Run it

The data is included and the analysis takes under a minute. Tested with Python 3.13.

```bash
git clone https://github.com/ChitraVKumar/telco-customer-churn.git
cd telco-customer-churn
pip install -r requirements.txt

python src/churn_analysis.py          # rebuilds the charts and everything in reports/
python -m pytest                      # checks the cleaning, the SQL and the model inputs
jupyter notebook churn_analysis.ipynb
```

## What is in the repository

| Path | Contents |
|---|---|
| `REPORT.md` | Findings, recommendations, method and limits |
| `churn_analysis.ipynb` | The analysis step by step, with outputs |
| `churn_dashboard.pbix` | Interactive Power BI dashboard |
| `sql/churn_kpis.sql` | The cleaning view and seven KPI queries ([results](reports/sql_results.md)) |
| `src/churn_analysis.py` | Cleaning, model and charts |
| `tests/` | Automated checks |
| `reports/` | Metrics, SQL results and the ranked customer list, written by the script |
| `telco_churn.csv` | The original data |

## Skills shown

- **Data analysis:** KPI design, segmentation, finding a misleading average, turning results into recommendations
- **SQL:** views, CTEs, window functions, conditional aggregation
- **Python:** pandas, scikit-learn pipelines, Matplotlib, pytest
- **Machine learning:** cross-validation, a held-out test, comparison with a simple rule, probability checks
- **Business intelligence:** Power BI, DAX

## Data

[Telco Customer Churn](https://www.kaggle.com/datasets/blastchar/telco-customer-churn), an IBM sample
dataset, via Kaggle. It describes a fictional company, so the customers are not real people.
