#!/usr/bin/env python3
# Primary owners: Carol Weeks and Joshua Hildebrand
# Tests for Open World for Android. Run with tests/run.sh.
import functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright

WWW = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "www")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=WWW))
threading.Thread(target=srv.serve_forever, daemon=True).start()
bad = []


def check(name, ok, extra=""):
    print(("ok   " if ok else "FAIL ") + name, "" if ok else extra, flush=True)
    if not ok:
        bad.append(name)


with sync_playwright() as p:
    b = p.chromium.launch(args=["--mute-audio", "--autoplay-policy=no-user-gesture-required"])
    pg = b.new_page(viewport={"width": 400, "height": 860})
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "favicon" not in m.text and "404" not in m.text else None)
    pg.on("dialog", lambda d: d.accept())
    pg.goto(f"http://127.0.0.1:{srv.server_port}/index.html")
    js = pg.evaluate
    status = lambda: pg.inner_text("#status")

    def go(n):
        pg.click(f'#tabs button[data-page="{n}"]')

    def key(box, k):
        pg.click(f'#{box} [data-key="{k}"]')

    def take_job():  # one that fits the truck
        js("data.jobs[0].cls = 1; refreshAll()")
        pg.click("#job-list button >> nth=0")

    pg.fill("#driver-name", "Tester")
    pg.click("#start-game")
    check("players get their money, on the Home screen", js("data.money") == 50467.49 and pg.is_visible("#page-home"))
    check("developers get more, once", js("""['Josh','carol Weeks',' CHASE','Kevin'].every(n => {
        const d = newSave(); d.driver = n; grantMoney(d); grantMoney(d); return d.money === 2365946; })"""))
    check("every city has a home and a sound", js("Object.keys(CITIES).every(c => HOMES.some(h => h.city === c) && PLACE_SOUNDS[c] && Sfx)"))
    js("data.money = 1000; refreshAll()")
    go("bank"); key("bank-actions", "open")
    check("bank says no without home and job", "denied" in status(), status())
    go("home"); key("home-actions", "rent")
    check("rent apartment", js("data.money") == 650 and js("data.home.inside"))
    go("jobs"); take_job()
    check("cannot drive while inside", js("trip") is None and "inside" in status(), status())
    key("work-list", "freight"); key("work-list", "shift")
    check("work pays cash", js("data.money") == 970, status())
    go("bank"); key("bank-actions", "open")
    check("bank opens", js("data.bank.opened"))
    key("bank-actions", "dep")
    check("deposit", js("data.bank.checking") == 125 and js("data.money") == 870)
    go("jobs"); key("work-list", "shift")
    check("pay goes to the bank", js("data.bank.checking") == 445)
    go("store"); key("store-list", "phone_flip"); key("store-list", "marriage_license")
    go("bank"); key("phone-actions", "call-ray")
    check("phone call", "Uncle Ray" in status())
    key("phone-actions", "text-boss")
    check("text", "Dispatch" in status())
    go("friends"); key("friends-list", "Maya-add"); key("friends-list", "Maya-marry")
    check("marry", js("data.spouse") == "Maya")
    go("home"); key("home-actions", "door")
    check("locked door keeps you in", js("data.home.inside"))
    key("home-actions", "lock"); key("home-actions", "door")
    go("jobs"); take_job()
    check("cannot drive with door unlocked", js("trip") is None and "unlocked" in status(), status())
    go("home"); key("home-actions", "smoke"); key("home-actions", "drink"); key("home-actions", "lock")

    # Focus stays on the same button after a refresh.
    pg.focus('#home-actions [data-key="lock"]'); js("refreshAll()")
    check("focus is kept", js("document.activeElement.dataset.key") == "lock")

    # A bot drives a whole trip. It obeys limits and red lights, and stops at the depot.
    js("""() => { window.bot = () => {
        let n = 0, t = trip;
        while (trip === t && t && n++ < 60000) {
          t.hornCool = 0;
          const lim = t.limitAt(t.pos + 60), left = t.length - t.pos;
          let want = Math.min(lim, t.limitAt(t.pos), t.topSpeed());
          const lt = t.lights.find(l => !l.done && l.pos > t.pos - 12 && l.state !== "green");
          if (lt && lt.pos - t.pos < 130) want = lt.pos - t.pos > 60 ? 25 : 0;
          if (left < 300) want = Math.min(want, 40);
          if (left < 120) want = 0;
          const near = t.roadworks.some(([s, e]) => s - 400 < t.pos && t.pos < e);
          if (t.lane === 0 && near) t.changeLane(1);
          t.target = want;
          const ev = []; t.update(0.05, ev); handleEvents(ev);
        }
        return n;
      }; }""")
    go("jobs"); take_job()
    check("job starts", js("!!trip") and pg.is_visible("#controls"), status())
    pg.wait_for_timeout(500)
    for c in ["c-faster", "c-fast20", "c-ahead", "c-traffic", "c-horn", "i-speed", "i-law", "i-dest", "c-pass", "c-slow20", "c-slower", "c-brake"]:
        pg.click("#" + c)
    pg.wait_for_function("trip.speed < 0.5")
    pg.click("#c-out")
    check("get out", js("trip.outside") and pg.is_visible("#walk-controls") and not pg.is_visible("#controls"))
    pg.click("#w-forward"); check("walk", "Front left" in status(), status())
    pg.click("#w-smoke"); pg.click("#w-in")
    check("get in", not js("trip.outside") and pg.is_visible("#controls"))
    js("paused = true"); money0 = js("data.money"); js("bot()")
    check("delivery finishes", js("trip") is None and js("data.stats.deliveries") == 1, status())
    check("delivery pays", js("data.money") > money0, f"{money0} {js('data.money')} {status()}")

    for lesson in ["l1", "l2", "l3", "cdl"]:
        for _ in range(8):
            go("school"); key("school-list", lesson); js("paused = true"); js("bot()")
            if js(f"data.school.lessons.includes('{lesson}') || ('{lesson}' === 'cdl' && data.school.cdl)"):
                break
        check("school " + lesson, js(f"data.school.lessons.includes('{lesson}') || ('{lesson}' === 'cdl' && data.school.cdl)"), status())
    go("school"); key("school-list", "written")
    for n in range(6):
        key("exam-choices", f"q{n}-0")
    check("written exam", js("data.school.written") and pg.is_visible("#page-school"), status())

    # Crime and punishment, with the dice fixed.
    js("data.home.inside = false; data.home.locked = true; data.law.wanted = 0; refreshAll()")
    js("breakIn(STREET_VEHICLES[4], 0.99)"); js("hotwire(STREET_VEHICLES[4], 0.99)")
    check("steal a car", js("truckDef().sound") == "corvette" and js("data.law.wanted") == 1)
    js("breakIn(STREET_VEHICLES[0], 0)")
    check("alarm raises wanted level", js("data.law.wanted") == 2)
    js("hotwire(STREET_VEHICLES[0], 0)")
    check("arrested", js("data.law.in_jail") and js("data.stolen_vehicle") is None and pg.is_visible("#page-jail"))
    go("jobs"); take_job()
    check("no driving in handcuffs", js("trip") is None)
    go("jail"); key("jail-actions", "serve"); key("jail-actions", "court"); key("court-actions", "guilty")
    check("court frees you", not js("data.law.in_jail"))
    key("court-actions", "tickets"); check("tickets paid", js("data.law.tickets") == 0, status())
    js("arrest('a test', 'Test', 100, 2)"); pg.wait_for_timeout(3200)
    check("jail time passes", not js("data.law.in_jail"))
    # Arrest in the middle of a drive.
    go("jobs"); take_job(); js("data.law.wanted = 2; handleEvents([['light_fine', 'x']])")
    check("arrest ends the drive", js("trip") is None and js("data.law.in_jail"), status())
    js("pleadGuilty()")

    # Closing the app in the middle of a drive puts the job back, and nothing else is lost.
    go("jobs"); n = js("data.jobs.length"); take_job(); js("save()")
    pg.reload()
    check("save survives closing", js("data.jobs.length") == n and js("data.spouse") == "Maya" and js("trip") is None)
    js("show('jobs')"); take_job(); pg.click("#i-abandon")
    check("abandon", js("trip") is None and "abandoned" in status(), status())
    for n in ["drive", "jobs", "home", "store", "bank", "friends", "garage", "school", "jail", "court", "map", "stats", "settings", "help"]:
        go(n)
        blank = js("[...document.querySelectorAll('button')].filter(b => b.offsetParent && !(b.textContent.trim() || b.ariaLabel)).length")
        check("screen " + n, pg.is_visible("#page-" + n) and blank == 0)
    js("Sfx.unlock()"); pg.wait_for_timeout(1500)
    check("all sounds load", js("Sfx.loaded()") == "128 of 128", js("Sfx.loaded()"))
    js("data.home.inside = true; data.home.room = 0; trip = null")
    js("for (let i = 0; i < 4; i++) walkRoom()"); js("useFurniture('computer')"); pg.wait_for_timeout(1000)
    js("trip = {rain: true, outside: false}; weatherSounds(20); trip = null; Sfx.engineOff(); Sfx.hush('room')")
    js("for (const k of ['truck','car','chevy','ford','corvette']) Sfx.engine(50, 1, true, k); Sfx.engineOff()")
    check("every sound the game asks for exists", js("""async () => {
        const src = await (await fetch('life.js')).text() + await (await fetch('game.js')).text() + await (await fetch('sounds.js')).text();
        const names = [...src.matchAll(/(?:sfx|play)\\("([a-z_]+)"/g)].map(m => m[1]);
        const res = await Promise.all([...new Set(names)].map(async n => (await fetch(`sounds/${n}.wav`)).ok ? '' : n));
        return res.filter(Boolean).join();
    }""") == "")
    check("no script errors", not errs, str(errs))
    b.close()
print("FAILED: " + ", ".join(bad) if bad else "All tests passed.")
sys.exit(bool(bad))
