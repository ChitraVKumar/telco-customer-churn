import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import churn_analysis as churn


@pytest.fixture(scope="module")
def df():
    return churn.load_customers()


@pytest.fixture(scope="module")
def sql():
    return churn.run_sql()


def test_cleaning_keeps_every_customer(df):
    assert len(df) == 7043
    assert df["customerID"].is_unique
    assert not df.isna().any().any()


def test_blank_totals_are_new_customers(df):
    assert (df.loc[df["TotalCharges"] == 0, "tenure"] == 0).all()
    assert (df["TotalCharges"] == 0).sum() == 11


def test_sql_overall_matches_pandas(df, sql):
    assert sql["overall"].iloc[0].to_dict() == pytest.approx(churn.kpis(df))


@pytest.mark.parametrize("query, key, column", [
    ("by_contract", "Contract", "Contract"),
    ("by_tenure", "tenure_group", "TenureGroup"),
    ("by_payment", "PaymentMethod", "PaymentMethod"),
    ("bill_by_service", "InternetService", "InternetService"),
])
def test_sql_groups_match_pandas(df, sql, query, key, column):
    groups = df.groupby(column, observed=True)["Churned"]
    table = sql[query].set_index(key)
    assert table["customers"].to_dict() == groups.size().to_dict()
    assert table["churn_rate_pct"].to_dict() == pytest.approx(
        (100 * groups.mean()).to_dict(), abs=0.051)


def test_sql_addons_match_pandas(df, sql):
    internet = df[df["InternetService"] != "No"]
    table = sql["by_addon"].set_index("addon")
    for column, label in churn.ADDONS.items():
        rate = 100 * internet.groupby(column)["Churned"].mean()
        assert table.loc[label, "churn_without_pct"] == pytest.approx(rate["No"], abs=0.051)
        assert table.loc[label, "churn_with_pct"] == pytest.approx(rate["Yes"], abs=0.051)


def test_top_segment_matches_pandas(df, sql):
    top = sql["top_segments"].iloc[0]
    rows = df[(df["Contract"] == top["Contract"])
              & (df["InternetService"] == top["InternetService"])
              & (df["TenureGroup"].astype(str) == top["tenure_group"])]
    assert len(rows) == top["customers"]
    lost = (rows["MonthlyCharges"] * rows["Churned"]).sum()
    assert lost == pytest.approx(top["revenue_lost"], abs=0.01)


def test_features_do_not_contain_the_answer(df):
    flipped = df.assign(Churned=1 - df["Churned"], Churn="Yes")
    pd.testing.assert_frame_equal(churn.features(df), churn.features(flipped))


def test_gains_curve():
    y = [1, 1, 0, 0]
    assert churn.found_at(y, [4, 3, 2, 1], 0.5) == 1.0
    assert churn.found_at(y, [1, 2, 3, 4], 0.5) == 0.0
    # Ties earn no credit for the order of the rows.
    assert churn.found_at(y, np.zeros(4), 0.5) == 0.5


def test_contact_list_has_only_current_customers(df):
    contact, _ = churn.customers_to_contact(df, size=50)
    left = df.loc[df["Churned"] == 1, "customerID"]
    assert len(contact) == 50
    assert not contact["customerID"].isin(left).any()
    assert contact["ChurnRisk"].is_monotonic_decreasing
