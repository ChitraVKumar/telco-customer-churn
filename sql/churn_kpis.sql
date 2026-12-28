-- Churn KPIs in SQL (SQLite).
-- The raw CSV is loaded unchanged into the table telco_raw. The view below
-- cleans it, and each query after it answers one business question.
-- Run everything with: python src/churn_analysis.py

-- name: setup
CREATE VIEW customers AS
SELECT
    customerID,
    Contract,
    PaymentMethod,
    InternetService,
    OnlineSecurity,
    OnlineBackup,
    DeviceProtection,
    TechSupport,
    CAST(tenure AS INTEGER)                               AS tenure,
    CAST(MonthlyCharges AS REAL)                          AS MonthlyCharges,
    -- 11 new customers have a blank total because they have not been billed yet
    COALESCE(CAST(NULLIF(TRIM(TotalCharges), '') AS REAL), 0) AS TotalCharges,
    CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END             AS churned,
    CASE
        WHEN CAST(tenure AS INTEGER) <= 12 THEN '0-12 months'
        WHEN CAST(tenure AS INTEGER) <= 24 THEN '13-24 months'
        WHEN CAST(tenure AS INTEGER) <= 48 THEN '25-48 months'
        ELSE '49-72 months'
    END                                                   AS tenure_group
FROM telco_raw;

-- name: overall
-- How many customers left, and what did they pay each month?
SELECT
    COUNT(*)                                              AS customers,
    SUM(churned)                                          AS churned,
    ROUND(100.0 * AVG(churned), 1)                        AS churn_rate_pct,
    ROUND(SUM(MonthlyCharges), 2)                         AS monthly_revenue,
    ROUND(SUM(MonthlyCharges * churned), 2)               AS revenue_lost,
    ROUND(100.0 * SUM(MonthlyCharges * churned) / SUM(MonthlyCharges), 1) AS revenue_lost_pct
FROM customers;

-- name: by_contract
-- Which contracts lose the most customers and revenue?
SELECT
    Contract,
    COUNT(*)                                              AS customers,
    ROUND(100.0 * AVG(churned), 1)                        AS churn_rate_pct,
    ROUND(SUM(MonthlyCharges * churned), 2)               AS revenue_lost,
    ROUND(100.0 * SUM(MonthlyCharges * churned)
          / SUM(SUM(MonthlyCharges * churned)) OVER (), 1) AS share_of_lost_pct
FROM customers
GROUP BY Contract
ORDER BY churn_rate_pct DESC;

-- name: by_tenure
-- When in the relationship do customers leave?
SELECT
    tenure_group,
    COUNT(*)                                              AS customers,
    ROUND(100.0 * AVG(churned), 1)                        AS churn_rate_pct
FROM customers
GROUP BY tenure_group
ORDER BY MIN(tenure);

-- name: by_payment
-- Which payment methods go with churn, and how much of the loss is theirs?
SELECT
    PaymentMethod,
    COUNT(*)                                              AS customers,
    ROUND(100.0 * AVG(churned), 1)                        AS churn_rate_pct,
    ROUND(SUM(MonthlyCharges * churned), 2)               AS revenue_lost,
    ROUND(100.0 * SUM(MonthlyCharges * churned)
          / SUM(SUM(MonthlyCharges * churned)) OVER (), 1) AS share_of_lost_pct
FROM customers
GROUP BY PaymentMethod
ORDER BY churn_rate_pct DESC;

-- name: by_addon
-- Among internet customers, does having a support add-on go with lower churn?
WITH addons AS (
    SELECT 'Online security' AS addon, OnlineSecurity AS has_it, churned FROM customers WHERE InternetService <> 'No'
    UNION ALL
    SELECT 'Tech support', TechSupport, churned FROM customers WHERE InternetService <> 'No'
    UNION ALL
    SELECT 'Online backup', OnlineBackup, churned FROM customers WHERE InternetService <> 'No'
    UNION ALL
    SELECT 'Device protection', DeviceProtection, churned FROM customers WHERE InternetService <> 'No'
)
SELECT
    addon,
    ROUND(100.0 * AVG(CASE WHEN has_it = 'No'  THEN churned END), 1) AS churn_without_pct,
    ROUND(100.0 * AVG(CASE WHEN has_it = 'Yes' THEN churned END), 1) AS churn_with_pct
FROM addons
GROUP BY addon
ORDER BY churn_without_pct - churn_with_pct DESC;

-- name: bill_by_service
-- Do churners pay more once customers with the same internet service are compared?
SELECT
    InternetService,
    COUNT(*)                                              AS customers,
    ROUND(100.0 * AVG(churned), 1)                        AS churn_rate_pct,
    ROUND(AVG(CASE WHEN churned = 0 THEN MonthlyCharges END), 2) AS avg_bill_stayed,
    ROUND(AVG(CASE WHEN churned = 1 THEN MonthlyCharges END), 2) AS avg_bill_churned
FROM customers
GROUP BY InternetService
ORDER BY churn_rate_pct DESC;

-- name: top_segments
-- Which few segments account for most of the lost revenue?
WITH segments AS (
    SELECT
        Contract,
        InternetService,
        tenure_group,
        COUNT(*)                      AS customers,
        100.0 * AVG(churned)          AS churn_rate,
        SUM(MonthlyCharges * churned) AS revenue_lost
    FROM customers
    GROUP BY Contract, InternetService, tenure_group
),
ranked AS (
    SELECT
        *,
        RANK() OVER (ORDER BY revenue_lost DESC)      AS loss_rank,
        SUM(revenue_lost) OVER (ORDER BY revenue_lost DESC) AS running_loss,
        SUM(revenue_lost) OVER ()                     AS total_loss
    FROM segments
)
SELECT
    loss_rank,
    Contract,
    InternetService,
    tenure_group,
    customers,
    ROUND(churn_rate, 1)                              AS churn_rate_pct,
    ROUND(revenue_lost, 2)                            AS revenue_lost,
    ROUND(100.0 * running_loss / total_loss, 1)       AS cumulative_share_pct
FROM ranked
WHERE loss_rank <= 5
ORDER BY loss_rank;
