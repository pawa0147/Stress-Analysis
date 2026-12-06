# StressCheck — 4-Stage Stress Prediction & Longitudinal Analytics System

A Flask + Firebase web application and ML/DL pipeline that performs **4-stage stress screening**, executes **Stage 2 (SAD)** and **Stage 3 (Dreaddit)** concurrently on user text, tracks **Stage 4 returning-user stress trajectories** in Cloud Firestore, and compiles a unified clinical-style report with an aggregated risk score breakdown and interactive model evaluation benchmarks.

## 4-Stage Pipeline

1. **Stage 1 — Dynamic DASS-42 Questionnaire (`app/services/dass_service.py`)**
   - Divides the check-in into three low-cognitive-load parts (7 statements per screen).
   - Rotates balanced 21-item subsets (7 Depression, 7 Anxiety, 7 Stress) across the 42-item DASS-42 pool (`Dass/Dass42.pdf` & `Dass/Dass21.pdf`) so returning users do not see identical consecutive question sets, while preserving the normalized `0–42` clinical cutoffs.
2. **Stage 2 — SAD Stressor Cause & Severity (`notebooks/01_sad_cause_severity.ipynb`)**
   - Trained on cleaned `SAD_v1/SAD_v1.xlsx` (`n=6,801`) with TF-IDF + `PsycholinguisticExtractor` features to predict primary stressor cause (9 classes) and estimated severity (`0–10`).
3. **Stage 3 — Dreaddit Stress & Domain (`notebooks/02_dreaddit_stress_category.ipynb`)**
   - Trained on cleaned `Dreaddit/dreaddit-train.csv` (`2,817` posts) and evaluated on `Dreaddit/dreaddit-test.csv` (`715` posts) to predict binary stress status (`Stressed` / `Not Stressed`) and domain category (`subreddit`, 10 domains).
   - **Simultaneous Execution:** Stages 2 and 3 run concurrently via `ThreadPoolExecutor` in `app/services/text_inference_service.py`.
4. **Stage 4 — Returning-User Long-Term Stress (`app/services/longterm_service.py`)**
   - Loads past assessments from Cloud Firestore (or local demo fallback) to compute trajectories (`Improving` / `Stable` / `Worsening`), score deltas, rolling averages, recurring stressor causes, and chronic stress flags.
5. **Final Output Report & Aggregated Score (`app/services/report_service.py`)**
   - Displays each individual stage evaluation followed by the **Aggregated Stress Score (`0–100`)** with weighted stage contributions, tailored recommendations, printable PDF view, and JSON export.
6. **Model Evaluation & Comparison Dashboard (`/models`)**
   - Interactive benchmark view (`saved_models/evaluation_benchmarks.json`) comparing Classical ML (`LogisticRegression`, `CalibratedLinearSVC`, `VotingEnsemble`, `StackingEnsemble`) and Deep Learning (`KerasBiLSTM`) with grouped bar charts, per-class F1 scores, class distributions, and normalized multi-metric radar charts.

## Verified Model Benchmarks

| Task | Winning Model | Key Test Metrics |
| :--- | :--- | :--- |
| **SAD Stressor Cause (9-Class)** | `StackingEnsemble` | `69.58%` Top-1 Acc · `85.53%` Top-2 Acc · `66.47%` Macro-F1 |
| **SAD Severity (`0–10`)** | `Ridge` | `1.085` MAE · `0.2838` R² |
| **Dreaddit Stress (Binary)** | `StackingEnsemble` | `76.64%` Acc (`85.62%` on `conf >= 0.8`) · `78.78%` F1 · `85.68%` ROC-AUC |
| **Dreaddit Domain (10-Class)** | `CalibratedLinearSVC` | `56.22%` Acc · `53.50%` Weighted-F1 |

## Project Structure

```text
├── Dass/                  # DASS-21 and DASS-42 PDFs
├── SAD_v1/                # SAD dataset, schema, and distribution figure
├── Dreaddit/              # Dreaddit train and test CSV files
├── notebooks/             # Minimal-comment training & evaluation notebooks
├── saved_models/          # Exported models, manifest, and benchmark JSON
├── app/
│   ├── routes/            # Auth, 4-stage assessment, history, and model benchmarks
│   ├── services/          # DASS scoring, text features, parallel inference, Firestore, Stage 4, report
│   ├── templates/         # Light clinical UI templates
│   └── static/            # CSS, Firebase Web Auth JS, wizard JS, Chart.js views
├── tests/                 # Automated unit & end-to-end Flask tests
├── FIREBASE_SETUP.md      # Firebase Email/Password, Google Sign-In & Firestore guide
├── .env.example           # Environment template
├── requirements.txt
└── run.py
```

## Quick Start

1. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
2. **Configure Firebase (optional for local preview):**
   - Follow [FIREBASE_SETUP.md](FIREBASE_SETUP.md) to enable **Email/Password**, **Continue with Google**, and **Cloud Firestore**, then create `.env` from `.env.example` and add your service account JSON.
   - If Firebase keys are absent and `ENABLE_DEMO_FALLBACK=true`, the app falls back to local file-backed sessions in `instance/local_records.json`.
3. **Train / re-run notebooks (optional—pre-exported models are included in `saved_models/`):**
   ```powershell
   python -m jupyter nbconvert --to notebook --execute --inplace notebooks/01_sad_cause_severity.ipynb
   python -m jupyter nbconvert --to notebook --execute --inplace notebooks/02_dreaddit_stress_category.ipynb
   ```
4. **Start the Flask server:**
   ```powershell
   python run.py
   ```
   Open `http://127.0.0.1:5000`.
5. **Run automated tests:**
   ```powershell
   python -m unittest discover -s tests -v
   ```
