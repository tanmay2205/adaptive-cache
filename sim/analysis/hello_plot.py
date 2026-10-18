"""Unit 0 smoke test: read a CSV with pandas and draw a line chart.

This is NOT an experiment; the data is made up. Run from anywhere:
    .venv\\Scripts\\python.exe sim/analysis/hello_plot.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files only; no window needed
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "sim" / "analysis" / "hello_data.csv"
OUT_PATH = ROOT / "results" / "smoke" / "hello_plot.png"


def main() -> None:
    df = pd.read_csv(CSV_PATH)
    assert list(df.columns) == ["x", "y"], f"unexpected columns: {list(df.columns)}"

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.plot(df["x"], df["y"], marker="o")
    ax.set_xlabel("x (made-up)")
    ax.set_ylabel("y (made-up)")
    ax.set_title("Smoke test: made-up data")
    fig.tight_layout()
    fig.savefig(OUT_PATH, dpi=150)
    plt.close(fig)

    data = OUT_PATH.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "output is not a PNG file"
    print(f"wrote {OUT_PATH.relative_to(ROOT)} ({len(df)} points, {len(data)} bytes)")


if __name__ == "__main__":
    main()