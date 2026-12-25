
"""Run all analysis stages using this interpreter and the bundled weekly data."""

from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent

if __name__ == "__main__":
    steps = (
        ["explore.py"],
        ["forecast.py", "train"],
        ["forecast.py", "predict"],
        ["diagnostics.py"],
        ["verify.py"],
    )

    for step in steps:
        print("Running " + " ".join(step), flush=True)
        subprocess.run(
            [sys.executable, *step],
            cwd=root,
            check=True
        )

    print(
        f"Finished. Open {root / 'output' / 'backtest.png'} "
        "and output/next_week.csv."
    )
