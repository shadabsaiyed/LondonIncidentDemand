
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"

df = pd.read_csv(OUT / "backtest.csv", parse_dates=["week"])

# Residual = Actual - Forecast
df["residual"] = df["n"] - df["selected"]
df["absolute_error"] = df["residual"].abs()

# 1. Category-level residual statistics
summary = df.groupby("category").agg(
    mean_residual=("residual", "mean"),
    residual_std=("residual", "std"),
    mae=("absolute_error", "mean"),
    max_error=("absolute_error", "max")
)

print("\nRESIDUAL SUMMARY")
print(summary.round(2))

# 2. Actual vs predicted
fig, axes = plt.subplots(1, 3, figsize=(15, 5))

for ax, (category, group) in zip(
    axes, df.groupby("category", sort=True)
):
    ax.scatter(group["n"], group["selected"], alpha=0.7)

    limits = [
        min(group["n"].min(), group["selected"].min()),
        max(group["n"].max(), group["selected"].max())
    ]

    ax.plot(limits, limits, "--")
    ax.set_title(category)
    ax.set_xlabel("Actual incidents")
    ax.set_ylabel("Predicted incidents")

fig.suptitle("Actual vs Predicted | London 2023")
fig.tight_layout()
fig.savefig(OUT / "actual_vs_predicted.png", dpi=160)
plt.close(fig)

# 3. Residuals over time
fig, axes = plt.subplots(3, 1, figsize=(12, 9))

for ax, (category, group) in zip(
    axes, df.groupby("category", sort=True)
):
    ax.plot(group["week"], group["residual"])
    ax.axhline(0, linestyle="--")
    ax.set_title(category)
    ax.set_ylabel("Actual - Forecast")

fig.suptitle("Forecast Residuals | London 2023")
fig.tight_layout()
fig.savefig(OUT / "residuals_over_time.png", dpi=160)
plt.close(fig)

# 4. Residual distribution
fig, axes = plt.subplots(1, 3, figsize=(15, 5))

for ax, (category, group) in zip(
    axes, df.groupby("category", sort=True)
):
    ax.hist(group["residual"], bins=15, edgecolor="black")
    ax.axvline(0, linestyle="--")
    ax.set_title(category)
    ax.set_xlabel("Residual")

fig.suptitle("Residual Distribution | London 2023")
fig.tight_layout()
fig.savefig(OUT / "residual_distribution.png", dpi=160)
plt.close(fig)

print("\nDiagnostics generated successfully.")
