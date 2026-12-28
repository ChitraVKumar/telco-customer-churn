# Who leaves, what it costs, and who to call first

A study of customer churn at a telecom company with 7,043 customers.

## Summary

Keeping a customer is usually cheaper than winning a new one, but a retention team cannot call
everyone. This project measures what churn costs, finds where it is concentrated, and ranks customers
so the team can start with those most likely to leave.

- **Churn costs $139,131 a month.** 1,869 customers left (26.5%), and they paid 30.5% of monthly revenue.
- **The loss is concentrated.** First-year fiber customers on monthly contracts are 13% of customers but 38% of the lost revenue.
- **The model makes outreach more efficient.** Contacting the riskiest 20% of customers reaches 51% of churners, against 43% for a simple rule and 20% for random calls.
- **The bill is a misleading signal.** Churners pay more on average only because more of them have fiber.

## 1. Where customers leave

**Contract and internet service.** More than half of fiber customers on monthly contracts left. On a
two-year contract, 7% of fiber customers did.

![Churn rate by contract and internet service](images/churn_by_contract_and_internet.png)

**Time as a customer.** The first year is the most dangerous, and risk keeps falling after that.

| Tenure | Customers | Churn rate |
|---|---|---|
| 0-12 months | 2,186 | **47.4%** |
| 13-24 months | 1,024 | 28.7% |
| 25-48 months | 1,594 | 20.4% |
| 49-72 months | 2,239 | 9.5% |

**Payment method.** Customers paying by electronic check left at 45.3%, compared with 15% to 19% for the
other methods. They account for 61% of the lost revenue.

**Support add-ons.** Internet customers with online security or tech support left far less often than
those without.

![Churn rate with and without each add-on](images/churn_by_addon.png)

## 2. Where the money goes

Splitting customers by contract, internet service and tenure shows how few groups drive the loss. The
five below account for 82% of it.

| Contract | Internet | Tenure | Customers | Churn rate | Lost each month |
|---|---|---|---|---|---|
| Month-to-month | Fiber | 0-12 months | 916 | 70.2% | **$53,178** |
| Month-to-month | Fiber | 25-48 months | 521 | 43.4% | $20,762 |
| Month-to-month | Fiber | 13-24 months | 425 | 50.6% | $19,047 |
| Month-to-month | DSL | 0-12 months | 690 | 42.5% | $13,352 |
| Month-to-month | Fiber | 49-72 months | 266 | 29.3% | $7,495 |

This table comes from a [SQL query](sql/churn_kpis.sql) that ranks segments and adds up their share
with window functions.

## 3. Do high bills drive people away?

At first it looks that way. Customers who left paid $74 a month on average and those who stayed paid
$61. Comparing customers on the same internet service reverses the result: in every group, the
customers who left were paying **less**.

![Average monthly bill of customers who stayed and who left](images/monthly_bill_by_internet.png)

Fiber costs the most and also has the highest churn, which pulls up the overall average for churners.
A general discount would therefore be the wrong conclusion. The better question is why fiber customers
leave, and this data cannot answer it.

## 4. Predicting who will leave

I compared three models with five-fold cross-validation on 5,282 customers, and kept 1,761 aside for
one final test.

| Model | Cross-validated AUC |
|---|---|
| **Logistic regression** | **0.850** |
| Gradient boosting | 0.847 |
| Random forest | 0.846 |

*AUC is the chance that the model ranks a customer who left above one who stayed. 0.5 is guessing.*

The scores are too close to separate, so I chose logistic regression because it is the easiest to
explain. On the test customers its AUC was **0.851**, against 0.798 for the rule "shortest contract
first, then newest".

**What that means for a retention team.** Of the 352 test customers the model ranked riskiest, 68% did
leave. They include 51% of all churners and 54.5% of the lost revenue.

![Churners reached as more customers are contacted](images/model_gains.png)

**Can the percentages be trusted?** Yes, on this data. When the model gives a group a 58% average risk,
about 60% of that group left.

![Predicted and actual churn by risk group](images/risk_groups.png)

**What the model relies on.** With other factors held equal, a two-year contract cuts the odds of leaving
to about a fifth, and fiber multiplies them by 2.5. Electronic check matters less than it first
appears: its effect shrinks to 1.4 times the odds of paying by card, because many of those customers
also have fiber and monthly contracts.

![Main risk factors](images/risk_factors.png)

## 5. What I would recommend

1. **Start with first-year fiber customers on monthly contracts.** Offer a one-year plan in the first few months, when the risk is highest.
2. **Ask why fiber customers leave.** Check service quality, support and competitor offers before cutting prices.
3. **Try including online security or tech support** for new internet customers, and compare with a group that does not get it.
4. **Use the ranked list for outreach.** [`customers_to_contact.csv`](reports/customers_to_contact.csv) has the 100 current customers with the highest risk. In total, 481 current customers score 50% or more, and they pay $37,248 a month.
5. **Treat automatic payment as a small test.** The raw gap is large, but the adjusted effect is modest.

## 6. Limits and next steps

- **Patterns are not proof of cause.** Customers who choose a two-year contract may already be more loyal. A controlled test of each offer would show its real effect.
- **One snapshot in time.** The data has no dates, so the model was tested on other customers and not on a later period.
- **No cost figures.** The data does not say what an offer costs or how often it works, so I have not estimated savings.
- **Sample data.** IBM created this dataset about a fictional company. The method carries over to real data, but the figures do not.

## 7. How I built it

| Step | Tools |
|---|---|
| Clean the data and calculate the KPIs | pandas |
| Calculate the KPIs again from the raw file and compare | SQL (SQLite), pytest |
| Build the interactive dashboard | Power BI, DAX |
| Compare, test and explain the models | scikit-learn |
| Chart the results | Matplotlib |

**Choices in the model**

- I left out the monthly bill because it largely repeats the list of services, and total charges because they roughly equal the bill times tenure. Keeping them would blur the effect of each service.
- I left out gender. Churn is almost the same for men and women, and an offer should not depend on it.
- Tenure is on a log scale, because one extra month matters more to a new customer than to an old one.
- Customers on the contact list are scored by models that did not see them during training.

[`src/churn_analysis.py`](src/churn_analysis.py) produces every chart in this report except the Power BI
dashboard, and writes the figures to [`reports/`](reports). The [notebook](churn_analysis.ipynb) shows the
work step by step.

**Data source:** [Telco Customer Churn](https://www.kaggle.com/datasets/blastchar/telco-customer-churn), IBM sample dataset, via Kaggle.
