# Hospital Management System — Presentation Stories & Use Cases

Yeh document project ke har ek analytical and statistical use case ko ek **real-world hospital story** ke roop me samjhata hai. Presentation ya viva me examiner ko context samjhane ke liye aap in stories ka use kar sakte hain.

---

## 🏥 Story 1: Hospital Data Cleaning & Standardization (`01_data_cleaning.py`)

### 📖 The Real-World Story:
> **Scenario:** City Care Hospital ke purane billing software se 300 patients ka raw excel/csv export nikala gaya (`Hospi.csv`). 
> 
> Receptionist aur billing staff ne data bohot alag-alag tarike se bhara tha — kisi date me `05/12/2026` toh kisi me `05-12-2026`, bill amount ke aage `$` aur comma lage the, aur jinke paas insurance nahi tha wahan hyphen (`-`) daal diya gaya tha.

* **Problem:** Raw data par koi bhi machine learning model ya SQL query run nahi ho sakti thi kyunki formats inconsistent the.
* **Our Action:** 
  - Saare dates ko ek standard `YYYY-MM-DD` format me convert kiya.
  - Currency symbols (`$`, `,`) hata kar pure numbers banaye.
  - Hyphens ko standard missing values (NaN) me badla.
  - Check kiya ki discharge date hamesha admission date ke baad ho aur patient age 0–120 ke beech ho.
* **Outcome:** Clean, certified dataset `hospital_clean.csv` bana jispe aage ka poora analysis depend karta hai.

---

## 🗄️ Story 2: Relational Database & 3NF Normalization (`schema.sql`, `03_etl_load.py`)

### 📖 The Real-World Story:
> **Scenario:** Hospital administration chahta tha ki records ek centralized PostgreSQL database me securely store hon. Lekin flat CSV me ek hi doctor ka naam, department ka naam, aur city baar-baar 300 rows me duplicate ho raha tha.

* **Problem:** Agar "Dr. Verma" ka naam update karna ho, toh 50 jagah badalna padta. Agar ek admission delete karo toh city ya doctor ka record hi gayab ho jata (Data Redundancy & Anomalies).
* **Our Action:** 
  - Flat table ko **8 normalized tables** me tod diya: `patients`, `admissions`, `billing`, `doctors`, `departments`, `diseases`, `cities`, aur `insurance_providers`.
  - Har table ko primary keys aur foreign keys (`ON DELETE RESTRICT`) ke through joda.
* **Outcome:** Robust relational database jisme zero data redundancy hai aur data integrity guaranteed hai.

---

## 🧊 Story 3: OLAP Multi-Dimensional Analytics (`10_slice.py`, `11_dice.py`, `12_pivot.py`)

### 📖 The Real-World Story:
> **Scenario:** Hospital ke Chief Medical Officer (CMO) aur Operations Manager ko weekly review meeting ke liye fast decisions lene the. CMO ko pure data ka 300 rows ka list nahi dekhna tha, unhe specific angles se data slice karke dekhna tha.

* **Use Cases:**
  1. **Slice (City Lens):** Operations team ne sirf **Mumbai** ke patients filter kiye taaki ambulance aur local bed capacity evaluate ho sake (`city = 'Mumbai'`).
  2. **Dice (Targeted Lens):** Surgical team ne filter kiya: **General Surgery + Male patients** taaki specific post-op care ward arrange kiya ja sake.
  3. **Pivot (Cross-Tabulation):** Finance director ne Departments ko rows me aur Payment Status (Paid vs Pending) ko columns me rotate karke dekha ki kis department ka kitna revenue atka hua hai.
* **Outcome:** OLAP operations ne raw database records ko executive decision-making views me badal diya.

---

## 🎯 Story 4: Z-Test — "Kya Hamara Average Bill Normal Benchmark Se Zyada Hai?" (`13_z_test.py`)

### 📖 The Real-World Story:
> **Scenario:** State Health Authority ne private hospitals ke liye ek general guideline banayi thi ki standard tier-2 hospital ka average patient bill lagbhag **₹1,00,000** hona chahiye. Hospital audit committee yeh verify karna chahti thi ki kya City Care Hospital ka bill benchmark se significantly alag hai?

