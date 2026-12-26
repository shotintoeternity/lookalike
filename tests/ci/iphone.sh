#!/usr/bin/env bash
# Test the fonts in iPhone simulators on a Mac with Xcode, one after the other. Run tests/ci/prepare.py first.
#   tests/ci/iphone.sh [17.5 18.6 ...]     iOS versions, or the newest one here if none are given
# Pictures go to pictures/, or to the folder in PICTURES.
set -uo pipefail
cd "$(dirname "$0")/../.."
out=${PICTURES:-pictures} bad=0
swiftc -O -sdk "$(xcrun --sdk iphonesimulator --show-sdk-path)" -target "$(uname -m)-apple-ios17.0-simulator" tests/engine/coretext.swift -o coretext-ios || exit 1
for want in "${@:-}"; do
  phone=$(xcrun simctl list devices available -j | python3 -c '
import json, re, sys
want, r = sys.argv[1], []
for runtime, phones in json.load(sys.stdin)["devices"].items():
    m = re.search(r"iOS-([\d-]+)$", runtime)
    if m and (not want or m[1].replace("-", ".") == want):
        r += [(tuple(map(int, m[1].split("-"))), x["name"], x["udid"]) for x in phones if x["name"].startswith("iPhone")]
if not r: sys.exit(f"no such iPhone here: {want}")
v, name, id = max(r); print(id, ".".join(map(str, v)), name)' "$want") || { bad=1; continue; }
  read -r id ios name <<< "$phone"; echo "== $name, iOS $ios"
  [ -n "${GITHUB_STEP_SUMMARY:-}" ] && printf '\n| %s simulator, iOS %s | | |\n|---|---|---|\n' "$name" "$ios" >> "$GITHUB_STEP_SUMMARY"
  xcrun simctl boot "$id" && xcrun simctl bootstatus "$id" -b | tail -1 || { bad=1; continue; }
  # An old result must not pass for a new one.
  rm -f coretext-ios.json
  xcrun simctl spawn "$id" "$PWD/coretext-ios" "$PWD/build/engine" "$PWD/coretext-ios.json" &&
    SHOW=${SHOW:-40} node tests/engine/report.js "iOS $ios apps, Core Text" build/engine coretext-ios.json || bad=1
  SHOW=${SHOW:-40} node tests/engine/open.js ios build/ios || bad=1
  mkdir -p "$out"; for f in build/ios/*.png; do [ -f "$f" ] && mv "$f" "$out/ios-$ios-${f##*/ios-}"; done  # Bitrise keeps no folders
  xcrun simctl shutdown "$id"  # the next one must be the only one running
done
exit $bad
