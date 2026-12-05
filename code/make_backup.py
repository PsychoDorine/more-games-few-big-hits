# SI 649 Narrative Visualization Project, Team 3 (Pineapple Pie)
# Optional: make the presentation backups (screenshots + a short demo video) in backup/.
# Needs: pip install playwright && playwright install chromium   (ffmpeg for the .mp4)
# Run from anywhere:  python make_backup.py
import asyncio, functools, http.server, os, shutil, subprocess, threading
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "backup"
OUT.mkdir(exist_ok=True)
PORT = 8790


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    handler = functools.partial(Quiet, directory=str(ROOT))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


# Pixel position (inside the explorer canvas) of a data point, using the chart's own scales.
TO_PX = """([xv, yv]) => {
  const v = window.__views && window.__views.s4; if (!v) return null;
  const find = (node, name) => {
    if (!node) return null;
    if (node.marktype === 'group' && node.name === name) return node;
    for (const it of (node.items || [])) { const r = find(it, name); if (r) return r; }
    return null;
  };
  const g = find(v.scenegraph().root, 'concat_0_group');
  const gi = g && g.items && g.items[0];
  const [ox, oy] = v.origin();
  return [ox + (gi ? gi.x : 0) + v.scale('concat_0_x')(xv), oy + (gi ? gi.y : 0) + v.scale('concat_0_y')(yv)];
}"""


async def drag_box(pg, x0, x1, y0, y1):
    """Draw a new box in the explorer from (x0, y1) to (x1, y0) in data units."""
    c = await pg.query_selector("#s4 canvas")
    bx = await c.bounding_box()
    a = await pg.evaluate(TO_PX, [x0, y1])
    z = await pg.evaluate(TO_PX, [x1, y0])
    await pg.mouse.move(bx["x"] + a[0], bx["y"] + a[1])
    await pg.mouse.down()
    await pg.mouse.move(bx["x"] + z[0], bx["y"] + z[1], steps=12)
    await pg.mouse.up()


async def smooth_to(pg, selector, offset=-90, ms=1600):
    y = await pg.evaluate(f"document.querySelector('{selector}').getBoundingClientRect().top + scrollY + ({offset})")
    start = await pg.evaluate("scrollY")
    steps = max(1, ms // 40)
    for i in range(1, steps + 1):
        t = i / steps
        e = t * t * (3 - 2 * t)
        await pg.evaluate(f"scrollTo(0, {start + (y - start) * e})")
        await pg.wait_for_timeout(40)


async def screenshots(b):
    pg = await b.new_page(viewport={"width": 1280, "height": 860}, device_scale_factor=2)
    await pg.goto(f"http://127.0.0.1:{PORT}/index.html")
    await pg.add_style_tag(content=".toasts, .hud { display: none !important; }")   # keep the stills clean
    await pg.wait_for_timeout(3500)
    await pg.screenshot(path=OUT / "0_header.png")

    async def grab(sel, name, wait=900):
        el = await pg.query_selector(sel)
        await el.scroll_into_view_if_needed()
        await pg.evaluate("scrollBy(0, -80)")
        await pg.wait_for_timeout(wait)
        await el.screenshot(path=OUT / name)

    st = await pg.query_selector('.step[data-step="2"]')
    await st.scroll_into_view_if_needed()
    await pg.wait_for_timeout(900)
    await grab("#fig1", "1_flood.png")
    await grab("#fig2", "2_longtail_all.png")
    await pg.click('#year-btns button[data-v="2017"]')
    await grab("#fig2", "2_longtail_2017.png")
    await pg.click('#cutoff-btns button[data-v="20"]')
    await pg.click('#cutoff-btns button[data-v="10"]')
    await grab("#fig3", "3_reviews.png")
    await grab("#fig4", "4_explorer_gems.png", wait=1500)
    await drag_box(pg, 10000, 2500000, 0.6, 0.99)
    await grab("#fig4", "4_explorer_hits.png")
    await pg.close()


async def video(b):
    vdir = OUT / "_video_tmp"
    shutil.rmtree(vdir, ignore_errors=True)
    ctx = await b.new_context(viewport={"width": 1280, "height": 800}, record_video_dir=str(vdir),
                              record_video_size={"width": 1280, "height": 800})
    pg = await ctx.new_page()
    await pg.goto(f"http://127.0.0.1:{PORT}/index.html")
    await pg.wait_for_timeout(3800)                       # title screen, blocks fall in
    await smooth_to(pg, "#intro", -20, 1800)
    await pg.wait_for_timeout(2200)                       # stat counters
    for n in (1, 2, 3):                                   # scrollytelling steps
        await smooth_to(pg, f'.step[data-step="{n}"]', -300, 1400)
        await pg.wait_for_timeout(1600)
    for g in ("Casual", "Strategy", "Indie"):
        await pg.click(f'#genre-btns button[data-v="{g}"]')
        await pg.wait_for_timeout(1500)
    await smooth_to(pg, "#fig2", -80, 1800)
    await pg.click('#year-btns button[data-v="2017"]')
    await pg.wait_for_timeout(1800)
    await pg.click("#play-years")
    await pg.wait_for_timeout(6200)
    await pg.click('#year-btns button[data-v="All years"]')
    await pg.wait_for_timeout(1200)
    await smooth_to(pg, "#fig3", -80, 1800)
    await pg.click('#cutoff-btns button[data-v="50"]')
    await pg.wait_for_timeout(1400)
    await pg.click('#measure-btns button[data-v="Reviews per year on sale"]')
    await pg.wait_for_timeout(1400)
    c = await pg.query_selector("#s3 canvas")
    bx = await c.bounding_box()
    for k in range(0, 21):
        await pg.mouse.move(bx["x"] + bx["width"] * (0.2 + 0.03 * k), bx["y"] + bx["height"] * 0.3)
        await pg.wait_for_timeout(90)
    await smooth_to(pg, "#fig4", -70, 1800)
    await pg.wait_for_timeout(1200)
    await pg.type("#search-in", "Stardew", delay=120)
    await pg.wait_for_timeout(1800)
    await pg.click("#search-clear")
    await pg.click('#price-btns button[data-v="4.99"]')
    await pg.wait_for_timeout(1000)
    await pg.click("#roll")
    await pg.wait_for_timeout(2400)
    await pg.click("#loot-again")
    await pg.wait_for_timeout(2200)
    await drag_box(pg, 10000, 2500000, 0.6, 0.99)
    await pg.wait_for_timeout(2600)
    await pg.click("#ach-btn")
    await pg.wait_for_timeout(2000)
    await pg.click("#ach-btn")
    await smooth_to(pg, "#tips", -20, 2000)
    await pg.wait_for_timeout(2500)
    await smooth_to(pg, "#credits", -20, 1800)
    await pg.wait_for_timeout(1800)
    await ctx.close()
    webm = next(vdir.glob("*.webm"))
    mp4 = OUT / "demo_walkthrough.mp4"
    if shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(webm), "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)], check=True)
    else:
        shutil.copy(webm, OUT / "demo_walkthrough.webm")
    shutil.rmtree(vdir, ignore_errors=True)


async def main():
    httpd = serve()
    async with async_playwright() as p:
        # CHROME_PATH lets you point at an installed Chrome instead of Playwright's own browser
        b = await p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        await screenshots(b)
        await video(b)
        await b.close()
    httpd.shutdown()
    print("backups written to", OUT)


if __name__ == "__main__":
    asyncio.run(main())
