"""
17_multiple_regression.py
- predict bill_amount using multiple columns
- age, stay_days, gender, department etc
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

# load data
BASE_DIR = Path(__file__).resolve().parent
df = pd.read_csv(BASE_DIR / "hospital_clean.csv")

print("Multiple Linear Regression")
print("--------------------------")

# pick columns we want to use
data = df[["age", "stay_days", "gender", "insurance", "department", "bill_amount"]].copy()

# convert text columns to numbers using get_dummies
data = pd.get_dummies(data, columns=["gender", "insurance", "department"], drop_first=True)

# x = everything except bill_amount, y = bill_amount
x = data.drop("bill_amount", axis=1)
y = data["bill_amount"]

print(f"Total samples: {len(x)}")
print(f"Features used: {list(x.columns)}")

# split into train and test (80-20)
x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.2, random_state=42)

print(f"Train size: {len(x_train)}")
print(f"Test size : {len(x_test)}")

# fit the model
model = LinearRegression()
model.fit(x_train, y_train)

# check how good it is
train_score = model.score(x_train, y_train)
test_score = model.score(x_test, y_test)

print(f"\nR² on training data: {train_score:.4f}")
print(f"R² on test data    : {test_score:.4f}")

# show the coefficients
print("\nCoefficients:")
for name, coef in zip(x.columns, model.coef_):
    print(f"  {name:30s} -> {coef:>10.2f}")
print(f"  {'Intercept':30s} -> {model.intercept_:>10.2f}")

# predict for a sample patient
sample = x_test.iloc[[0]]
predicted = model.predict(sample)[0]
actual = y_test.iloc[0]
print(f"\nSample prediction: predicted=₹{predicted:,.0f}, actual=₹{actual:,.0f}")
