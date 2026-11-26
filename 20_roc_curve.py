"""
20_roc_curve.py
- Plotting ROC Curve (Receiver Operating Characteristic) & AUC
- Predicting whether patient's payment_status is 'Paid' (1) or 'Pending' (0)
- Simple beginner-friendly code, saves the curve to analysis/charts/
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_curve, roc_auc_score

# 1. Load data
BASE_DIR = Path(__file__).resolve().parent
df = pd.read_csv(BASE_DIR / "hospital_clean.csv")

print("ROC Curve Implementation")
print("------------------------")

# 2. Binary target: Paid = 1, Pending = 0
df["target"] = df["payment_status"].map({"Paid": 1, "Pending": 0})

# 3. Features to predict payment
features = ["age", "stay_days", "bill_amount", "gender", "insurance"]
data = df[features + ["target"]].copy()

# Convert categorical to numbers
data = pd.get_dummies(data, columns=["gender", "insurance"], drop_first=True)

X = data.drop("target", axis=1)
y = data["target"]

# 4. Train-test split (80-20)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 5. Fit Logistic Regression model
model = LogisticRegression(max_iter=1000)
model.fit(X_train, y_train)

# 6. Get predicted probabilities for the positive class (Paid = 1)
y_probs = model.predict_proba(X_test)[:, 1]

# 7. Compute ROC curve (FPR, TPR, thresholds) and AUC score
fpr, tpr, thresholds = roc_curve(y_test, y_probs)
auc_score = roc_auc_score(y_test, y_probs)

print(f"Total test samples : {len(y_test)}")
print(f"AUC Score (ROC AUC): {auc_score:.4f}")

if auc_score >= 0.8:
    print(">> Excellent classifier")
elif auc_score >= 0.6:
    print(">> Moderate classifier")
else:
    print(">> Weak / close to random guess (0.5 means pure chance)")

# 8. Plot the ROC Curve
chart_dir = BASE_DIR / "analysis" / "charts"
chart_dir.mkdir(parents=True, exist_ok=True)
output_chart = chart_dir / "roc_curve.png"

plt.figure(figsize=(7, 6))

# Plot model ROC line
plt.plot(fpr, tpr, color="darkorange", lw=2, label=f"ROC Curve (AUC = {auc_score:.2f})")

# Plot random guess baseline (diagonal 45 degree line)
plt.plot([0, 1], [0, 1], color="navy", lw=2, linestyle="--", label="Random Guess (AUC = 0.50)")

plt.xlim([0.0, 1.0])
plt.ylim([0.0, 1.05])
plt.xlabel("False Positive Rate (FPR)")
plt.ylabel("True Positive Rate (TPR / Recall)")
plt.title("ROC Curve - Predicting Patient Bill Payment")
plt.legend(loc="lower right")
plt.grid(True, alpha=0.3)
plt.tight_layout()

plt.savefig(output_chart, dpi=150)
plt.close()

print(f"Chart saved to: {output_chart}")