* **Hypothesis:**
  - $H_0$ (Null): Hamara average bill = ₹1,00,000.
  - $H_1$ (Alternative): Hamara average bill ≠ ₹1,00,000.
* **Result in Code:**
  - Sample size: $n = 300$
  - Sample Mean: **₹1,30,500**
  - Z-Statistic: **7.81**, $p\text{-value} \approx 0.000$ ($p < 0.05$)
* **Presentation Punchline:** 
  > *"Statistically prove hua ki hamara hospital benchmark se significantly mehenga hai (Reject $H_0$). Average bill ₹1.30 lakh hai jo standard 1 lakh se statistically bohot zyada hai."*

---

## 👥 Story 5: T-Test — "Gender Bias in Medical Billing?" (`14_t_test.py`)

### 📖 The Real-World Story:
> **Scenario:** Hospital Compliance Committee me ek sawaal utha: *"Kya Male aur Female patients ke bill amounts me koi disparity ya inequality hai? Kya kisi ek gender ko treatment me zyada bill charge ho raha hai?"*

* **Hypothesis:**
  - $H_0$: Male Average Bill = Female Average Bill.
  - $H_1$: Male Average Bill ≠ Female Average Bill.
* **Result in Code:**
  - Male Average ($n=151$): **₹1,29,132**
  - Female Average ($n=149$): **₹1,31,887**
  - t-statistic: **-0.35**, $p\text{-value} = 0.72$ ($p > 0.05$)
* **Presentation Punchline:** 
  > *"Data evidence deta hai ki koi billing bias nahi hai (Fail to reject $H_0$). Jo ₹2,700 ka slight difference dikh raha hai wo pure random chance hai, statistically insignificant hai."*

---

## 🏢 Story 6: F-Test (ANOVA) — "Department-Wise Pricing Disparity?" (`15_f_test.py`)

### 📖 The Real-World Story:
> **Scenario:** Hospital Director ne notice kiya ki Cardiology ka average bill ₹1.11 lakh tha aur Endocrinology ka ₹1.49 lakh tha. Director ko laga ki kuch departments overcharge ya undercharge kar rahe hain across 8 departments.

* **Hypothesis:**
  - $H_0$: Saare 8 departments ka mean bill amount barabar hai ($\mu_1 = \mu_2 = \dots = \mu_8$).
  - $H_1$: Kam se kam ek department ka bill significantly different hai.
* **Result in Code:**
  - F-statistic: **1.17**, $p\text{-value} = 0.32$ ($p > 0.05$)
* **Presentation Punchline:** 
  > *"Director ka assumption galat tha. One-Way ANOVA test ne dikhaya ki across all 8 departments billing variance normal range me hai (Fail to reject $H_0$)."*

---

## 📈 Story 7: Linear & Multiple Regression — "Can Stay Duration Predict Bill?" (`16_linear_regression.py`, `17_multiple_regression.py`)

### 📖 The Real-World Story:
> **Scenario:** Hospital admission counter chahta tha ki jaise hi koi patient admit ho, uske stay days aur demographic details dekh kar software pehle hi estimate kar de ki uska final bill kitna aayega.

* **What we tested:**
  - **Simple Linear:** `Bill Amount = f(Stay Days)`. Result: $R^2 = 0.0004$. Har extra din stay se sirf ~₹488 bill badhta hai.
  - **Multiple Linear:** `Bill Amount = f(Age, Stay, Gender, Insurance, Department)`. Result: Negative $R^2$ on test set.
* **Presentation Punchline:** 
  > *"Surprising real-world finding: Hospital bill sirf din ginne se predict nahi hota. Bill procedure, surgery aur medicine cost par depend karta hai jo clinical notes me hoti hai, simple stay duration par nahi."*

---

## 🔗 Story 8: Association Rule Mining & Chi-Square (`19_association.py`)

### 📖 The Real-World Story:
> **Scenario:** Accounts Department ko laga ki: *"Jin patients ke paas Insurance hoti hai, wo log apna bill jaldi Pay karte hain kyunki unki jeb se paisa nahi jaata."*

