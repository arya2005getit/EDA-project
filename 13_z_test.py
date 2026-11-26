"""
13_z_test.py
- z test on hospital bill amounts
- checking if average bill is significantly different from 1 lakh
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import math
import pandas as pd
from pathlib import Path

# load data
BASE_DIR = Path(__file__).resolve().parent
df = pd.read_csv(BASE_DIR / "hospital_clean.csv")

# get bill amounts
bills = df["bill_amount"].dropna()

# basic stats
n = len(bills)
mean = bills.mean()
std = bills.std()
assumed_mean = 100000   # we assume population mean is 1 lakh

print("Z Test")
print("------")
print(f"Sample size    : {n}")
print(f"Sample mean    : {mean:.2f}")
print(f"Assumed mean   : {assumed_mean}")
print(f"Std deviation  : {std:.2f}")

# z formula: z = (sample_mean - population_mean) / (std / sqrt(n))
z = (mean - assumed_mean) / (std / math.sqrt(n))
print(f"Z value        : {z:.4f}")


p = math.erfc(abs(z) / math.sqrt(2))
print(f"P value        : {p:.6f}")

# check at 5% significance
alpha = 0.05
if p < alpha:
    print(f"\nResult: Reject null hypothesis (p={p:.6f} < {alpha})")
    print("The average bill IS significantly different from 1 lakh")
else:
    print(f"\nResult: Fail to reject null hypothesis (p={p:.6f} > {alpha})")
    print("The average bill is NOT significantly different from 1 lakh")
