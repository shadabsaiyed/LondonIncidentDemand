from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd

from forecast import COLS, features

out = Path(__file__).resolve().parent / "output"
panel = pd.read_csv(out/"weekly.csv",parse_dates=["week"])
p = pd.read_csv(out/"backtest.csv")
ranking = pd.read_csv(out/"validation.csv").query("segment == 'All'")
winner = ranking.sort_values("mae",kind="stable").iloc[0].method
metrics = pd.read_csv(out/"metrics.csv")
expected = metrics[(metrics.segment=="All") & (metrics.method==winner)].iloc[0].mae
assert len(p)==153 and p.week.nunique()==51 and not p.duplicated(["week","category"]).any()
assert np.isfinite(p.selected).all() and p.selected.ge(0).all()
assert np.isclose((p.selected-p.n).abs().mean(),expected)
pred = pd.read_csv(out/"next_week.csv")
assert len(pred)==3 and pred.category.nunique()==3 and pred.week.eq("2023-12-25").all()
assert np.isfinite(pred.forecast).all() and pred.forecast.ge(0).all()
day = pd.Timestamp("2022-03-07")
mask = (panel.week == day) & panel.category.eq("Fire")
before = features(panel).loc[mask,COLS]
changed = panel.copy()
changed.loc[mask,"n"] += 10000
pd.testing.assert_frame_equal(before, features(changed).loc[mask,COLS])
with sqlite3.connect(":memory:") as db:
    for d, monday in [("2023-01-08","2023-01-02"),("2023-01-09","2023-01-09")]:
        assert db.execute("SELECT date(?,'-6 days','weekday 1')",(d,)).fetchone()[0]==monday
print("Verified test MAE, week boundaries, target leakage check and next-week output.")
