#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ASSETS_DIR="$ROOT_DIR/app/src/main/assets"
KEYSTORE_PATH="$ASSETS_DIR/signing_keystore.p12"

mkdir -p "$ASSETS_DIR"

if [[ ! -f "$KEYSTORE_PATH" ]]; then
  keytool -genkeypair \
    -alias web2apk \
    -keyalg RSA \
    -keysize 2048 \
    -validity 10000 \
    -storetype PKCS12 \
    -keystore "$KEYSTORE_PATH" \
    -storepass web2apk \
    -keypass web2apk \
    -dname "CN=Web2APK, OU=Mobile, O=Web2APK, C=US"
fi

export ANDROID_HOME="${ANDROID_HOME:-/workspace/android-sdk}"
export PATH="$PATH:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools"

cd "$ROOT_DIR"
GRADLE="${GRADLE:-./gradlew}"
"$GRADLE" :template:assembleRelease :app:testReleaseUnitTest :app:assembleRelease

OUTPUT_DIR="$ROOT_DIR/dist"
mkdir -p "$OUTPUT_DIR"
cp "$ROOT_DIR/app/build/outputs/apk/release/app-release.apk" "$OUTPUT_DIR/Web2APK-Maker.apk"

# The published download lives with the website, so keep it in step with the build.
SITE_APK="$ROOT_DIR/../docs/Web2APK-Maker.apk"
if [[ -d "$(dirname "$SITE_APK")" ]]; then
  cp "$OUTPUT_DIR/Web2APK-Maker.apk" "$SITE_APK"
  echo "Updated site download: $SITE_APK"
fi

echo "Built APK: $OUTPUT_DIR/Web2APK-Maker.apk"
