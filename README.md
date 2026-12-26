# Telco Customer Churn Analysis

**Which customers leave a telecom company, and how much revenue walks out with them? An analysis of 7,043 customers in Python and pandas, with an interactive Power BI dashboard.**

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![Matplotlib](https://img.shields.io/badge/Matplotlib-11557c)
![Jupyter](https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-F2C811?logo=powerbi&logoColor=black)

## The business question

Losing a customer costs more than keeping one. Before a retention team can act, it needs to know **who is most likely to leave** and **what that churn costs each month**.

## Key findings

| | |
|---|---|
| Customers analysed | **7,043** |
| Overall churn rate | **26.5%** (1,869 customers) |
| Monthly revenue lost to churn | **$139,131** (30.5% of $456,117) |
| Avg monthly bill: churned vs stayed | **$74.44** vs **$61.27** |

**1. Contract type is the strongest signal.**
Month-to-month customers churn at **42.7%**, compared with **11.3%** on one-year and **2.8%** on two-year contracts. That's about 15× higher for month-to-month than for two-year.

![Churn rate by contract type](images/churn_by_contract.png)

**2. The first year is the danger zone.**

| Tenure | Churn rate |
|---|---|
| 0–12 months | **47.4%** |
| 13–24 months | 28.7% |
| 25–48 months | 20.4% |
| 49–72 months | 9.5% |

**3. Churners pay more.**
Customers who left were paying about 21% more per month on average. Together they account for **30.5% of monthly revenue** while being 26.5% of customers.

**4. Electronic-check payers are the biggest risk.**

| Payment method | Churn rate |
|---|---|
| Electronic check | **45.3%** |
| Mailed check | 19.1% |
| Bank transfer (automatic) | 16.7% |
| Credit card (automatic) | 15.2% |

Electronic-check customers churn at about 3× the rate of automatic payers, and they account for **$84,289 of the $139,131** lost each month (**about 61% of lost revenue**).

## Power BI dashboard

![Telco Customer Churn Dashboard](images/dashboard.png)

An interactive dashboard (`churn_dashboard.pbix`) built on the cleaned data exported from the notebook (`telco_churn_clean.csv`):
- **KPI cards:** Churn Rate and Revenue Lost
- **Charts:** churn rate by contract type and by tenure group (sorted in time order)
- **Payment method slicer:** every visual updates when a payment method is selected

DAX measures:

```DAX
Churn Rate = DIVIDE( SUM(telco_churn_clean[Churned]), COUNTROWS(telco_churn_clean) )

Revenue Lost = CALCULATE( SUM(telco_churn_clean[MonthlyCharges]), telco_churn_clean[Churned] = 1 )
```

## What I'd recommend

- **Move new month-to-month customers onto longer contracts early**, for example with a discount for switching to a one-year plan in the first few months.
- **Focus retention on the first 12 months**, such as onboarding check-ins and a review around month 6.
- **Check pricing for high-bill customers**, since churners skew towards higher monthly charges.
- **Move electronic-check customers to automatic payment**, for example with a small one-time discount; this group drives about 61% of lost revenue.

## Data preparation

- Loaded 7,043 rows × 21 columns
- `TotalCharges` was stored as text; converted it to numeric and found **11 blanks**, all customers with **0 months' tenure** (new sign-ups not yet billed), so filled them with 0
- Created a 0/1 `Churned` flag and tenure bands for grouping
- Exported the cleaned table to `telco_churn_clean.csv` for Power BI (original file left untouched)

## Run it yourself

```bash
git clone https://github.com/ChitraVKumar/telco-customer-churn.git
cd telco-customer-churn
pip install pandas matplotlib jupyter
jupyter notebook churn_analysis.ipynb
```

## Data

[Telco Customer Churn](https://www.kaggle.com/datasets/blastchar/telco-customer-churn): IBM sample dataset, via Kaggle. Included here as `telco_churn.csv`.

## Next steps

- Churn by internet service and add-ons (tech support, online security)
- SQL versions of the KPI queries
- A churn-prediction model (logistic regression) to score customers by risk

## Tools

Python · pandas · Matplotlib · Jupyter · Power BI · DAX