* **What we tested:**
  - Crosstab of Insurance (Yes/No) vs Payment Status (Paid/Pending).
  - Metrics: Support (23.7%), Confidence (48.6%), Lift (0.93), Chi-Square $p = 0.25$.
* **Presentation Punchline:** 
  > *"Accounts team ka hypothesis reject ho gaya. Lift 1 se kam hai aur p-value 0.25 hai. Matlab insured patients bhi utna hi bill pending chhodte hain jitna non-insured!"*

---

## 📉 Story 9: ROC Curve & Binary Classification (`20_roc_curve.py`)

### 📖 The Real-World Story:
> **Scenario:** Hospital administration ne ek ML Classifier (Logistic Regression) banaya taaki discharge hone se pehle predict kiya ja sake: *"Kya yeh patient bill Pay karega (Class 1) ya Pending chhodega (Class 0)?"* Taaki Pending walo ke liye pehle se financial counselor bheja ja sake.

* **What we tested:**
  - Model ne probabilities predict ki.
  - Humne alag-alag probability thresholds par **True Positive Rate (Sensitivity)** vs **False Positive Rate (1 - Specificity)** plot kiya (ROC Curve).
  - AUC (Area Under Curve) score: **0.4725** (Lagbhag 0.50 baseline diagonal).
* **Presentation Punchline:** 
  > *"ROC curve exact 45-degree diagonal line ke paas aaya. Iska matlab demographics dekh kar payment status guess karna coin-toss (50-50 random) jaisa hai. Payment status predict karne ke liye credit score ya income bracket jaise external features chahiye honge."*

---

## 💻 Story 10: Dual-Role Hospital Portal Frontend (`frontend/app.py`)

### 📖 The Real-World Story:
> **Scenario:** Hospital ke doctors aur reception staff ko raw SQL console ya Python scripts chalana nahi aata. Aur administration nahi chahta ki reception staff ko poore hospital ka financial revenue ya doctor earnings dikhe.

* **Solution:**
  - Ek clean, medical-grade Flask web application banaya directly connected to PostgreSQL.
  - **Admin View:** Total revenue cards, pending dues, department-wise financial summaries, monthly revenue growth charts.
  - **Staff / Receptionist View:** Fast patient search by name/ID, quick admission check-in status, patient visit history view.
* **Presentation Punchline:** 
  > *"Humne pure EDA aur database architecture ko ek user-friendly hospital management interface me translate kar diya jahan security aur role-based access control dono maintained hain."*


---

## 🌳 Story 11: Decision Tree — "Bed Allocation & Length of Stay Triage" (`21_decision_tree.py`)

### 📖 The Real-World Story:
> **Scenario:** Hospital me daily ICU aur General Ward beds ki shortage ho jaati thi. Hospital Operations Head ne kaha: *"Jab koi patient admit hota hai, kya hum uski age, disease aur department dekh kar pehle din hi predict kar sakte hain ki yeh patient **Long Stay (> 5 days)** karega ya **Short Stay (≤ 5 days)**?"* Taaki hospital pehle se beds aur staffing plan kar sake.

* **Target Variable:** 
  - `Long Stay (> 5 days)` = 1 (141 patients)
  - `Short Stay (≤ 5 days)` = 0 (159 patients)
* **What the Decision Tree Did:**
  - Model ne automatically **If-Else rules** banaye:
    - Root decision split hua `Gender` aur `Age` par.
    - Elderly patients (> 68 years) aur specific respiratory/neurological cases (`Pneumonia`, `Migraine`) me tree ne **Long Stay** predict kiya.
  - Sabse important decision factors nikal ke aaye: **Age (59%)**, followed by **Disease (Migraine 17%, Pneumonia 12%)**.
* **Presentation Punchline:** 
  > *"Decision Tree ek transparent, human-readable flowchart ki tarah kaam karta hai. Doctors bina coding jaane bhi If-Else decision rules ko visual chart se samajh kar bed planning ke liye use kar sakte hain."*
