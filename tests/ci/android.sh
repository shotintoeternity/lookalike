#!/usr/bin/env bash
# Start an Android emulator with Chrome on GitHub's Linux machine. API sets the Android version.
set -euo pipefail
export PATH="$ANDROID_HOME/platform-tools:$PATH"
echo "$ANDROID_HOME/platform-tools" >> "$GITHUB_PATH"
tools="$ANDROID_HOME/cmdline-tools/latest/bin" image="system-images;android-$API;google_apis;x86_64"
echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm.rules > /dev/null
sudo udevadm control --reload-rules && sudo udevadm trigger --name-match=kvm
sudo rm -rf "$ANDROID_HOME/ndk"  # several GB not used here, and the emulator needs the space
for try in 1 2 3; do  # the download sometimes arrives broken
  (yes || true) 2>/dev/null | "$tools/sdkmanager" --install "$image" platform-tools emulator "platforms;android-$API" > /dev/null && break
  [ $try = 3 ] && exit 1; sleep 5
done
export ANDROID_USER_HOME="$HOME/.android" ANDROID_AVD_HOME="$HOME/.android/avd"; mkdir -p "$ANDROID_AVD_HOME"
echo no | "$tools/avdmanager" create avd --force -n phone -k "$image" -d pixel_7 > /dev/null
echo 'disk.dataPartition.size=6G' >> "$ANDROID_AVD_HOME/phone.avd/config.ini"; df -h "$HOME" | tail -1
nohup "$ANDROID_HOME/emulator/emulator" -avd phone -no-window -gpu swiftshader_indirect -no-snapshot -no-audio -no-boot-anim -memory 4096 -accel on > emulator.log 2>&1 & phone=$!
for ((i = 0; i < 200; i++)); do
  [ "$(timeout 10 adb shell getprop sys.boot_completed 2> /dev/null)" = 1 ] && break
  kill -0 $phone 2> /dev/null && [ $i -lt 199 ] || { tail -40 emulator.log; exit 1; }
  sleep 2
done
echo "Android $(adb shell getprop ro.build.version.release)"
# A phone that has only just started is busy for minutes, and then stops programs that take long.
for ((i = 0; i < 15; i++)); do
  load=$(adb shell cat /proc/loadavg | cut -d. -f1) || load=; [ "${load:-99}" -lt 4 ] && break; sleep 8
done
echo "load $load after $((i * 8)) seconds"
# Even then it can miss a command.
again() { for ((n = 0; n < 6; n++)); do "$@" && return; sleep 5; done; echo "failed: $*"; return 1; }
chrome() { adb shell dumpsys -t 60 package com.android.chrome | awk '/versionName/ && !n++ { print } END { exit !n }'; }
again chrome  # stops here if the image has no Chrome
again adb shell settings put global hide_error_dialogs 1
for p in com.google.android.apps.wellbeing com.google.android.googlequicksearchbox com.google.android.youtube com.google.android.apps.photos com.google.android.apps.messaging; do
  adb shell pm disable-user --user 0 $p > /dev/null 2>&1 || true
done
# Skip the welcome pages of Chrome.
again adb shell "echo '_ --disable-fre --no-default-browser-check --no-first-run' > /data/local/tmp/chrome-command-line"
again adb shell am set-debug-app --persistent com.android.chrome
again adb shell am force-stop com.android.chrome
