#!/usr/bin/env bash
# Build the app, start it on the connected phone or emulator, and compare what it measured.
# Needs the Android SDK (platform and build tools), and tests/engine/make.py build/engine.
set -euo pipefail
cd "$(dirname "$0")/../.."
app=invalid.example.lookalike out=build/android jar="$ANDROID_HOME/platforms/android-${API:-36}/android.jar"
tools=$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1)
rm -rf $out; mkdir -p $out/classes pictures
cp -r build/engine $out/assets; cp dist/LookalikeSans-Regular.ttf $out/assets/LookalikeSans-Regular-real.ttf
javac -nowarn --release 17 -encoding UTF-8 -cp "$jar" -d $out/classes tests/android/Test.java
"$tools/d8" --min-api 26 --lib "$jar" --output $out $(find $out/classes -name '*.class')
"$tools/aapt2" link -I "$jar" --manifest tests/android/AndroidManifest.xml -A $out/assets -o $out/app.apk
(cd $out && zip -q app.apk classes.dex)
"$tools/zipalign" -f 4 $out/app.apk $out/ready.apk
# A key for this one run. The app is never given to anyone.
keytool -genkeypair -keystore $out/key.jks -storepass android -alias test -keyalg RSA -dname CN=test 2> /dev/null
"$tools/apksigner" sign --ks $out/key.jks --ks-pass pass:android $out/ready.apk
adb install -r $out/ready.apk
adb shell am start -W -n $app/.Test
for ((i = 0; i < 90; i++)); do
  if adb exec-out run-as $app cat files/result.json > $out/result.json 2> /dev/null && grep -q '^\[' $out/result.json; then break; fi
  sleep 2
  # The emulator's own system sometimes crashes and takes the app with it. Start it again then.
  if ((i % 15 == 14)) && ! adb shell pidof $app > /dev/null; then echo "The app is gone. Starting it again."; adb shell am start -W -n $app/.Test || true; fi
done
adb exec-out screencap -p > pictures/android-app.png
head -c 300 $out/result.json; echo
BY_WORD=1 SHOW=${SHOW:-40} node tests/engine/report.js "Android app" build/engine $out/result.json || { adb logcat -d -s Lookalike AndroidRuntime | tail -30; exit 1; }
