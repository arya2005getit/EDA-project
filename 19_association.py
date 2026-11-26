"""
19_association.py
- finding associations between things in hospital data
- like: are insured patients more likely to pay their bills?
- uses chi-square test and simple support/confidence/lift
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import pandas as pd
from scipy.stats import chi2_contingency
from pathlib import Path

# load data
BASE_DIR = Path(__file__).resolve().parent
df = pd.read_csv(BASE_DIR / "hospital_clean.csv")

total = len(df)

print("Association Analysis")
print("=" * 50)


# ------------------------------------------------
# 1) Insurance vs Payment Status
#    are insured patients more likely to pay?
# ------------------------------------------------
print("\n1) Insurance vs Payment Status")
print("-" * 40)

# make a crosstab (like a 2x2 table)
table1 = pd.crosstab(df["insurance"], df["payment_status"])
print("\nCrosstab:")
print(table1)

# count how many insured AND paid
insured_and_paid = len(df[(df["insurance"] == "Yes") & (df["payment_status"] == "Paid")])
insured_count = len(df[df["insurance"] == "Yes"])
paid_count = len(df[df["payment_status"] == "Paid"])

# support = how often both happen together
support = insured_and_paid / total

# confidence = if insured, how likely they paid
confidence = insured_and_paid / insured_count if insured_count > 0 else 0

# lift = is this better than random chance?
# lift > 1 means positive association
expected = (insured_count / total) * (paid_count / total)
lift = support / expected if expected > 0 else 0

print(f"\nInsured AND Paid: {insured_and_paid} out of {total}")
print(f"Support    : {support:.4f}  ({support*100:.1f}%)")
print(f"Confidence : {confidence:.4f}  ({confidence*100:.1f}%)")
print(f"Lift       : {lift:.4f}")

if lift > 1:
    print(">> Positive association - insured patients tend to pay more")
elif lift < 1:
    print(">> Negative association - insured patients tend to pay less")
else:
    print(">> No association - insurance doesnt affect payment")

# chi-square test to check if its statistically significant
chi2, p_value, dof, expected_freq = chi2_contingency(table1)
print(f"\nChi-square : {chi2:.4f}")
print(f"P-value    : {p_value:.6f}")
if p_value < 0.05:
    print(">> Statistically significant association!")
else:
    print(">> Not statistically significant")


# ------------------------------------------------
# 2) Gender vs Department
#    do certain departments see more of one gender?
# ------------------------------------------------
print("\n\n2) Gender vs Department")
print("-" * 40)

table2 = pd.crosstab(df["department"], df["gender"])
print("\nCrosstab:")
print(table2)

chi2, p_value, dof, expected_freq = chi2_contingency(table2)
print(f"\nChi-square : {chi2:.4f}")
print(f"P-value    : {p_value:.6f}")
if p_value < 0.05:
    print(">> Gender and department ARE associated")
else:
    print(">> Gender and department are NOT associated")


# ------------------------------------------------
# Summary
# ------------------------------------------------
print("\n\n" + "=" * 50)
print("Summary of Associations")
print("=" * 50)
print("  Insurance → Payment : checked with support, confidence, lift + chi-square")
print("  Gender → Department : checked with chi-square")
print("\nDone!")

