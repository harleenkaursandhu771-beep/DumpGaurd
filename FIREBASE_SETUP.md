# 🔥 Firebase Setup Guide — DumpGuard

> Complete this setup BEFORE running the backend.
> Estimated time: 5 minutes.

---

## Step 1 — Create a Firebase Project

1. Open your browser and go to **https://console.firebase.google.com**
2. Sign in with your Google account
3. Click **"Create a project"** (or "Add project")
4. Enter the project name: **`cd-waste-monitor`**
5. Click **Continue**
6. **Disable** Google Analytics (toggle it OFF) — you don't need it
7. Click **Create Project**
8. Wait for it to finish, then click **Continue**

---

## Step 2 — Create Firestore Database

1. In the left sidebar, click **Build** → **Firestore Database**
2. Click **"Create database"**
3. Select **"Start in test mode"** (this allows read/write without auth for 30 days)
4. Click **Next**
5. Choose the region: **`asia-south1 (Mumbai)`**
6. Click **Enable**
7. Wait for Firestore to initialize — you'll see an empty database

---

## Step 3 — Enable Cloud Storage

1. In the left sidebar, click **Build** → **Storage**
2. Click **"Get started"**
3. Select **"Start in test mode"**
4. Click **Next**
5. Keep the default storage location or select **`asia-south1`**
6. Click **Done**

---

## Step 4 — Download Service Account Key (firebase-key.json)

This is the most important step — this file lets your Python backend talk to Firebase.

1. In the left sidebar, click the **⚙️ gear icon** → **Project settings**
2. Go to the **"Service accounts"** tab
3. Make sure **"Firebase Admin SDK"** is selected and language is **Python**
4. Click the blue button: **"Generate new private key"**
5. Click **"Generate key"** in the confirmation popup
6. A JSON file will download to your computer
7. **Rename** the downloaded file to: **`firebase-key.json`**
8. **Move** it to your project folder (same folder as `main.py`)

```
c:\Users\choud\Downloads\dumpgaurd\
├── firebase-key.json    ← PUT IT HERE
├── main.py
├── dg.html
└── ...
```

> ⚠️ **NEVER** commit firebase-key.json to Git or share it publicly!

---

## Step 5 — Get Firebase Web Config (for dg.html)

1. In the left sidebar, click the **⚙️ gear icon** → **Project settings**
2. Go to the **"General"** tab
3. Scroll down to **"Your apps"** section
4. Click the **`</>`** (Web) icon to add a web app
5. Enter the app nickname: **`cd-waste-monitor-web`**
6. **Do NOT** check "Also set up Firebase Hosting"
7. Click **"Register app"**
8. You'll see a `firebaseConfig` object — **copy it and save it somewhere**
   
   It looks like this:
   ```javascript
   const firebaseConfig = {
     apiKey: "AIza...",
     authDomain: "cd-waste-monitor.firebaseapp.com",
     projectId: "cd-waste-monitor",
     storageBucket: "cd-waste-monitor.appspot.com",
     messagingSenderId: "123456789",
     appId: "1:123456789:web:abc123"
   };
   ```
   
9. Click **"Continue to console"**

> 📝 You don't need this config for the backend (it uses firebase-key.json),
> but it's useful if you later want direct Firestore access from the frontend.

---

## Step 6 — Update Storage Bucket Name

1. Open the file **`.env`** in your project folder
2. The backend already reads `firebase-key.json` automatically
3. Open **`firebase_config.py`** and update the `storageBucket` value:
   - Replace `cd-waste-monitor.appspot.com` with your actual bucket name
   - You can find it in: Firebase Console → Storage → the URL shown at the top
   - It usually looks like: `cd-waste-monitor.appspot.com` or `cd-waste-monitor.firebasestorage.app`

---

## Step 7 — Verify Setup

After placing `firebase-key.json` in the project folder, run:

```bash
python schema_setup.py
```

If everything is set up correctly, you'll see:
```
✅ Firebase initialized successfully
🏗️  DumpGuard — Firestore Schema Setup & Data Seeder
✅ Seeded 5 facilities
✅ Seeded 3 contractors
✅ Seeded 10 dump incidents
...
✅ All seed data loaded successfully!
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `firebase-key.json NOT FOUND` | Make sure the file is in the same folder as main.py |
| `Permission denied` | Re-download the service account key |
| `Project not found` | Check the project ID in firebase-key.json matches your project |
| `Storage bucket error` | Update the bucket name in firebase_config.py |
| `Firestore unavailable` | Make sure Firestore was created in test mode |

---

## Done! 🎉

Now run the backend:
```bash
pip install -r requirements.txt
python schema_setup.py
uvicorn main:app --reload
```

Open **http://localhost:8000** in your browser to access DumpGuard.
