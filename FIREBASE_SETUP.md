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
```

## 6. Vercel Deployment
1. Place all `FIREBASE_*` variables, `FLASK_SECRET_KEY`, `FLASK_DEBUG=false`, and a Base64-encoded (or single-line JSON) `FIREBASE_SERVICE_ACCOUNT_JSON` into an `.env.vercel` file (kept out of Git via `.gitignore`).
2. In **Vercel -> Project Settings -> Environment Variables**, use **Import .env** to upload `.env.vercel` directly.
3. Add your `.vercel.app` domain under **Firebase Console -> Authentication -> Settings -> Authorized domains**.
