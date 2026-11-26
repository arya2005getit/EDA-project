"""
21_decision_tree.py
- Decision Tree Classifier on Hospital Dataset
- Real-Life Scenario: Bed Allocation / Stay Duration Triage
  Jab koi naya patient admit hota hai, kya hum predict kar sakte hain ki
  uska stay 'Long Stay' (> 5 din) hoga ya 'Short Stay' (<= 5 din)?
  Isse hospital ko bed occupancy aur resource planning me madad milti hai.
- Simple, beginner-friendly code with text tree and visual plot.
"""

import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

# 1. Load data
BASE_DIR = Path(__file__).resolve().parent
df = pd.read_csv(BASE_DIR / "hospital_clean.csv")

print("Decision Tree: Patient Stay Duration Prediction")
print("=" * 55)

# 2. Real-life Problem:
# Target variable -> Long Stay (> 5 din) = 1, Short Stay (<= 5 din) = 0
df["target_long_stay"] = (df["stay_days"] > 5).astype(int)

short_count = (df["target_long_stay"] == 0).sum()
long_count  = (df["target_long_stay"] == 1).sum()

print(f"Total Patients : {len(df)}")
print(f"Short Stay (<= 5 days) : {short_count} patients")
print(f"Long Stay  (>  5 days) : {long_count} patients")

# 3. Features available at admission time
# (Patient age, gender, disease, department, insurance)
features = ["age", "gender", "disease", "department", "insurance"]
X_raw = df[features].copy()
y = df["target_long_stay"]

# One-hot encode categorical features so tree can process them
X = pd.get_dummies(X_raw, columns=["gender", "disease", "department", "insurance"], drop_first=True)

# 4. Train-Test Split (80% train, 20% test)
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"Train samples  : {len(X_train)}")
print(f"Test samples   : {len(X_test)}")

# 5. Build Decision Tree (max_depth=3 rakha hai taaki simple aur readable rahe)
clf = DecisionTreeClassifier(criterion="gini", max_depth=3, random_state=42)
clf.fit(X_train, y_train)

# 6. Evaluate
y_pred = clf.predict(X_test)
acc = accuracy_score(y_test, y_pred)
print(f"\nModel Accuracy : {acc * 100:.2f}%")

print("\nClassification Report:")
print(classification_report(y_test, y_pred, target_names=["Short Stay", "Long Stay"]))

# 7. Print Text Version of the Decision Rules (If-Else logic)
print("-" * 55)
print("Decision Tree Rules (How the model makes decisions):")
print("-" * 55)
tree_rules = export_text(clf, feature_names=list(X.columns))
print(tree_rules)

# 8. Feature Importance: Kaunse features sabse important the?
importance_df = pd.DataFrame({
    "Feature": X.columns,
    "Importance": clf.feature_importances_
}).sort_values("Importance", ascending=False)

top_features = importance_df[importance_df["Importance"] > 0]
print("Key Decision Factors (Feature Importances):")
for _, row in top_features.iterrows():
    print(f"  - {row['Feature']:35s} : {row['Importance']*100:.1f}%")

# 9. Plot and save visual tree
chart_dir = BASE_DIR / "analysis" / "charts"
chart_dir.mkdir(parents=True, exist_ok=True)
tree_chart = chart_dir / "decision_tree.png"

plt.figure(figsize=(14, 8))
plot_tree(
    clf,
    feature_names=list(X.columns),
    class_names=["Short Stay", "Long Stay"],
    filled=True,
    rounded=True,
    fontsize=9
)
plt.title("Hospital Decision Tree: Predicting Patient Length of Stay (Short vs Long)", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.savefig(tree_chart, dpi=150)
plt.close()

print(f"\nVisual Decision Tree saved to: {tree_chart}")
print("=" * 55)
