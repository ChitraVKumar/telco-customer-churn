# SQL results

Written by `src/churn_analysis.py` from [`sql/churn_kpis.sql`](../sql/churn_kpis.sql).

## How many customers left, and what did they pay each month?

| customers | churned | churn_rate_pct | monthly_revenue | revenue_lost | revenue_lost_pct |
|---|---|---|---|---|---|
| 7043 | 1869 | 26.5 | 456116.6 | 139130.85 | 30.5 |

## Which contracts lose the most customers and revenue?

| Contract | customers | churn_rate_pct | revenue_lost | share_of_lost_pct |
|---|---|---|---|---|
| Month-to-month | 3875 | 42.7 | 120847.1 | 86.9 |
| One year | 1473 | 11.3 | 14118.45 | 10.1 |
| Two year | 1695 | 2.8 | 4165.3 | 3.0 |

## When in the relationship do customers leave?

| tenure_group | customers | churn_rate_pct |
|---|---|---|
| 0-12 months | 2186 | 47.4 |
| 13-24 months | 1024 | 28.7 |
| 25-48 months | 1594 | 20.4 |
| 49-72 months | 2239 | 9.5 |

## Which payment methods go with churn, and how much of the loss is theirs?

| PaymentMethod | customers | churn_rate_pct | revenue_lost | share_of_lost_pct |
|---|---|---|---|---|
| Electronic check | 2365 | 45.3 | 84288.75 | 60.6 |
| Mailed check | 1612 | 19.1 | 16803.6 | 12.1 |
| Bank transfer (automatic) | 1544 | 16.7 | 20091.9 | 14.4 |
| Credit card (automatic) | 1522 | 15.2 | 17946.6 | 12.9 |

## Among internet customers, does having a support add-on go with lower churn?

| addon | churn_without_pct | churn_with_pct |
|---|---|---|
| Online security | 41.8 | 14.6 |
| Tech support | 41.6 | 15.2 |
| Online backup | 39.9 | 21.5 |
| Device protection | 39.1 | 22.5 |

## Do churners pay more once customers with the same internet service are compared?

| InternetService | customers | churn_rate_pct | avg_bill_stayed | avg_bill_churned |
|---|---|---|---|---|
| Fiber optic | 3096 | 41.9 | 93.93 | 88.13 |
| DSL | 2421 | 19.0 | 60.21 | 49.08 |
| No | 1526 | 7.4 | 21.14 | 20.37 |

## Which few segments account for most of the lost revenue?

| loss_rank | Contract | InternetService | tenure_group | customers | churn_rate_pct | revenue_lost | cumulative_share_pct |
|---|---|---|---|---|---|---|---|
| 1 | Month-to-month | Fiber optic | 0-12 months | 916 | 70.2 | 53178.3 | 38.2 |
| 2 | Month-to-month | Fiber optic | 25-48 months | 521 | 43.4 | 20762.05 | 53.1 |
| 3 | Month-to-month | Fiber optic | 13-24 months | 425 | 50.6 | 19046.9 | 66.8 |
| 4 | Month-to-month | DSL | 0-12 months | 690 | 42.5 | 13351.9 | 76.4 |
| 5 | Month-to-month | Fiber optic | 49-72 months | 266 | 29.3 | 7494.75 | 81.8 |
