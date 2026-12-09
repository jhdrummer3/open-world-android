#!/usr/bin/env python3
# Primary owners: Carol Weeks and Joshua Hildebrand
# Tap through Open World on the virtual Android phone (emulator-5554 only, never a real phone).
# It reads what TalkBack would find on each screen.
import re, subprocess, sys, time
ADB = ["adb", "-s", "emulator-5554"]
PKG = "io.github.jhdrummer3.openworld"
bad = []


def adb(*a):
    return subprocess.run(ADB + list(a), capture_output=True, text=True).stdout


def screen():
    # Remove the old copy first: reading fails while the game is moving, and an old copy would fool us.
    adb("shell", "rm", "-f", "/sdcard/ui.xml")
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


def find(text):
    # Start the swipes low down: a swipe on the road picture changes speed instead of scrolling.
    for move in [("2200", "1600")] * 5 + [("300", "1800")] * 4:
        for c, t, b in screen():
            if c == "Button" and t.startswith(text) and b[2] > b[0] and b[3] - b[1] > 80:
                return str((b[0] + b[2]) // 2), str((b[1] + b[3]) // 2)
        adb("shell", "input", "swipe", "540", move[0], "540", move[1], "1500")
        time.sleep(0.7)
    print("FAIL no button", text, [t for _, t, _ in screen()], flush=True)
    bad.append("button " + text)


def tap(text):
    at = find(text)
    if at:
        adb("shell", "input", "tap", *at)
        time.sleep(1.5)


def pause():
    adb("shell", "input", "keyevent", "BACK")
    time.sleep(1)


def swipe(y1, y2):
    # Slow, so the page stops where the finger stops.
    adb("shell", "input", "swipe", "540", str(y1), "540", str(y2), "1500")
    time.sleep(0.7)


def drive(text, secs=1):
    """While driving: find the button with the game paused, carry on, tap it, wait, pause again.
    Carrying on scrolls back to the top, so scroll down the same way again before the tap."""
    for _ in range(3):
        swipe(300, 1800)
    for down in range(4):
        for c, t, b in screen():
            if c == "Button" and t.startswith(text) and b[2] > b[0] and b[3] - b[1] > 80:
                adb("shell", "input", "keyevent", "P")
                time.sleep(0.7)
                for _ in range(down):
                    swipe(2200, 1700)
                adb("shell", "input", "tap", str((b[0] + b[2]) // 2), str((b[1] + b[3]) // 2))
                time.sleep(secs)
                pause()
                return
        swipe(2200, 1700)
    print("FAIL no button", text, flush=True)
    bad.append("button " + text)


adb("shell", "pm", "clear", PKG)
adb("logcat", "-c")
adb("shell", "am", "start", "-n", PKG + "/.MainActivity")
see("What is your player name", 40); tap("Start")
see("Home: none yet"); tap("Rent Starter Apartment"); see("Signed apartment lease")
tap("Unlock door"); see("Door unlocked"); tap("Step outside"); see("porch"); tap("Lock door"); see("Ready to head out")
tap("Jobs"); see("Job board in Maple Ridge")
# Some jobs need a bigger truck and are refused, so try each one until a drive starts.
for job in [t for c, t, _ in screen() if c == "Button" and t.startswith("Accept: ")]:
    tap(job)
    shown = [t for _, t, _ in screen()]
    if not any("too small" in t for t in shown):
        break
    print("ok   refused, truck too small", flush=True)
pause(); see("Speed 0 (target 0)"); see("Resume")
drive("Faster"); see("(target 5)"); drive("Faster", 3); see("Speed 10 (target 10)")
drive("Slower", 3); see("Speed 5 (target 5)")
drive("Brake", 5); see("Speed 0 (target 0)")
drive("Get out"); see("Get back in"); drive("Walk forward"); drive("Get back in"); see("Get out")
tap("Abandon job"); see("Give up this delivery"); tap("OK"); see("Job abandoned")
log = adb("logcat", "-d")
for line in log.splitlines():
    if ("FATAL EXCEPTION" in line) or ("CONSOLE" in line and ("rror" in line or "missing" in line)):
        bad.append(line); print("FAIL", line)
print("FAILED" if bad else "All phone checks passed.")
sys.exit(bool(bad))
