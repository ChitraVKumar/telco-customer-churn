"""Telco customer churn: KPIs, SQL checks, churn model and charts.

Run from anywhere:  python src/churn_analysis.py
Rebuilds images/, reports/metrics.json, reports/sql_results.md and
reports/customers_to_contact.csv.
"""
import json
import re
import sqlite3
from pathlib import Path

import matplotlib

if __name__ == "__main__":
    matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_predict,
    cross_val_score,
    train_test_split,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "telco_churn.csv"
SQL = ROOT / "sql" / "churn_kpis.sql"
IMAGES = ROOT / "images"
REPORTS = ROOT / "reports"

SEED = 42
CONTACT_SHARE = 0.20  # the share of customers a retention team could contact

ADDONS = {
    "OnlineSecurity": "Online security",
    "TechSupport": "Tech support",
    "OnlineBackup": "Online backup",
    "DeviceProtection": "Device protection",
}
NUMERIC = ["log_tenure"]
YES_NO = [
    "SeniorCitizen", "Partner", "Dependents", "PhoneService", "MultipleLines",
    *ADDONS, "StreamingTV", "StreamingMovies", "PaperlessBilling",
]
CATEGORICAL = {
    "Contract": ["Month-to-month", "One year", "Two year"],
    "InternetService": ["DSL", "Fiber optic", "No"],
    "PaymentMethod": [
        "Credit card (automatic)", "Bank transfer (automatic)",
        "Electronic check", "Mailed check",
    ],
}


# ---------------------------------------------------------------- data

def load_customers(path=DATA):
    """Read the raw file and apply the same cleaning as the notebook."""
    df = pd.read_csv(path)
    # Blank totals belong to new customers who have not been billed yet.
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0)
    df["Churned"] = (df["Churn"] == "Yes").astype(int)
    df["TenureGroup"] = pd.cut(
        df["tenure"],
        bins=[0, 12, 24, 48, 72],
        labels=["0-12 months", "13-24 months", "25-48 months", "49-72 months"],
        include_lowest=True,
    )
    return df


def kpis(df):
    lost = df.loc[df["Churned"] == 1, "MonthlyCharges"].sum()
    total = df["MonthlyCharges"].sum()
    return {
        "customers": len(df),
        "churned": int(df["Churned"].sum()),
        "churn_rate_pct": round(100 * df["Churned"].mean(), 1),
        "monthly_revenue": round(total, 2),
        "revenue_lost": round(lost, 2),
        "revenue_lost_pct": round(100 * lost / total, 1),
    }


# ---------------------------------------------------------------- SQL

def read_queries(path=SQL):
    """Split the SQL file into {name: statement} using its '-- name:' lines."""
    parts = re.split(r"^-- name: (\w+)\s*$", path.read_text(encoding="utf-8"), flags=re.M)
    return dict(zip(parts[1::2], (p.strip() for p in parts[2::2])))


def run_sql(path=DATA):
    """Load the raw CSV into SQLite and return each query's result."""
    queries = read_queries()
    with sqlite3.connect(":memory:") as connection:
        pd.read_csv(path, dtype=str).to_sql("telco_raw", connection, index=False)
        connection.executescript(queries.pop("setup"))
        results = {name: pd.read_sql(sql, connection) for name, sql in queries.items()}
    connection.close()
    return results


def write_sql_results(results, path=REPORTS / "sql_results.md"):
    queries = read_queries()
    lines = ["# SQL results", "",
             "Written by `src/churn_analysis.py` from "
             "[`sql/churn_kpis.sql`](../sql/churn_kpis.sql).", ""]
    for name, table in results.items():
        question = queries[name].splitlines()[0].removeprefix("-- ")
        lines += [f"## {question}", "",
                  "| " + " | ".join(table.columns) + " |",
                  "|" + "---|" * len(table.columns)]
        lines += ["| " + " | ".join(str(v) for v in row) + " |"
                  for row in table.itertuples(index=False)]
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------- model

def features(df):
    """Model inputs, all known before a customer leaves.

    The bill is left out because it is the sum of the services already listed,
    and total charges because it is roughly bill x tenure. Gender is left out
    because churn barely differs by it and offers should not depend on it.
    """
    X = pd.DataFrame(index=df.index)
    X["log_tenure"] = np.log1p(df["tenure"])
    for column in YES_NO:
        X[column] = df[column].isin(["Yes", 1]).astype(int)
    for column in CATEGORICAL:
        X[column] = df[column]
    return X


