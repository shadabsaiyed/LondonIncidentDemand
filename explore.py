"""Explore the development period and illustrate how category demand varies."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

out = Path(__file__).resolve().parent / "output"
panel = pd.read_csv(out/"weekly.csv",parse_dates=["week"])
dev = panel[panel.week.dt.year<2022].copy()
stats = dev.groupby("category").n.agg(["count","mean","median","std","min","max"]).round(2)
stats.to_csv(out/"development_summary.csv")
weekly = dev.pivot(index="week", columns="category", values="n")
axes = weekly.plot(subplots=True,sharex=True,figsize=(10,7),legend=False,color="#245766")
for ax, category in zip(axes, weekly.columns):
    ax.set(title=category,ylabel="Incidents")
plt.tight_layout()
plt.savefig(out/"development.png",dpi=150)
plt.close()
print(stats.to_string())
