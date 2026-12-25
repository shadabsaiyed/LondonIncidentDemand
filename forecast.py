from pathlib import Path
import sys

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
MODEL_DIR = ROOT / "models"
MODEL_PATH = MODEL_DIR / "forecast.joblib"
CANDIDATES = ["previous_week", "four_week_mean", "seasonal_52", "boosted"]
COLS = ["lag1", "lag2", "lag4", "lag52", "mean4", "mean13", "sin", "cos", "is_fire", "is_false"]
GROUPS = {"Fire", "False Alarm", "Special Service"}


def features(panel):
    f = panel.sort_values(["category", "week"]).copy()
    by = f.groupby("category")["n"]
    for k in [1, 2, 4, 52]:
        f[f"lag{k}"] = by.shift(k)
    for k in [4, 13]:
        f[f"mean{k}"] = by.transform(lambda s: s.shift().rolling(k).mean())
    phase = 2*np.pi*(f.week.dt.day_of_year-1)/365.25
    f["sin"], f["cos"] = np.sin(phase), np.cos(phase)
    f["is_fire"] = f.category.eq("Fire").astype(int)
    f["is_false"] = f.category.eq("False Alarm").astype(int)
    return f.dropna(subset=COLS)


def fit(rows):
    return HistGradientBoostingRegressor(loss="poisson", max_iter=120, learning_rate=.05,
               max_leaf_nodes=7, min_samples_leaf=15, l2_regularization=1, early_stopping=False,
               random_state=42).fit(rows[COLS], rows.n)


def score(rows, model):
    p = rows[["week","category","n"]].copy()
    p["previous_week"], p["four_week_mean"], p["seasonal_52"] = rows.lag1, rows.mean4, rows.lag52
    p["boosted"] = model.predict(rows[COLS])
    return p


def summarize(p):
    records = []
    for label, frame in [("All", p), *list(p.groupby("category"))]:
        for method in CANDIDATES:
            error = frame[method] - frame.n
            records.append((label,method,error.abs().mean(),(error.pow(2).mean())**.5,
                            error.mean(),error.abs().sum()/frame.n.sum() if frame.n.sum() else np.nan))
    return pd.DataFrame(records, columns=["segment","method","mae","rmse","bias","wape"])


def main():
    panel = pd.read_csv(OUT/"weekly.csv",parse_dates=["week"])
    assert set(panel.category)==GROUPS and panel.n.ge(0).all()
    weeks = pd.date_range("2018-01-01","2023-12-18",freq="W-MON")
    assert len(panel)==312*3 and not panel.duplicated(["week","category"]).any()
    assert set(panel.week)==set(weeks)
    f = features(panel)
    valid = f[f.week.dt.year==2022]
    val = score(valid,fit(f[f.week.dt.year<2022]))
    ranking = summarize(val)
    ranking.to_csv(OUT/"validation.csv", index=False)
    # In a tie prefer the earlier, simpler method in CANDIDATES.
    winner = ranking[ranking.segment=="All"].sort_values("mae", kind="stable").iloc[0].method
    test = score(f[f.week.dt.year==2023],fit(f[f.week.dt.year<2023]))
    test["selected"] = test[winner]
    test.to_csv(OUT/"backtest.csv",index=False)
    summary = summarize(test)
    summary.to_csv(OUT/"metrics.csv",index=False)
    fig, axes = plt.subplots(3,1,figsize=(10,8),sharex=True,constrained_layout=True)
    for ax,(name,t) in zip(axes,test.groupby("category",sort=True)):
        ax.plot(t.week,t.n,label="Observed",color="#214057")
        ax.plot(t.week,t.selected,label="Forecast",color="#ce6e32")
        ax.set_ylabel("Incidents")
        ax.set_title(name,loc="left")
    axes[0].legend()
    fig.suptitle("One-week-ahead workload | London, 2023")
    fig.savefig(OUT/"backtest.png",dpi=160)
    plt.close(fig)
    # Fit only the artifact needed for the selected forecasting rule.
    final = fit(f) if winner=="boosted" else None
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(
    {"method": winner, "estimator": final, "features": COLS},
    MODEL_PATH
    )
    print("2022-selected method:",winner)
    print(summary[summary.segment=="All"].to_string(index=False))


def next_week():
    bundle = joblib.load(MODEL_PATH)
    panel = pd.read_csv(OUT/"weekly.csv",parse_dates=["week"])
    last = panel.week.max()
    dates = pd.date_range(end=last,periods=52,freq="W-MON")
    recent = panel[panel.week.isin(dates)]
    if (set(recent.category)!=GROUPS or len(recent)!=156 or recent.n.isna().any()
        or (recent.n<0).any() or recent.duplicated(["week","category"]).any() or dates[-1]!=last):
        raise ValueError("Expected 52 complete Monday-start weeks for each category.")
    future = pd.DataFrame({"category":sorted(GROUPS),"week":last+pd.Timedelta(weeks=1),"n":np.nan})
    row = features(pd.concat([recent,future],ignore_index=True))
    row = row[row.week>last].copy()
    method = bundle["method"]
    baseline = {"previous_week":"lag1","four_week_mean":"mean4","seasonal_52":"lag52"}
    row["forecast"] = (row[baseline[method]] if method in baseline
                       else bundle["estimator"].predict(row[bundle["features"]]))
    row[["week","category","forecast"]].to_csv(OUT/"next_week.csv",index=False)


if __name__ == "__main__":
    with threadpool_limits(limits=2):
        if sys.argv[1:]==["train"]:
            main()
        elif sys.argv[1:]==["predict"]:
            next_week()
        else:
            raise SystemExit("Usage: python forecast.py train | predict")