def build(model):
    """Preprocessing and model in one pipeline, so nothing is fitted on test data."""
    encoder = OneHotEncoder(categories=list(CATEGORICAL.values()), drop="first",
                            sparse_output=False)
    prepare = ColumnTransformer(
        [("num", StandardScaler(), NUMERIC),
         ("cat", encoder, list(CATEGORICAL)),
         ("yes", "passthrough", YES_NO)],
        verbose_feature_names_out=False,
    )
    return make_pipeline(prepare, model)


def candidates():
    return {
        "Logistic regression": build(LogisticRegression(max_iter=2000)),
        "Random forest": build(RandomForestClassifier(
            n_estimators=300, min_samples_leaf=10, random_state=SEED, n_jobs=-1)),
        "Gradient boosting": build(GradientBoostingClassifier(
            n_estimators=150, max_depth=2, random_state=SEED)),
    }


def rule_score(df):
    """What a team could do without a model: shortest contract, then newest."""
    order = df["Contract"].map({"Month-to-month": 2, "One year": 1, "Two year": 0})
    return order * 100 - df["tenure"]


def gains(y, score):
    """Share of all churners found as more customers are contacted.

    Tied scores are averaged, so the order of the file cannot help or hurt.
    """
    grouped = pd.DataFrame({"y": np.asarray(y), "s": np.asarray(score)}).groupby("s")["y"]
    table = grouped.agg(["size", "sum"]).sort_index(ascending=False).cumsum()
    contacted = np.r_[0, table["size"] / len(y)]
    found = np.r_[0, table["sum"] / np.sum(y)]
    return contacted, found


def found_at(y, score, share=CONTACT_SHARE):
    return float(np.interp(share, *gains(y, score)))


def evaluate(df):
    """Compare models on training data, then test the chosen one once."""
    X, y = features(df), df["Churned"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=SEED)
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    comparison = {}
    for name, model in candidates().items():
        scores = cross_val_score(model, X_train, y_train, cv=folds, scoring="roc_auc")
        comparison[name] = {"auc": round(scores.mean(), 3), "sd": round(scores.std(), 3)}

    model = candidates()["Logistic regression"].fit(X_train, y_train)
    test = df.loc[X_test.index].assign(
        risk=model.predict_proba(X_test)[:, 1], rule=lambda d: rule_score(d))
    test["RiskGroup"] = pd.qcut(test["risk"].rank(method="first"), 10, labels=range(1, 11))

    top = test.nlargest(round(CONTACT_SHARE * len(test)), "risk")
    lost = test["MonthlyCharges"] * test["Churned"]
    results = {
        "cross_validation": comparison,
        "train_customers": len(X_train),
        "test_customers": len(test),
        "test_churners": int(y_test.sum()),
        "test_auc": round(roc_auc_score(y_test, test["risk"]), 3),
        "test_average_precision": round(average_precision_score(y_test, test["risk"]), 3),
        "rule_auc": round(roc_auc_score(y_test, test["rule"]), 3),
        "contact_share_pct": round(100 * CONTACT_SHARE),
        "contacted": len(top),
        "contacted_churn_rate_pct": round(100 * top["Churned"].mean(), 1),
        "churners_found_pct": round(100 * found_at(y_test, test["risk"]), 1),
        "rule_churners_found_pct": round(100 * found_at(y_test, test["rule"]), 1),
        "lost_revenue_found_pct": round(100 * lost[top.index].sum() / lost.sum(), 1),
        "mean_predicted_risk_pct": round(100 * test["risk"].mean(), 1),
        "actual_test_churn_pct": round(100 * y_test.mean(), 1),
    }
    return model, test, results


def odds_ratios(model):
    names = model[:-1].get_feature_names_out()
    return pd.Series(np.exp(model[-1].coef_[0]), index=names).sort_values()


def customers_to_contact(df, size=100):
    """Current customers ranked by risk, each scored by a model that never saw them."""
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    risk = cross_val_predict(candidates()["Logistic regression"], features(df),
                             df["Churned"], cv=folds, method="predict_proba")[:, 1]
    current = df.assign(ChurnRisk=risk.round(3))[df["Churned"] == 0]
    columns = ["customerID", "ChurnRisk", "MonthlyCharges", "tenure", "Contract",
               "InternetService", "TechSupport", "OnlineSecurity", "PaymentMethod"]
    ranked = current.sort_values(["ChurnRisk", "MonthlyCharges"], ascending=False)
    return ranked[columns].head(size), current


