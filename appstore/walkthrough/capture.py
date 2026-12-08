import asyncio, json, subprocess
from playwright.async_api import async_playwright
DPR = 3; OUT = "/home/claude/video/shots"
MEM = [("me","Heather"),("s","Sarah"),("l","Linda"),("t","Tom"),("a","Ann"),("j","Joe")]
QS = [{"id":"q1","author_id":"s","author_name":"Sarah","question":"Where did Grandpa propose to you?","answer":"At the lake","wrong":["At a dance","On a train"],
       "note":"He was so nervous he nearly dropped the ring in the sand!","created_at":"2026-12-06T10:00:00Z","answers":[], "waiting":["me","l","t","a","j"]},
      {"id":"q2","author_id":"l","author_name":"Linda","question":"What was the name of our first dog?","answer":"Biscuit","wrong":["Rusty","Daisy"],
       "note":"","created_at":"2026-12-07T10:00:00Z","answers":[], "waiting":["me","s","t","a","j"]}]
CIRCLE = {"token":"x","family_name":"The Jenners","invite_code":"ABCDEFGH","me":{"id":"me","name":"Heather","is_founder":True},
          "members":[{"id":i,"name":n,"is_founder":i=="me"} for i,n in MEM],"questions":QS,"blocked":[],"synced":9e15,"seenAt":0}
frames = []
async def main():
    srv = subprocess.Popen(["python3","-m","http.server","8794"], cwd="/home/claude/sb", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
            c = await b.new_context(viewport={"width":402,"height":874}, device_scale_factor=DPR)
            await c.route("**/rest/v1/rpc/**", lambda r: r.fulfill(status=200, content_type="application/json", body="true"))
            pg = await c.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            n = {"i": 0}
            async def shot(scene, tap=None, wait=450):
                """tap: CSS selector to mark with a finger tap in this frame"""
                await pg.wait_for_timeout(wait)
                await pg.evaluate("document.querySelectorAll('#layer .toast, #layer .overlay').forEach(t => t.remove())")
                xy = None
                if tap:
                    bb = await pg.locator(tap).first.bounding_box()
                    xy = [round((bb["x"] + bb["width"]/2) * DPR), round((bb["y"] + bb["height"]/2) * DPR)]
                n["i"] += 1; f = f"{scene}_{n['i']:02d}.jpg"
                await pg.screenshot(path=f"{OUT}/{f}", type="jpeg", quality=92)
                frames.append({"scene": scene, "file": f, "tap": xy})
            async def clean(): await pg.evaluate("document.getElementById('layer').querySelectorAll('.overlay').forEach(o => o.remove())")
            await pg.goto("http://localhost:8794/ios.html"); await pg.wait_for_timeout(3000)
            await pg.evaluate("window.showTrophyUnlocks = () => {}")
            # s1: welcome screen
            await shot("s1")
            # s2: name, size, open
            await shot("s2", tap="#w-name")
            await pg.fill("#w-name", "Heather"); await pg.evaluate("document.activeElement.blur()")
            await shot("s2", tap='[data-size="1"]')
            await pg.click('[data-size="1"]')
            await shot("s2", tap="#start")
            await pg.click("#start"); await pg.wait_for_timeout(800)
            # s3: tour
            await pg.evaluate(f"S.circle = {json.dumps(CIRCLE)}; save(); startTour()")
            await shot("s3", tap='[data-tour="next"]', wait=700)
            await pg.click('[data-tour="next"]')
            await shot("s3", wait=600)
            await pg.evaluate("endTour(false)"); await pg.wait_for_timeout(500); await clean()
            # s4: today's plan, play
            await pg.evaluate("window.scrollTo(0, 0)")
            await shot("s4")
            first = ".gcards .gcard .pill.play"
            await pg.evaluate(f"document.querySelector('{first}').scrollIntoView({{block:'center'}})")
            await shot("s4", tap=first)
            await pg.click(first); await pg.wait_for_timeout(600)
            await shot("s4", tap=".btn.block.play")
            # s5: in the game, then the flower grows
            await pg.click(".btn.block.play"); await pg.wait_for_timeout(900)
            await shot("s5")
            await pg.evaluate("const g = planFor(dayKey())[0]; const r = today(); ({ws:()=>r.ws.done=true, tiles:()=>r.tiles.done=true, vine:()=>r.vine.done=true, peek:()=>r.peek.done=true})[g](); save(); go('home')")
            await clean()
            await shot("s5", wait=700)
            # s6: Memory Lane with family memories
            await pg.evaluate("document.querySelector('.ml-card').scrollIntoView({block:'center'})")
            await shot("s6", tap=".ml-card .ml-go")
            await pg.evaluate("go('trivia', {fam: true})"); await pg.wait_for_timeout(600)
            right = await pg.evaluate("[...document.querySelectorAll('.tr-o')].findIndex(b => b.textContent.includes('At the lake'))")
            await shot("s6", tap=f".tr-o >> nth={right}")
            await pg.locator(".tr-o").nth(right).click()
            await shot("s6", wait=700)
            # s7: tabs
            await pg.evaluate("go('home')"); await clean()
            for t in ("garden", "progress", "family"):
                await shot("s7", tap=f'#nav [data-go="{t}"]', wait=400)
                await pg.click(f'#nav [data-go="{t}"]'); await pg.wait_for_timeout(500); await clean()
            await shot("s7")
            # s8: settings
            await shot("s8", tap='#nav [data-go="settings"]')
            await pg.click('#nav [data-go="settings"]'); await pg.wait_for_timeout(500)
            await pg.evaluate("document.querySelector('.sizes').scrollIntoView({block:'center'})")
            await shot("s8", tap='[data-size="2"]')
            await pg.evaluate("document.getElementById('replay-tour').scrollIntoView({block:'center'})")
            await shot("s8", tap="#replay-tour")
            json.dump(frames, open("/home/claude/video/frames.json", "w"), indent=1)
            print(len(frames), "frames; errors:", errs)
    finally: srv.terminate()
asyncio.run(main())
