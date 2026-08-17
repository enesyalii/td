# Web2APK Maker

Turn any website into an installable Android APK directly on your phone.

## Download

The ready-to-install APK is here:

**`web2apk/dist/Web2APK-Maker.apk`**

Copy it to your Android device, open it, and allow installation from unknown sources if prompted.

## How it works

1. Open **Web2APK Maker** on your Android device.
2. Enter a website URL (must start with `http://` or `https://`).
3. Enter an app name (up to 20 characters).
4. Tap **Generate APK**.
5. Share or install the generated APK.

Each generated app is a lightweight WebView wrapper that opens your website fullscreen. Every build gets a unique package name so you can install multiple website apps side by side.

## Rebuild from source

Requirements: JDK 17+, Android SDK.

```bash
cd web2apk
./build.sh
```

The script creates a signing keystore (first run only), builds the embedded WebView template, and outputs `dist/Web2APK-Maker.apk`.

## Project layout

- `app/` — Web2APK Maker UI and on-device APK generator
- `template/` — WebView shell used as the base for generated apps

## Notes

- Generated APKs are signed with an app-embedded key so they install without Android Studio.
- Some websites block embedding in WebViews; those sites may not work inside generated apps.
- App names longer than 20 characters are trimmed to fit Android resource limits.