# ---------------------------------------------------------------- charts

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE, GRAY = "#257de0", "#f47230", "#b4b4b4"


def set_style():
    plt.rcParams.update({
        "figure.facecolor": "white", "font.size": 11, "text.color": INK,
        "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "axes.titleweight": "bold",
        "axes.titlesize": 13, "axes.titlelocation": "left", "axes.titlepad": 14,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
        "xtick.color": MUTED, "ytick.color": MUTED, "grid.color": GRID,
        "xtick.major.size": 0, "ytick.major.size": 0, "legend.frameon": False,
    })


def save(fig, name):
    fig.tight_layout()
    fig.savefig(IMAGES / f"{name}.png", dpi=160)
    plt.close(fig)


def bare_bars(ax):
    """Bars carry their own labels, so the value axis is not needed."""
    ax.spines["left"].set_visible(False)
    ax.set_yticks([])


def chart_heatmap(df):
    groups = df.groupby(["Contract", "InternetService"])["Churned"]
    order = ["Fiber optic", "DSL", "No"]
    rate = 100 * groups.mean().unstack()[order]
    size = groups.size().unstack()[order]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    blues = matplotlib.colors.LinearSegmentedColormap.from_list(
        "blues", ["#eef5fe", "#84b9f3", "#257de0", "#0e3d7e"])
    ax.pcolormesh(rate.to_numpy(), cmap=blues, vmin=0, vmax=60, edgecolor="white", linewidth=3)
    for (i, j), value in np.ndenumerate(rate.to_numpy()):
        ax.text(j + 0.5, i + 0.5, f"{value:.1f}%\n", ha="center", va="center", fontsize=14,
                fontweight="bold", color="white" if value > 28 else INK)
        ax.text(j + 0.5, i + 0.66, f"{size.iloc[i, j]:,} customers", ha="center",
                va="center", fontsize=9.5, color="white" if value > 28 else MUTED)
    ax.set_xticks([0.5, 1.5, 2.5], ["Fiber optic", "DSL", "No internet"])
    ax.set_yticks([0.5, 1.5, 2.5], rate.index)
    ax.invert_yaxis()
    ax.spines[:].set_visible(False)
    ax.set_title("Churn rate by contract and internet service")
    save(fig, "churn_by_contract_and_internet")


def paired_bars(ax, labels, first, second, names, colors, fmt):
    x = np.arange(len(labels))
    for offset, values, name, color in zip((-0.19, 0.19), (first, second), names, colors):
        bars = ax.bar(x + offset, values, width=0.35, color=color, label=name)
        ax.bar_label(bars, fmt=fmt, padding=3, color=INK, fontsize=10)
    ax.set_xticks(x, labels)
    bare_bars(ax)
    ax.set_ylim(0, max(*first, *second) * 1.3)
    ax.legend(loc="upper right", ncols=2)


def chart_addons(sql):
    table = sql["by_addon"]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    paired_bars(ax, table["addon"], table["churn_without_pct"], table["churn_with_pct"],
                ("Without it", "With it"), (GRAY, BLUE), "%.1f%%")
    ax.set_title("Churn rate of internet customers, with and without each add-on")
    save(fig, "churn_by_addon")


def chart_bills(df, sql):
    table = sql["bill_by_service"].set_index("InternetService").loc[["Fiber optic", "DSL", "No"]]
    overall = df.groupby("Churned")["MonthlyCharges"].mean()
    fig, ax = plt.subplots(figsize=(8, 4.4))
    paired_bars(ax, ["All customers", "Fiber optic", "DSL", "No internet"],
                [overall[0], *table["avg_bill_stayed"]],
                [overall[1], *table["avg_bill_churned"]],
                ("Stayed", "Left"), (BLUE, ORANGE), "$%.0f")
    ax.axvline(0.5, color=GRID, linewidth=1.5)
    ax.set_title("Average monthly bill: customers who stayed and who left")
    save(fig, "monthly_bill_by_internet")


