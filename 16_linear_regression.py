"""
16_linear_regression.py
- Simple linear regression on hospital data
- checking if stay_days can predict bill_amount
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

# load csv
BASE_DIR = Path(__file__).resolve().parent
df = pd.read_csv(BASE_DIR / "hospital_clean.csv")

# our x and y
x = df["stay_days"]
y = df["bill_amount"]

# calculate slope and intercept using numpy
slope, intercept = np.polyfit(x, y, 1)

print("Simple Linear Regression")
print("------------------------")
print(f"Slope     = {slope:.2f}")
print(f"Intercept = {intercept:.2f}")
print(f"Equation  : bill = {intercept:.2f} + {slope:.2f} * stay_days")

# predict values
y_pred = intercept + slope * x

# R squared - how good is the fit
ss_res = np.sum((y - y_pred) ** 2)
ss_tot = np.sum((y - y.mean()) ** 2)
r_squared = 1 - (ss_res / ss_tot)

print(f"R squared = {r_squared:.4f}")

if r_squared < 0.3:
    print(">> Weak relationship")
elif r_squared < 0.7:
    print(">> Moderate relationship")
else:
    print(">> Strong relationship")

# make a scatter plot with the line
chart_dir = BASE_DIR / "analysis" / "charts"
chart_dir.mkdir(parents=True, exist_ok=True)

plt.figure(figsize=(8, 5))
plt.scatter(x, y, color="steelblue", alpha=0.5, label="Patients")
plt.plot(x, y_pred, color="red", linewidth=2, label=f"Best fit (R²={r_squared:.3f})")
plt.xlabel("Stay Days")
plt.ylabel("Bill Amount")
plt.title("Linear Regression: Stay Days vs Bill Amount")
plt.legend()
plt.tight_layout()
plt.savefig(chart_dir / "linear_regression.png", dpi=150)
plt.close()

print(f"Chart saved to analysis/charts/linear_regression.png")
