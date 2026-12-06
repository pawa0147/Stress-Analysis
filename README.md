# StressCheck — 4-Stage Stress Prediction & Longitudinal Analytics System

A Flask + Firebase web application and ML/DL pipeline that performs **4-stage stress screening**, executes **Stage 2 (SAD)** and **Stage 3 (Dreaddit)** concurrently on user text, tracks **Stage 4 returning-user stress trajectories** in Cloud Firestore, and compiles a unified clinical-style report with an aggregated risk score breakdown and interactive model evaluation benchmarks.

## 4-Stage Pipeline

1. **Stage 1 — Dynamic DASS-42 Questionnaire (`stress_app/services/dass_service.py`)**
   - Divides the check-in into three low-cognitive-load parts (7 statements per screen).
   - Rotates balanced 21-item subsets (7 Depression, 7 Anxiety, 7 Stress) across the 42-item DASS-42 pool (`Dass/Dass42.pdf` & `Dass/Dass21.pdf`) so returning users do not see identical consecutive question sets, while preserving the normalized `0–42` clinical cutoffs.
2. **Stage 2 — SAD Stressor Cause & Severity (`notebooks/01_sad_cause_severity.ipynb`)**
   - Trained on cleaned `SAD_v1/SAD_v1.xlsx` (`n=6,801`) with TF-IDF + `PsycholinguisticExtractor` features to predict primary stressor cause (9 classes) and estimated severity (`0–10`).
3. **Stage 3 — Dreaddit Stress & Domain (`notebooks/02_dreaddit_stress_category.ipynb`)**
   - Trained on cleaned `Dreaddit/dreaddit-train.csv` (`2,817` posts) and evaluated on `Dreaddit/dreaddit-test.csv` (`715` posts) to predict binary stress status (`Stressed` / `Not Stressed`) and domain category (`subreddit`, 10 domains).
   - **Simultaneous Execution:** Stages 2 and 3 run concurrently via `ThreadPoolExecutor` in `stress_app/services/text_inference_service.py`.
4. **Stage 4 — Returning-User Long-Term Stress (`stress_app/services/longterm_service.py`)**
   - Loads past assessments from Cloud Firestore to compute trajectories (`Improving` / `Stable` / `Worsening`), score deltas, rolling averages, recurring stressor causes, and chronic stress flags.
5. **Final Output Report & Aggregated Score (`stress_app/services/report_service.py`)**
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
├── stress_app/
│   ├── routes/            # Auth, 4-stage assessment, history, and model benchmarks
│   ├── services/          # DASS scoring, text features, parallel inference, Firestore, Stage 4, report
│   ├── templates/         # Mobile-responsive light clinical UI templates
│   └── static/            # CSS, Firebase Web Auth JS, wizard JS, Chart.js views
├── tests/                 # Automated unit & end-to-end Flask tests
├── app.py                 # Flask WSGI entrypoint (`app`)
├── pyproject.toml         # Vercel Flask entrypoint configuration
├── .vercelignore          # Excludes datasets, notebooks, tests & local secrets from Vercel builds
├── FIREBASE_SETUP.md      # Firebase Email/Password, Google Sign-In & Firestore guide
├── .env.example           # Environment template
├── requirements.txt       # Lightweight production/Vercel dependencies
└── requirements-train.txt # Additional dependencies for executing training notebooks
```

## Quick Start (Local)

1. **Install dependencies:**
   ```powershell
   pip install -r requirements-train.txt
   ```
2. **Configure Firebase (required for Authentication & Firestore):**
   - Follow [FIREBASE_SETUP.md](FIREBASE_SETUP.md) to enable **Email/Password**, **Continue with Google**, and **Cloud Firestore**, then create `.env` from `.env.example` and save your service account JSON as `serviceAccountKey.json`.
3. **Start the Flask server:**
   ```powershell
   python app.py
   ```
   Open `http://127.0.0.1:5000`.
4. **Run automated tests:**
   ```powershell
   python -m unittest discover -s tests -v
   ```

## Deploying on Vercel

1. Ensure `app.py`, `pyproject.toml` (`entrypoint = "app:app"`), `requirements.txt`, `stress_app/`, and `saved_models/` are pushed to GitHub.
2. In **Vercel Project Settings -> Environment Variables**, click **Import .env** and upload `.env.vercel` (never committed to Git), or add:
   - `FLASK_SECRET_KEY` and `FLASK_DEBUG=false`
   - `FIREBASE_SERVICE_ACCOUNT_JSON` (Base64-encoded or single-line JSON of `serviceAccountKey.json`)
   - `FIREBASE_API_KEY`, `FIREBASE_AUTH_DOMAIN`, `FIREBASE_PROJECT_ID`, `FIREBASE_STORAGE_BUCKET`, `FIREBASE_MESSAGING_SENDER_ID`, `FIREBASE_APP_ID`
3. In **Firebase Console -> Authentication -> Settings -> Authorized domains**, add your deployed `.vercel.app` domain so **Continue with Google** works in production.
