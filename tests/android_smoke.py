#!/usr/bin/env python3
# Tap through Open World on the virtual Android phone (emulator-5554 only, never a real phone).
# It reads what TalkBack would find on each screen.
import re, subprocess, sys, time
ADB = ["adb", "-s", "emulator-5554"]
PKG = "io.github.jhdrummer3.openworld"
bad = []


def adb(*a):
    return subprocess.run(ADB + list(a), capture_output=True, text=True).stdout


def screen():
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    out = []
    for n in re.findall(r"<node [^>]*>", adb("shell", "cat", "/sdcard/ui.xml")):
        get = lambda k: (re.search(f' {k}="([^"]*)"', n) or [0, ""])[1]
        box = [int(x) for x in re.findall(r"\d+", get("bounds"))]
        out.append((get("class").split(".")[-1], get("text") or get("content-desc"), box))
    return out


def see(text, secs=15):
    end = time.time() + secs
    while time.time() < end:
        if any(text in t for _, t, _ in screen()):
            print("ok  ", text, flush=True)
            return True
        time.sleep(1)
    print("FAIL", text, [t for _, t, _ in screen()][:25], flush=True)
    bad.append(text)
    return False


def tap(text):
    for _ in range(5):
        for c, t, b in screen():
            if c == "Button" and t.startswith(text) and b[2] > b[0] and b[3] > b[1]:
                adb("shell", "input", "tap", str((b[0] + b[2]) // 2), str((b[1] + b[3]) // 2))
                time.sleep(1.5)
                return
        adb("shell", "input", "swipe", "500", "1500", "500", "900", "300")
        time.sleep(0.7)
    print("FAIL no button", text, [t for _, t, _ in screen()], flush=True)
    bad.append("button " + text)


adb("shell", "pm", "clear", PKG)
adb("logcat", "-c")
adb("shell", "am", "start", "-n", PKG + "/.MainActivity")
see("What is your player name", 40); tap("Start")
see("Home: none yet"); tap("Rent Starter Apartment"); see("Signed apartment lease")
tap("Unlock door"); see("Door unlocked"); tap("Step outside"); see("porch"); tap("Lock door"); see("Ready to head out")
tap("Jobs"); see("Job board in Maple Ridge")
tap("Accept: "); see("Job accepted")
tap("Faster"); tap("Faster"); time.sleep(4); tap("Brake"); time.sleep(4); tap("Get out"); see("step outside")
tap("Get back in"); see("climb back in")
tap("Abandon job"); see("Give up this delivery"); tap("OK"); see("Job abandoned")
log = adb("logcat", "-d")
for line in log.splitlines():
    if ("FATAL EXCEPTION" in line) or ("CONSOLE" in line and ("rror" in line or "missing" in line)):
        bad.append(line); print("FAIL", line)
print("FAILED" if bad else "All phone checks passed.")
sys.exit(bool(bad))
