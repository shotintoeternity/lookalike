#!/usr/bin/env bash
# Install the checking app on the connected phone or emulator, hand it text as other apps would, and read its answer.
#   tests/android/app.sh app.apk
set -euo pipefail
app=invalid.example.lookalike.check bad=0; mkdir -p pictures
screen() { adb exec-out uiautomator dump /dev/tty 2> /dev/null || true; }
expect() {  # name, what the screen must say
  for ((i = 0; i < 12; i++)); do
    if screen | grep -qF "$2"; then echo "ok: $1"; adb exec-out screencap -p > "pictures/android-check-$1.png"; return; fi
    sleep 2
  done
  echo "FAILED: $1, expected: $2"; screen | grep -oE '(text|content-desc)="[^"]+"' | head -30; adb exec-out screencap -p > "pictures/android-check-$1.png"; bad=1
}
send() { adb shell "am start -W -n $app/.Main -a android.intent.action.$1 -t text/plain --es android.intent.extra.$2 '$3'" > /dev/null; }
# A slow emulator covers the app with "System UI isn't responding". Crashes of the app itself are read from the log below.
adb shell settings put global hide_error_dialogs 1; adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS > /dev/null || true
adb install -r "$1"
send SEND TEXT $'Sign in at p\u0430ypal.com today';            expect shared "1 thing to look at closely"
send PROCESS_TEXT PROCESS_TEXT $'Он и я идём к маме, а у Саши дома кот. Привет, как дела?'; expect selected "Nothing found by these checks"
send SEND TEXT $'pay\u200bpal and \u3164admin';                expect hidden "2 things to look at closely"
adb shell am start -W -n $app/.Main -a android.intent.action.SEND -t text/plain > /dev/null; expect no-text "No text came with that"
adb shell am force-stop $app; adb shell am start -W -n $app/.Main > /dev/null; expect empty "Nothing pasted yet."
# Other apps must be offered it, both for sharing and over selected text.
for a in SEND PROCESS_TEXT; do
  offered=$(adb shell cmd package query-activities --brief -a android.intent.action.$a -t text/plain); if grep -qF "$app" <<< "$offered"; then echo "ok: offered for $a"; else echo "FAILED: not offered for $a"; bad=1; fi
done
log=$(adb logcat -d -s AndroidRuntime); if grep -qF "$app" <<< "$log"; then tail -30 <<< "$log"; bad=1; fi
exit $bad
