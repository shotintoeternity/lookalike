#!/usr/bin/env bash
# Build the Android app from dist/check.html: android/build.sh [out.apk]
# Needs a JDK and the Android SDK (a platform and the build tools). Run scripts/make_check_page.py first.
# It is signed with a key made for this one build, so to update the app, remove the old one first. It keeps nothing.
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(sed -nE 's/^VERSION = "(.*)"$/\1/p' scripts/make_tools.py)
apk=${1:-dist/lookalike-android-$version.apk} out=build/android-app jar="$ANDROID_HOME/platforms/android-${API:-36}/android.jar"
tools=$(ls -d "$ANDROID_HOME"/build-tools/* | sort -V | tail -1)
IFS=. read -r a b c <<< "$version"
rm -rf "$PWD/build/android-app"; mkdir -p $out/classes $out/assets "$(dirname "$apk")"
grep -q 'function receive(' dist/check.html || { echo "dist/check.html is too old. Run scripts/make_check_page.py."; exit 1; }
cp dist/check.html $out/assets/
javac -Xlint:all,-options,-deprecation,-this-escape,-serial -Werror --release 17 -encoding UTF-8 -cp "$jar" -d $out/classes android/Main.java
"$tools/d8" --release --min-api 29 --lib "$jar" --output $out $(find $out/classes -name '*.class')
"$tools/aapt2" compile --dir android/res -o $out/res.zip
"$tools/aapt2" link -I "$jar" --manifest android/AndroidManifest.xml --version-code $((a * 10000 + b * 100 + c)) --version-name "$version" -A $out/assets -o $out/app.apk $out/res.zip
(cd $out && zip -q app.apk classes.dex)
"$tools/zipalign" -f 4 $out/app.apk $out/ready.apk
keytool -genkeypair -keystore $out/key.jks -storepass lookalike -alias app -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=Lookalike test build" 2> /dev/null
"$tools/apksigner" sign --ks $out/key.jks --ks-pass pass:lookalike --out "$apk" $out/ready.apk
"$tools/apksigner" verify "$apk"
if "$tools/aapt2" dump permissions "$apk" | grep uses-permission; then echo "the app must not ask for permissions"; exit 1; fi
ls -l "$apk"
