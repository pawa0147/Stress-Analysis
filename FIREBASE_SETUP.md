# Firebase Setup Guide

Follow these steps to connect **Firebase Authentication** (Email/Password + Continue with Google) and **Cloud Firestore** to the Flask application.

## 1. Create a Firebase Project
1. Open the [Firebase Console](https://console.firebase.google.com/) and click **Add project**.
2. Enter a project name (e.g., `stress-analysis-app`) and complete project creation.

## 2. Enable Authentication (Email/Password + Google)
1. In the left sidebar, go to **Build -> Authentication** and click **Get started**.
2. Open the **Sign-in method** tab:
   - Enable **Email/Password** and click **Save**.
   - Enable **Google**, set a project support email, and click **Save**.
3. Under **Authentication -> Settings -> Authorized domains**, verify `localhost` and `127.0.0.1` are listed (both are enabled by default for local testing).

## 3. Enable Cloud Firestore
1. Go to **Build -> Firestore Database** and click **Create database**.
2. Choose **Start in production mode** (the Flask backend uses the Firebase Admin SDK, which bypasses client security rules safely from the server) and select your nearest region.
3. Click **Enable**.

## 4. Generate Admin SDK Credentials (Backend)
1. Open **Project Settings** (gear icon next to Project Overview) -> **Service accounts**.
2. Click **Generate new private key** and confirm **Generate key**.
3. Rename the downloaded JSON file to `serviceAccountKey.json` and place it in the project root directory (`E:\Raj New Volume\Stress Analysis\serviceAccountKey.json`).
   > **Note:** `serviceAccountKey.json` is listed in `.gitignore` so secrets are never committed.

## 5. Get Web App Config (Frontend Login & Continue with Google)
1. In **Project Settings -> General**, scroll to **Your apps** and click the Web icon (`</>`).
2. Register the app (no Firebase Hosting needed) and copy the `firebaseConfig` fields.
3. Copy `.env.example` to `.env` and fill in the values:

```env
FLASK_SECRET_KEY=generate-a-long-random-string
FLASK_DEBUG=true
FIREBASE_CREDENTIALS_PATH=serviceAccountKey.json
FIREBASE_API_KEY=...
FIREBASE_AUTH_DOMAIN=...
FIREBASE_PROJECT_ID=...
FIREBASE_STORAGE_BUCKET=...
FIREBASE_MESSAGING_SENDER_ID=...
FIREBASE_APP_ID=...
ENABLE_DEMO_FALLBACK=false
```

## 6. Local Demo Mode & Vercel Deployment
If `serviceAccountKey.json` or Firebase Web keys are not yet configured and `ENABLE_DEMO_FALLBACK=true` is set in `.env`, the app enables a local file-backed session & history store (`instance/local_records.json`) so you can run and test all 4 stages locally until Firebase credentials are added.

For **Vercel deployment**:
- Add all `FIREBASE_*` variables, `FLASK_SECRET_KEY`, and `ENABLE_DEMO_FALLBACK=false` in Vercel Project Settings -> Environment Variables.
- Paste the full JSON content of `serviceAccountKey.json` into `FIREBASE_SERVICE_ACCOUNT_JSON`.
- Add your `.vercel.app` domain under **Firebase Console -> Authentication -> Settings -> Authorized domains**.
