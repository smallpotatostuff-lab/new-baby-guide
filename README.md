# Welcoming a New Baby

A free, offline guide for expecting parents: shopping checklist, newborn care, vaccines, postpartum recovery and red flags. Educational only, not medical advice.

- **Web app (Android, iPhone, desktop):** https://smallpotatostuff-lab.github.io/new-baby-guide/
  - iPhone/iPad: open in Safari → Share → **Add to Home Screen**.
  - Android: open in Chrome → **Install app**.
- **Android app (APK):** https://github.com/smallpotatostuff-lab/new-baby-guide/releases/latest/download/new-baby.apk

Everything works offline after the first open, except "Ask AI" (which uses the reader's own Gemini key, stored only on their device).

## How it's built

| Path | What |
|---|---|
| `web/` | The site published to GitHub Pages: `index.html` (the whole guide in one file, with audio and the Quicksand font embedded), `manifest.webmanifest`, `sw.js` (offline cache), icons. |
| `android/` | Capacitor 9 Android project that packages `web/` into a fully offline app. |
| `tools/build.mjs` | Turns the single-file guide into `web/` (adds manifest, service worker, native share/save shim). |
| `.github/workflows/build.yml` | On every push to `main`: deploys `web/` to Pages and builds a signed APK + AAB, attached to a GitHub Release. |

To update the guide: `node tools/build.mjs path/to/welcoming-a-new-baby.html web` then commit and push.

The Android signing key is **not** in this repo. It lives in GitHub Actions secrets (`ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`). Keep a backup: every future update must be signed with the same key.
