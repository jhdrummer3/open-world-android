#!/usr/bin/env bash
# Primary owners: Carol Weeks and Joshua Hildebrand
# Start a hidden, silent virtual phone, install the built app and test it, then stop the phone.
# Run from the android folder: nix-shell emu.nix --run ../tests/android_run.sh
unset DISPLAY WAYLAND_DISPLAY
LOG=$(mktemp)
EMU=$(command -v emulator || echo "$ANDROID_HOME/emulator/emulator")
QT_QPA_PLATFORM=offscreen "$EMU" -avd tmtest -port 5554 -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect >"$LOG" 2>&1 &
PID=$!
for _ in $(seq 120); do
  [ "$(adb -s emulator-5554 shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ] && break
  kill -0 $PID 2>/dev/null || { tail -20 "$LOG"; exit 1; }
  sleep 2
done
sleep 5
adb -s emulator-5554 install -r build/OpenWorld.apk
python3 ../tests/android_smoke.py; R=$?
adb -s emulator-5554 emu kill >/dev/null
wait $PID
rm -f "$LOG"
exit $R
