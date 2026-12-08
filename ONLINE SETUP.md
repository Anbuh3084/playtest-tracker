# Put the Playtest Tracker online (free)

The website lives on **GitHub Pages**. Shared data lives in **Firebase**, Google's free database.
Your PC doesn't need to be on. The team opens one web link from anywhere and signs in with Google.

---

## Part A: Firebase (about 5 minutes)

1. Go to https://console.firebase.google.com and click **Create a project**.
   Name it e.g. `chillout-playtest`. You can turn Google Analytics **off**.
2. Left menu → **Build → Firestore Database → Create database**
   - Edition: Standard. Location: **asia-south1 (Mumbai)**, or whichever is nearest to your team.
   - Start in **production mode** → Create.
3. In Firestore, open the **Rules** tab. Delete everything and paste the contents of
   `firebase/firestore.rules` from this folder. Click **Publish**.
4. Left menu → **Build → Authentication → Get started → Sign-in method → Google → Enable**.
   Pick your support email → **Save**.
5. Click the gear icon → **Project settings** → scroll to **Your apps** → click the **`</>`** (Web) icon.
   Nickname `tracker` → **Register app** (leave "Firebase Hosting" unticked).
   Copy the `firebaseConfig = { ... }` block it shows and **send it to Claude**
   (or paste it into `docs/firebase-config.js` yourself).

## Part B: GitHub (about 3 minutes)

6. Go to https://github.com/new
   - Repository name: `playtest-tracker`
   - **Public** (free GitHub Pages needs a public repo. Only the app code is public. Your
     playtest data stays private in Firebase, behind sign-in.)
   - Don't add a README → **Create repository**. **Send the repo link to Claude.**
   - When Claude pushes the code, a GitHub sign-in window may pop up once. Sign in there.
7. In the repo: **Settings → Pages** → Source: **Deploy from a branch** → Branch **main**, folder **/docs** → Save.
   After about 1 minute your site is at `https://YOUR-USERNAME.github.io/playtest-tracker/`
8. Back in Firebase: **Authentication → Settings → Authorized domains → Add domain** →
   `YOUR-USERNAME.github.io`

## Part C: First use

9. Open the site → **Sign in with Google** → **Become the owner**. Do this right away: the first
   person to sign in becomes the owner.
10. Bring over your existing data (e.g. Punball): click your name (top-right) → **Import data** →
    choose `playtest_data.json` from the folder where you ran the old exe.
11. Click **👥 Team** → add each teammate's Gmail address → send them the link.

You can now quit the old exe (tray icon → Quit) and untick "Start with Windows".

---

**Free plan limits** (plenty for a small team): 50,000 reads and 20,000 writes per day, 1 GB of storage.
**Backups:** click your name → *Download full backup* every so often.
