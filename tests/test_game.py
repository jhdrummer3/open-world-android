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

    def answer_quiz(plan):
        """Answer the questions screen. plan: True = right answer, False = wrong, a number = that choice."""
        for want in plan:
            if want is True or want is False:
                right = js("quiz.questions[quiz.choices.length].answer")
                pick = right if want else (right + 1) % 4
            else:
                pick = want
            pg.locator("#quiz-choices button").nth(pick).click()

    def take_job():  # one that fits the truck
        js("data.jobs[0].cls = 1; refreshAll()")
        pg.click("#job-list button >> nth=0")

    check("newSave starts at $50,000 minimum with Plane owned and stocked kitchen", js("""(() => {
        const d = newSave();
        return d.money === 50000 && d.plane.owned === true && d.plane.fuel === 100
          && d.inventory.groceries >= 6 && d.inventory.coffee >= 6;
    })()"""))
    pg.fill("#driver-name", "Tester")
    pg.click("#start-game")
    check("players get their money, on the Home screen", js("data.money") == 56467.49 and pg.is_visible("#page-home"))
    check("daily streak paid once on start", js("data.streak.count") == 1 and js("claimDailyStreak(data)") is None)
    check("developers get more, once", js("""['Josh','carol Weeks',' CHASE','Kevin'].every(n => {
        const d = newSave(); d.driver = n; grantMoney(d); grantMoney(d); return d.money >= 2365946; })"""))
    check("every city has a home with full-size kitchen, coffee pot, and fridge", js("Object.keys(CITIES).every(c => HOMES.some(h => h.city === c && h.desc.includes('Coffee Pot') && h.desc.includes('Fridge')) && PLACE_SOUNDS[c] && Sfx)"))
    js("data.money = 1000; refreshAll()")
    go("bank"); key("bank-actions", "open")
    check("bank says no without home and job", "denied" in status(), status())
    go("home"); key("home-actions", "rent")
    check("rent apartment", js("data.money") == 650 and js("data.home.inside") and js("data.home.fingerprint_enrolled"))
    key("home-actions", "fingerprint")
    check("fingerprint lock check verifies", "Fingerprint verified" in status(), status())
    key("home-actions", "door")
    check("locked fingerprint door denies exit", js("data.home.inside") and "fingerprint lock" in status().lower(), status())
    key("home-actions", "coffee")
    check("full-size kitchen coffee pot brews coffee", js("data.inventory.coffee") == 5 and "Coffee Pot" in status(), status())
    key("home-actions", "fridge")
    check("full-size kitchen fridge opens and uses groceries", js("data.inventory.groceries") == 5 and "Fridge" in status(), status())
    go("mall"); key("mall-actions", "walk-mall"); key("mall-actions", "quick-groceries"); key("mall-list", "espresso_kit")
    check("mall shopping and grocery restock work", js("data.inventory.groceries") == 17 and js("data.inventory.coffee") == 15 and js("data.inventory.mall_items.includes('espresso_kit')"), status())
    go("combat"); key("combat-gear", "gear-boxing_gloves"); key("combat-actions", "train"); key("combat-opponents", "fight-sparring_partner")
    check("combat fight starts", js("!!data.combat.active") and "Round 1" in status(), status())
    money_pre_fight = js("data.money")
    for _ in range(12):
        if not js("!!data.combat.active"):
            break
        if js("data.combat.combo >= 2 && data.combat.stamina >= 25"):
            key("combat-actions", "finisher")
        elif js("data.combat.active.intent === 'guard' && data.combat.stamina >= 22"):
            key("combat-actions", "kick")
        elif js("data.combat.stamina >= 10"):
            key("combat-actions", "jab")
        else:
            key("combat-actions", "block")
    check("combat victory awards cash and wins", js("data.combat.wins") >= 1 and js("data.combat.active") is None and js("data.money") > money_pre_fight, status())
    key("combat-actions", "rest")
    check("combat rest restores full HP and stamina", js("data.combat.hp === data.combat.max_hp && data.combat.stamina === 100"), status())
    go("plane"); key("plane-actions", "plane-start"); key("plane-list", "fly-Ironport")
    check("starter plane flies immediately to another town", js("data.city") == "Ironport" and js("data.plane.flights") == 1, status())
    js("flyPlane('Maple Ridge', false); data.money = 650; data.home.inside = true; data.home.room = 0; refreshAll()")
    go("jobs"); take_job()
    check("cannot drive while inside", js("trip") is None and "inside" in status(), status())
    key("work-list", "freight"); answer_quiz([True, True, True, True]); key("work-list", "shift")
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
    js("data.money += 1000; data.school.cdl = false; data.city_life.pay_with = 'cash'"); go("school"); key("school-list", "lic-cdl")
    answer_quiz([True] * 6)
    check("CDL written test", js("data.school.written") and js("data.school.cdl") and pg.is_visible("#page-school"), status())
    js("data.school.cdl = false; data.school.written = false")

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
    for n in ["drive", "jobs", "home", "store", "mall", "combat", "bank", "friends", "garage", "plane", "school", "jail", "court", "map", "stats", "settings", "help",
              "notifications", "streak", "pregnancy", "build", "pets", "classes", "lifepulse", "town", "restaurants", "travel", "fun", "library", "marina", "arcade"]:
        go(n)
        blank = js("[...document.querySelectorAll('button')].filter(b => b.offsetParent && !(b.textContent.trim() || b.ariaLabel)).length")
        check("screen " + n, pg.is_visible("#page-" + n) and blank == 0)
    js("Sfx.unlock()"); pg.wait_for_timeout(1500)
    check("all sounds load", js("Sfx.loaded()") == "259 of 259", js("Sfx.loaded()"))
    js("data.home.inside = true; data.home.room = 0; trip = null")
    js("for (let i = 0; i < 4; i++) walkRoom()"); js("useFurniture('computer')"); pg.wait_for_timeout(1000)
    js("trip = {rain: true, outside: false}; weatherSounds(20); trip = null; Sfx.engineOff(); Sfx.hush('room')")
    js("for (const k of ['truck','car','chevy','ford','corvette']) Sfx.engine(50, 1, true, k); Sfx.engineOff()")
    check("every sound the game asks for exists", js("""async () => {
        const src = await (await fetch('life.js')).text() + await (await fetch('life2.js')).text() + await (await fetch('classes.js')).text() + await (await fetch('game.js')).text() + await (await fetch('sounds.js')).text();
        const names = [...src.matchAll(/(?:sfx|play)\\("([a-z_]+)"/g)].map(m => m[1]);
        const res = await Promise.all([...new Set(names)].map(async n => (await fetch(`sounds/${n}.wav`)).ok ? '' : n));
        return res.filter(Boolean).join();
    }""") == "")
    # ---- 2.8.0: friend requests, pregnancy, building, pets, routine, everyday sounds
    js("show('friends'); data.friends = []; data.spouse = null; refreshAll()")
    js("sendFriendRequest(DEFAULT_PLAYERS[2])")
    check("friend request sent", js("data.friend_requests.sent.length") == 1)
    js("acceptSentRequest(DEFAULT_PLAYERS[2].name)")
    check("friend request accepted", js("data.friends.includes(DEFAULT_PLAYERS[2].name)") and js("unreadCount(data)") > 0)
    check("everyone who joined listed", "(you)" in pg.inner_text("#joined-list"))
    js("data.spouse = 'Maya'; data.money = 500000; show('pregnancy'); refreshAll()")
    pg.click('#preg-actions button[data-key="days"]')
    check("quick pregnancy started", js("data.pregnancy.active && data.pregnancy.mode === 'days'"))
    weeks = js("""[0,1,2,3,4,5,6,7,8,9].map(d => { const p = {...data.pregnancy, start: todayStr(new Date(localDate().getTime() - d * 864e5 - 36e5*0))};
        const g = pregnancyProgress(p); return [g.trimester, g.month, g.ready]; })""")
    check("9 days: 3 days per trimester, 1 day per month", [w[0] for w in weeks[:9]] == [1,1,1,2,2,2,3,3,3]
          and [w[1] for w in weeks[:9]] == list(range(1, 10)) and weeks[9][2] and not weeks[8][2], str(weeks))
    js("data.pregnancy.start = todayStr(new Date(localDate().getFullYear(), localDate().getMonth(), localDate().getDate() - 6)); refreshAll()")
    pg.click('#preg-actions button[data-key="appt"]'); pg.click('#preg-actions button[data-key="crave"]')
    pg.click('#preg-actions button[data-key="talk"]'); pg.click('#preg-actions button[data-key="kick"]')
    pg.fill("#baby-name", "Rosie"); pg.click('#preg-actions button[data-key="suggest"]')
    check("appointment, craving, names, kicks", js("data.pregnancy.done_appts.length === 1 && data.pregnancy.craving_fed && data.pregnancy.names.length === 2 && data.pregnancy.kicks === 1"))
    js("data.pregnancy.start = todayStr(new Date(localDate().getFullYear(), localDate().getMonth(), localDate().getDate() - 9)); refreshAll()")
    pg.click('#preg-actions button[data-key="birth"]')
    check("baby born", js("data.children.length") == 1 and js("data.children[0].name") == "Rosie")
    js("show('pets')"); pg.click('#shelter-list button[data-key="Buddy"]')
    m = js("data.money"); pg.click('#pets-care button[data-key="feed"]')
    check("pet adopted, feeding pays $800", js("data.pets.length") == 1 and js("data.money") == m + 800)
    m = js("data.money"); pg.click('#groomer-list button[data-key="bath"]'); pg.click('#vet-list button[data-key="checkup"]')
    check("groomer and vet pay $800 each", js("data.money") == m + 1600 - 40 - 75)
    js("show('build')"); pg.click('#build-lots button[data-key="farm"]')
    for _ in range(6): pg.click('#build-actions button[data-key="work"]')
    check("farm built", js("data.builds[0].done") and js("data.home.owned.includes(data.builds[0].id)"))
    pg.click('#build-actions button[data-key="plant"]')
    js("data.builds[0].fields.forEach(f => { f.ready_at = 0; })"); m = js("data.money")
    pg.click('#build-actions button[data-key="harvest"]')
    check("harvest sells crops", js("data.money") == m + 300)
    pg.click('#build-actions button[data-key="move"]')
    check("moved into built farm", js("data.home.active === data.builds[0].id"))
    js("show('home'); data.home.inside = true; data.home.apt_rented = true; refreshAll()")
    for k in js("DAILY_ROUTINE.map(r => r.id)"):
        pg.click(f'#routine-actions button[data-key="r-{k}"]')
    check("daily routine done", "All done" in pg.inner_text("#routine-info"))
    picks = js("""(() => { const s = new Set(); let x = 1; const r = () => (x = (x * 16807) % 2147483647) / 2147483647;
        for (let i = 0; i < 300; i++) s.add(everydayLifeSound(new Date(2026, 11, 13, 9, 30), 'Maple Ridge', r)); return [...s]; })()""")
    check("Sunday morning sounds", "life_church_bells" in picks and "life_playground" in picks, str(picks))
    # ---- 2.9.0: archery classes and college
    js("data.money = 500000; data.archery = newArchery(); data.college = newCollege(); show('classes'); refreshAll()")
    check("archery classes listed", js("document.querySelectorAll('#archery-classes button').length") == 6)
    pg.click('#archery-classes button[data-key="draw"]')
    check("locked class refused", "Pass Archery 1" in status(), status())
    pg.click('#archery-classes button[data-key="safety"]')
    check("archery class started", js("data.archery.end !== null") and "Arrow 1 of 6" in status(), status())
    for _ in range(6):
        aim = {-1: "right", 0: "center", 1: "left"}[js("data.archery.end.drift")]
        pg.click(f'#archery-shoot button[data-key="{aim}"]')
    check("passed Archery 1 by aiming into the wind", js("data.archery.passed") == 1, status())
    check("shoot buttons hidden after the end", js("document.querySelectorAll('#archery-shoot button').length") == 0)
    pg.click('#college-majors button[data-key="justice"]')
    check("enrolled in criminal justice", js("data.college.major") == "justice")
    m = js("data.money"); pg.click('#college-actions button[data-key="pay"]')
    check("tuition paid", js("data.money") == m - 1500)
    for _ in range(3): pg.click('#college-actions button[data-key="lecture"]')
    pg.click('#college-actions button[data-key="exam"]')
    check("exam answers shown and focused", js("document.querySelectorAll('#exam-answers button').length") == 3
          and js("document.activeElement.parentElement.id") == "exam-answers")
    for _ in range(3):
        pos = js("""(() => { const [q, ans] = examQuestion(data);
            const l = findMajor('justice').courses[data.college.course].lessons.find(x => x[1] === q); return ans.indexOf(l[2]); })()""")
        pg.locator('#exam-answers button').nth(pos).click()
    check("course passed with an A", js("data.college.credits") == 4 and "with an A" in status(), status())
    js("data.college.degrees = ['Test degree']; data.employment = {hired: true, role_id: 'x', role_title: 'Clerk', employer: 'Shop', pay: 200, shifts: 0}; data.bank.opened = false")
    m = js("data.money"); js("workShift()")
    check("degree adds 20 percent to a shift", js("data.money") == m + 240, status())
    pg.reload()
    check("classes saved", js("data.archery.passed") == 1 and js("data.college.credits") == 4)
    # ---- 2.10.0: college degree career jobs
    check("every college major unlocks at least 2 degree jobs and valid sounds", js("""async () => {
        const missingJobs = COLLEGE_MAJORS.filter(m => degreeJobsFor(m.degree).length < 2).map(m => m.id);
        const sounds = [...new Set(EMPLOYMENT_ROLES.map(r => r.sound).filter(Boolean))];
        const badSfx = (await Promise.all(sounds.map(async s => (await fetch(`sounds/${s}.wav`)).ok ? '' : s))).filter(Boolean);
        return JSON.stringify({ missingJobs, badSfx });
    }""") == '{"missingJobs":[],"badSfx":[]}')
    js("data.college.degrees = []; data.employment = {hired: false, role_id: null, role_title: '', employer: '', pay: 0, shifts: 0}; show('jobs'); refreshAll()")
    pg.click('#work-list button[data-key="elem_teacher"]')
    check("degree job refused without degree", not js("data.employment.hired") and "Bachelor of Arts in Education" in status(), status())
    js("data.college.degrees = ['Bachelor of Arts in Education']; refreshAll()")
    check("education degree unlocks teaching jobs and leaves nursing locked",
          "Degree job:" in pg.inner_text('#work-list button[data-key="elem_teacher"]')
          and "Degree job:" in pg.inner_text('#work-list button[data-key="special_ed_teacher"]')
          and "Locked:" in pg.inner_text('#work-list button[data-key="registered_nurse"]'))
    pg.click('#work-list button[data-key="elem_teacher"]')
    check("a job interview starts with 4 questions", pg.is_visible("#page-quiz") and js("quiz.questions.length") == 4)
    answer_quiz([True, True, True, False])
    check("hired as Elementary School Teacher", js("data.employment.role_id") == "elem_teacher", status())
    check("interview score is spoken", "3 of 4" in status(), status())
    m = js("data.money"); js("data.bank.opened = false"); pg.click('#work-list button[data-key="shift"]')
    check("teaching shift pays degree bonus and speaks teaching task",
          js("data.money") == m + 744 and "phonics and reading lesson" in status(), status())
    # ---- 2.11.0 and 2.12.0
    check("new screens are in the menu", all(pg.locator(f'#tabs button[data-page="{n}"]').count() == 1
          for n in ("lifepulse", "town", "restaurants", "travel", "fun")))
    check("every degree has at least 2 jobs and every job sound exists", js("""async () => {
        const missingJobs = COLLEGE_MAJORS.filter(m => degreeJobsFor(m.degree).length < 2).map(m => m.id);
        const sounds = [...new Set(EMPLOYMENT_ROLES.map(r => r.sound).filter(Boolean)), ...MALL_STORES.map(s => s.sound), ...TOWN_SHOPS.map(s => s.sound)];
        const badSfx = (await Promise.all(sounds.map(async s => (await fetch(`sounds/${s}.wav`)).ok ? '' : s))).filter(Boolean);
        return JSON.stringify({ majors: COLLEGE_MAJORS.length, missingJobs, badSfx });
    }""") == '{"majors":18,"missingJobs":[],"badSfx":[]}')
    js("data.money = 5000; data.home.apt_rented = true; data.bank.opened = true; data.bank.checking = 1000; data.bank.savings = 0; refreshAll()")
    go("bank")
    pg.fill("#bank-amount", "123.45"); key("bank-extras", "dep")
    check("deposit any amount", abs(js("data.bank.checking") - 1123.45) < 0.001 and abs(js("data.money") - 4876.55) < 0.001, status())
    pg.fill("#bank-amount", "$2,000"); key("bank-extras", "wd")
    check("cannot withdraw more than checking", abs(js("data.bank.checking") - 1123.45) < 0.001 and "only have" in status(), status())
    pg.fill("#bank-amount", "23.45"); key("bank-extras", "wd")
    check("withdraw any amount", abs(js("data.bank.checking") - 1100) < 0.001, status())
    key("bank-extras", "card"); answer_quiz([6])
    check("bank card with fingerprint PIN", js("data.city_life.card.has && data.city_life.card.finger") == "Left index finger"
          and js("data.city_life.pay_with") == "card", status())
    js("data.children = [{name: 'Emma', days: 200, care: 50}]; show('mall'); refreshAll()")
    key("mall-stores", "s-toys")
    m, c = js("data.money"), js("data.bank.checking")
    key("mall-stores", "i-toys-0"); answer_quiz([6])
    check("buy a toy by card with the right finger", js("data.money") == m and abs(js("data.bank.checking") - (c - 25)) < 0.001
          and js("data.children[0].care") > 50, status())
    key("mall-stores", "i-toys-0"); answer_quiz([0])
    check("wrong finger is refused", "not recognized" in status() and abs(js("data.bank.checking") - (c - 25)) < 0.001, status())
    key("mall-stores", "back"); key("mall-stores", "paywith")
    check("switch to cash", js("data.city_life.pay_with") == "cash")
    check("mall has the asked-for stores", js("""['Furniture','Clothing','Sports','Technology','Jewelry','Books','Lingerie and sleepwear','Bath and body','Toys','Baby clothes']
        .every(k => MALL_STORES.some(s => s.kind === k))"""))
    go("restaurants")
    check("11 restaurants and 5 bars and clubs", js("RESTAURANTS.filter(v => v.kind === 'restaurant').length") == 11
          and js("RESTAURANTS.filter(v => v.kind !== 'restaurant').length") == 5)
    key("rest-list", "v-brass_owl"); m = js("data.money"); key("rest-list", "m-brass_owl-0")
    check("order a drink at the bar", js("data.money") == m - 7 and "do not drive" in status(), status())
    key("rest-list", "taxi")
    check("taxi home", js("data.inventory.buzz") == 0, status())
    go("travel"); js("data.city = 'Maple Ridge'; refreshAll()")
    key("travel-list", "t-bus"); key("travel-list", "d-bus-Granite City")
    check("ride the bus to Granite City", js("data.city") == "Granite City", status())
    key("travel-list", "back"); key("travel-list", "t-air"); key("travel-list", "d-air-Ocean Bay")
    check("fly to Ocean Bay", js("data.city") == "Ocean Bay" and js("data.city_life.trips.length") == 2, status())
    go("fun"); key("fun-list", "snack"); key("fun-list", "m-detective")
    check("watch a movie with popcorn", "popcorn" in status() and js("data.city_life.movies.length") == 1, status())
    key("fun-list", "c-thunder")
    check("go to a concert", "encore" in status(), status())
    js("data.employment = {hired: false, role_id: null, role_title: '', employer: '', pay: 0, shifts: 0}; show('jobs'); refreshAll()")
    check("jobs at hospitals, schools and doctor's offices", all(pg.locator(f'#work-list button[data-key="{k}"]').count() == 1
          for k in ("paramedic", "teacher_aide", "medical_receptionist", "bartender", "baggage_handler", "usher", "bank_teller")))
    pg.click('#work-list button[data-key="paramedic"]'); answer_quiz([True, True, False, False])
    check("2 of 4 is not hired", not js("data.employment.hired") and "need 3" in status(), status())
    pg.click('#work-list button[data-key="paramedic"]'); answer_quiz([True, True, True, True])
    check("4 of 4 is hired", js("data.employment.role_id") == "paramedic", status())
    for _ in range(2):
        key("work-cats", "cat")
    check("job category filter", js("[...document.querySelectorAll('#work-list button')].every(b => !EMPLOYMENT_ROLES.find(r => r.id === b.dataset.key) || roleCategory(EMPLOYMENT_ROLES.find(r => r.id === b.dataset.key)) === 'hospital')")
          and pg.locator('#work-list button[data-key="bartender"]').count() == 0)
    go("lifepulse"); key("lp-actions", "q8"); answer_quiz([0, 0, 1, 0, 0, 1, 2, 3])
    check("journal's 8 questions", js("data.city_life.journal_answers[todayStr()].length") == 8 and "Paramedic" in js("data.city_life.journal_answers[todayStr()][1].a"), status())
    check("journal writes the day down", "Daily Journal" not in pg.inner_text("#journal-today") and len(pg.inner_text("#journal-today")) > 40)
    key("lp-actions", "eod"); answer_quiz([0, 3])
    check("end of day check-in", "Good night" in status(), status())
    go("town"); js("data.combat.hp = 10; refreshAll()"); key("town-actions", "h-er")
    check("hospital emergency room", js("data.combat.hp") == js("data.combat.max_hp"), status())
    go("map")
    check("places to live, work and more on the map", pg.locator("#places-list button").count() > 100)
    js("placeKind = PLACE_KINDS.findIndex(k => k[0] === 'live'); refreshAll()")
    pg.click('#places-list button:has-text("Rent Ocean Bay Beach Condos")')
    check("rent a place in any town", js("data.city_life.rental") == "r_ocean" and js("data.home.rent_due") == 1100, status())
    js("data.phone.model = 'phone_smart'; textTo = 0; refreshAll()"); go("bank")
    names = js("textablePlayers()")
    js(f"textTo = {names.index('Ray') if 'Ray' in names else 0}; refreshAll()")
    pg.fill("#text-message", "Want to get tacos?"); key("text-actions", "send")
    check("text a player and get a reply", "texted back" in status(), status())
    js("localStorage.setItem('open-world-messages', JSON.stringify([...JSON.parse(localStorage.getItem('open-world-messages')), {from: 'Mia', to: data.driver, text: 'Movie tonight?', time: Date.now(), read: false}])); lifeChecks()")
    check("notified of a new text", js("data.notifications[0].text").startswith("You have"))
    key("text-actions", "read")
    check("read texts from players", "Movie tonight" in status(), status())
    go("friends"); pg.fill("#friend-search", "ironport")
    check("friend search and online list", "matching" in pg.inner_text("#online-list")
          and all("Ironport" in t or "Chase" in t for t in pg.locator("#friends-list button").all_inner_texts()))
    # ---- 2.13.0: Livestock Market
    js("data.builds = []; data.city_life.pay_with = 'cash'; data.money = 20000; show('store'); refreshAll()")
    key("livestock-list", "buy-pig"); answer_quiz([1])
    check("saying no starts no farm", js("data.builds.length") == 0)
    m = js("data.money"); key("livestock-list", "buy-pig"); answer_quiz([0])
    check("buy a pig and start a farm", js("data.builds.length") == 1 and js("data.builds[0].done && data.builds[0].animals.pig") == 1
          and js("data.money") == m - 3400, status())
    key("livestock-list", "buy-duck")
    check("next animal goes to the same farm without asking", js("data.builds[0].animals.duck") == 1 and js("data.builds.length") == 1, status())
    check("every farm animal has its own sound file", js("""async () => {
        const s = FARM_ANIMALS.map(a => a.sound);
        const bad = (await Promise.all(s.map(async n => (await fetch(`sounds/${n}.wav`)).ok ? '' : n))).filter(Boolean);
        return new Set(s).size === s.length && !bad.length; }"""))
    blank = js("[...document.querySelectorAll('input')].filter(i => !((i.id && document.querySelector(`label[for='${i.id}']`)) || i.closest('label') || i.ariaLabel)).length")
    check("every text box has a label", blank == 0)
    # ---- 2.14.0
    js("data.money = 5000000; data.city_life.pay_with = 'cash'; data.school.cdl = false; data.licenses = {}; show('school'); refreshAll()")
    def right_license():
        return js("""(() => { const q = quiz.questions[quiz.choices.length]; return q.answer; })()""")
    key("school-list", "lic-drivers")
    for _ in range(6):
        pg.locator("#quiz-choices button").nth(right_license()).click()
    check("driver's license by written test", js("data.licenses.drivers") is True, status())
    key("school-list", "lic-cdl")
    answer_quiz([True, True, True, False, False, False])
    check("3 of 6 fails the CDL", not js("data.school.cdl"), status())
    key("school-list", "lic-cdl")
    answer_quiz([True, True, True, True, False, False])
    check("4 of 6 earns the CDL", js("data.school.cdl") is True, status())
    go("marina"); key("marina-list", "buy-fishing")
    check("buy a fishing boat", js("data.marina.boats.includes('fishing')"), status())
    key("marina-list", "out-fishing")
    check("boat needs a boating license", "Boating License" in status(), status())
    key("marina-list", "lic-boating"); answer_quiz([True] * 6)
    m = js("data.marina.earned"); key("marina-list", "out-fishing")
    check("work trip on the water pays", js("data.marina.earned") > m, status())
    key("marina-list", "trip"); key("marina-list", "out-fishing")
    check("fun trip on the water", "Sunset" in status(), status())
    go("arcade"); key("arcade-games", "t10")
    check("buy arcade tokens", js("data.arcade.tokens") == 10)
    js("startGame(ARCADE_GAMES.find(g => g.id === 'skee')); clearGame(); skeePrompt()")
    for _ in range(9):
        js("clearGame(); arcadeInput(2); clearGame(); if (game) skeePrompt()")
    check("skee-ball pays tickets", js("game") is None and js("data.arcade.tickets") > 0, status())
    js("data.arcade.tickets = 100; refreshAll()"); key("prize-list", "prize-0")
    check("prize counter", "Sticker sheet" in js("data.arcade.prizes.join()"))
    js("startGame(ARCADE_GAMES[0]); clearGame(); whackNext()")
    side = js("game.wait"); js("clearGame()"); pg.keyboard.press(str(side + 1)); js("clearGame()")
    check("whack with the keyboard", js("game.score") == 1)
    js("game = null")
    go("library")
    check("library bookshelf", pg.locator("#lib-books button").count() >= 33)
    check("chapters from archive files", js("""libChaptersFrom({metadata: {identifier: 'b'}, files: [
        {name: 'b2.mp3', format: 'VBR MP3', title: 'Two', track: '2/2', length: '60'},
        {name: 'b1.mp3', format: 'VBR MP3', title: 'One', track: '1/2', length: '01:00'}]}).map(c => c.title + c.seconds).join()""") == "One60,Two60")
    check("liquor store and spa at the mall", js("MALL_STORES.some(s => s.id === 'liquor') && MALL_STORES.some(s => s.id === 'spa')")
          and js("[...MALL_STORES, ...TOWN_SHOPS].every(s => s.items.length >= 6)"))
    pg.reload()
    check("city life saved", js("data.city_life.card.has && data.city_life.trips.length === 2 && data.life.energy >= 0"))
    check("no script errors", not errs, str(errs))
    b.close()
print("FAILED: " + ", ".join(bad) if bad else "All tests passed.")
sys.exit(bool(bad))