def chart_gains(test):
    y = test["Churned"]
    fig, ax = plt.subplots(figsize=(7.5, 5))
    lines = (("risk", "Churn model", BLUE), ("rule", "Simple rule", ORANGE))
    for column, name, color in lines:
        contacted, found = gains(y, test[column])
        ax.plot(100 * contacted, 100 * found, color=color, linewidth=2, label=name)
    ax.plot([0, 100], [0, 100], color=GRAY, linewidth=1.5, linestyle="--", label="Random calls")
    share, found = 100 * CONTACT_SHARE, 100 * found_at(y, test["risk"])
    ax.plot(share, found, "o", color=BLUE, markersize=9, markeredgecolor="white",
            markeredgewidth=2)
    ax.annotate(f"Contact {share:.0f}%,\nreach {found:.0f}% of churners", (share, found),
                xytext=(3, 72), color=INK,
                arrowprops={"arrowstyle": "-", "color": GRAY, "shrinkB": 7})
    ax.set(xlim=(0, 100), ylim=(0, 102), xlabel="Customers contacted, riskiest first (%)",
           ylabel="Churners reached (%)")
    ax.grid(True)
    ax.legend(loc="lower right")
    ax.set_title("Churners reached on test customers")
    save(fig, "model_gains")


def chart_risk_groups(test):
    table = test.groupby("RiskGroup", observed=True)[["risk", "Churned"]].mean() * 100
    fig, ax = plt.subplots(figsize=(8, 4.4))
    ax.bar(range(1, 11), table["Churned"], width=0.7, color=BLUE, label="Actually left")
    for x, (predicted, actual) in enumerate(table.to_numpy(), start=1):
        ax.annotate(f"{actual:.0f}%", (x, max(predicted, actual)), xytext=(0, 8),
                    textcoords="offset points", ha="center", fontsize=10)
    ax.plot(range(1, 11), table["risk"], "o", color=ORANGE, markersize=9,
            markeredgecolor="white", markeredgewidth=1.5, label="Predicted by the model")
    bare_bars(ax)
    ax.set_ylim(0, table.to_numpy().max() * 1.12)
    ax.set_xticks(range(1, 11))
    ax.set_xlabel("Test customers in ten equal groups, lowest risk to highest")
    ax.legend(loc="upper left")
    ax.set_title("Predicted and actual churn by risk group")
    save(fig, "risk_groups")
    return table.round(1)


FACTOR_LABELS = {
    "Contract_One year": "One-year contract (vs monthly)",
    "Contract_Two year": "Two-year contract (vs monthly)",
    "InternetService_Fiber optic": "Fiber internet (vs DSL)",
    "InternetService_No": "No internet (vs DSL)",
    "PaymentMethod_Electronic check": "Electronic check (vs card)",
    "TechSupport": "Has tech support",
    "OnlineSecurity": "Has online security",
    "PaperlessBilling": "Paperless billing",
    "SeniorCitizen": "Senior citizen",
}


def chart_factors(ratios):
    shown = ratios[list(FACTOR_LABELS)].sort_values()
    fig, ax = plt.subplots(figsize=(8, 4.8))
    colors = [ORANGE if r > 1 else BLUE for r in shown]
    ax.barh([FACTOR_LABELS[k] for k in shown.index], shown - 1, left=1, height=0.6, color=colors)
    ax.set_xscale("log")
    ax.set_xlim(shown.min() / 1.35, shown.max() * 1.35)
    ax.set_xticks([])
    ax.minorticks_off()
    for i, ratio in enumerate(shown):
        ax.annotate(f"{ratio:.2f}x", (ratio, i), xytext=(5 if ratio > 1 else -5, 0),
                    textcoords="offset points", va="center",
                    ha="left" if ratio > 1 else "right", color=INK, fontsize=10)
    ax.axvline(1, color=MUTED, linewidth=1)
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.set_title("Change in the odds of leaving, other factors held equal", x=-0.4)
    save(fig, "risk_factors")


# ---------------------------------------------------------------- run

def main():
    IMAGES.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    set_style()

    df = load_customers()
    sql = run_sql()
    write_sql_results(sql)
    model, test, results = evaluate(df)
    ratios = odds_ratios(model)

    chart_heatmap(df)
    chart_addons(sql)
    chart_bills(df, sql)
    chart_gains(test)
    groups = chart_risk_groups(test)
    chart_factors(ratios)

    contact, current = customers_to_contact(df)
    contact.to_csv(REPORTS / "customers_to_contact.csv", index=False)
    high = current[current["ChurnRisk"] >= 0.5]

    metrics = {
        "kpis": kpis(df),
        "model": results,
        "risk_groups": groups.rename(columns={"risk": "predicted_pct", "Churned": "actual_pct"})
                             .to_dict(orient="index"),
        "odds_ratios": ratios.round(2).to_dict(),
        "current_customers": {
            "total": len(current),
            "risk_50pct_or_more": len(high),
            "their_monthly_bills": round(high["MonthlyCharges"].sum(), 2),
        },
    }
    (REPORTS / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
