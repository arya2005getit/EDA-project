"""
15_f_test.py
- one way ANOVA (f test) on hospital data
- checking if bill amounts differ across departments
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import pandas as pd
from scipy import stats
from pathlib import Path

# load data
BASE_DIR = Path(__file__).resolve().parent
df = pd.read_csv(BASE_DIR / "hospital_clean.csv")

print("F Test (One-Way ANOVA)")
print("----------------------")

# get unique departments
departments = sorted(df["department"].dropna().unique())

# make a list of bill arrays, one per department
groups = []
for dept in departments:
    bills = df[df["department"] == dept]["bill_amount"].dropna()
    groups.append(bills)
    print(f"  {dept:25s} -> n={len(bills):3d}, mean={bills.mean():>10.2f}")

# run anova
f_stat, p_value = stats.f_oneway(*groups)

print(f"\nF statistic : {f_stat:.4f}")
print(f"P value     : {p_value:.6f}")
print(f"Groups      : {len(departments)}")
print(f"Total n     : {len(df)}")

# check significance
alpha = 0.05
if p_value < alpha:
    print(f"\nResult: Reject null hypothesis (p={p_value:.6f} < {alpha})")
    print("At least one department has a significantly different mean bill")
else:
    print(f"\nResult: Fail to reject null hypothesis (p={p_value:.6f} > {alpha})")
    print("No significant difference in bills across departments")
