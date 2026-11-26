"""
14_t_test.py
- independent t test on hospital data
- comparing bill amounts between male and female patients
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import pandas as pd
from scipy import stats
from pathlib import Path

# load data
BASE_DIR = Path(__file__).resolve().parent
df = pd.read_csv(BASE_DIR / "hospital_clean.csv")

# separate bills by gender
male_bills = df[df["gender"] == "Male"]["bill_amount"].dropna()
female_bills = df[df["gender"] == "Female"]["bill_amount"].dropna()

print("T Test (Independent Samples)")
print("----------------------------")
print(f"Male   - count: {len(male_bills)}, mean: {male_bills.mean():.2f}")
print(f"Female - count: {len(female_bills)}, mean: {female_bills.mean():.2f}")

# run the t test
t_stat, p_value = stats.ttest_ind(male_bills, female_bills)

print(f"\nt statistic : {t_stat:.4f}")
print(f"p value     : {p_value:.6f}")

# check significance
alpha = 0.05
if p_value < alpha:
    print(f"\nResult: Reject null hypothesis (p={p_value:.6f} < {alpha})")
    print("There IS a significant difference between male and female bills")
else:
    print(f"\nResult: Fail to reject null hypothesis (p={p_value:.6f} > {alpha})")
    print("There is NO significant difference between male and female bills")

# also show department wise comparison just for extra info
print("\n\nDepartment-wise mean bill by gender:")
print("-" * 40)
table = df.groupby(["department", "gender"])["bill_amount"].mean().unstack()
print(table.to_string())
