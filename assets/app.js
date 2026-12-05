// More Games, Few Big Hits: page behaviour (title-screen skyline, HUD, achievements, chart controls)
{
  const $ = s => document.querySelector(s);
  const $$ = s => [...document.querySelectorAll(s)];
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const GENRES = ["Indie", "Action", "Casual", "Adventure", "Strategy", "Simulation", "RPG"];
  const YEARS = Array.from({ length: 13 }, (_, i) => 2006 + i);
  const views = {};
  window.__views = views;   // used by code/make_backup.py to script the demo
  const state = { genre: "Indie", cohort: "All years", cutoff: 10, measure: "Total reviews", maxprice: 10000, search: "", step: 0 };

  // ---------------- achievements ----------------
  const ACH = [
    { id: "genre", name: "Genre Hopper", desc: "Switched the genre in Level 1." },
    { id: "year", name: "Time Traveler", desc: "Looked at a single release year in Level 2." },
    { id: "skeptic", name: "Skeptic", desc: "Changed the cutoff or the count in Level 3." },
    { id: "brush", name: "Gem Hunter", desc: "Drew your own box in the explorer." },
    { id: "search", name: "Detective", desc: "Searched for a game by name." },
    { id: "roll", name: "Lucky Roll", desc: "Rolled a random hidden gem." }
  ];
  const got = new Set();
  function renderAch() {
    $("#ach-count").textContent = got.size;
    $("#ach-list").innerHTML = ACH.map(a =>
      `<li class="${got.has(a.id) ? "got" : ""}"><i class="ico"></i><div><b>${got.has(a.id) ? a.name : "Locked: " + a.name}</b>${a.desc}</div></li>`).join("");
  }
  function toast(a) {
    const t = document.createElement("div");
    t.className = "toast px";
    t.innerHTML = `<i class="ico"></i><div><small>Achievement unlocked</small><b>${a.name}</b><span>${a.desc}</span></div>`;
    $("#toasts").append(t);
    setTimeout(() => { t.classList.add("out"); setTimeout(() => t.remove(), 400); }, 3600);
  }
  function unlock(id) {
    if (got.has(id)) return;
    got.add(id);
    renderAch();
    toast(ACH.find(a => a.id === id));
    if (got.size === ACH.length) setTimeout(() => toast({ name: "100% complete", desc: "You tried every interaction. Nice run." }), 700);
  }
  renderAch();
  const achBtn = $("#ach-btn"), achPanel = $("#ach-panel");
  achBtn.addEventListener("click", () => {
    const open = achPanel.hidden;
    achPanel.hidden = !open;
    achBtn.setAttribute("aria-expanded", String(open));
  });
  document.addEventListener("click", e => {
    if (!achPanel.hidden && !achPanel.contains(e.target) && e.target !== achBtn && !achBtn.contains(e.target)) {
      achPanel.hidden = true; achBtn.setAttribute("aria-expanded", "false");
    }
  });

  // ---------------- title screen: stars + block skyline ----------------
  {
    const cols = ["#ffffff", "#8fd0fa", "#ffd23f", "#c9c5ea"];
    const pts = [];
    while (pts.length < 70) {
      const x = Math.random() * 100, y = Math.random() * 60;
      if (x < 60 && y > 5) continue;   // keep the area behind the title text clear
      pts.push(`${x.toFixed(1)}vw ${y.toFixed(1)}vh 0 ${Math.random() < .2 ? 1 : 0}px ${cols[Math.floor(Math.random() * cols.length)]}`);
    }
    $("#stars").style.boxShadow = pts.join(",");
  }
  fetch("data/s1_releases.json").then(r => r.json()).then(rows => {
    const indie = YEARS.map(y => rows.find(r => r.genre === "Indie" && r.year === y));
    const PER = 50;
    let maxRows = 0;
    const caps = { 2013: "418", 2018: "8,160" };
    const flags = { 2012: "Greenlight", 2017: "Steam Direct" };
    const html = indie.map((r, c) => {
      const nb = Math.round(r.tagged / PER), no = Math.round(r.other / PER);
      maxRows = Math.max(maxRows, Math.ceil((nb + no) / 5));
      let blocks = "";
      for (let i = 0; i < nb + no; i++) {
        blocks += `<i class="blk${i >= nb ? " o" : ""}" style="--d:${c * 70 + Math.floor(i / 5) * 16}ms"></i>`;
      }
      const f = flags[r.year];
      return `<div class="scol${f ? " flagged" : ""}${r.year === 2017 ? " right-flag" : ""}" title="${r.year}: ${r.total.toLocaleString("en-US")} games, ${r.tagged.toLocaleString("en-US")} tagged Indie">` +
        `<span class="sp"></span>${f ? `<span class="flag">${f}</span><span class="pole"></span>` : ""}<span class="cap">${caps[r.year] || ""}</span><div class="blocks">${blocks}</div></div>`;
    }).join("");
    const sky = $("#skyline");
    sky.style.setProperty("--rows", maxRows);
    sky.innerHTML = html;
    $("#sky-years").innerHTML = YEARS.map(y => `<span>'${String(y).slice(2)}</span>`).join("");
    if (!reduceMotion) requestAnimationFrame(() => $("#sky-wrap").classList.add("go"));
  }).catch(err => console.error("skyline", err));

  // ---------------- reveal headers + count-up numbers ----------------
  const io = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (!e.isIntersecting) return;
      const el = e.target;
      io.unobserve(el);
      if (el.classList.contains("reveal")) { el.classList.add("in"); return; }
      const to = +el.dataset.to, suf = el.dataset.suffix || "";
      if (reduceMotion) return;
      const t0 = performance.now(), dur = 1100;
      const tick = now => {
        const k = Math.min(1, (now - t0) / dur), v = Math.round(to * (1 - Math.pow(1 - k, 3)));
        el.textContent = v.toLocaleString("en-US") + suf;
        if (k < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
  }, { threshold: .6 });
  $$(".cnt").forEach(el => io.observe(el));
  let toReveal = $$(".reveal");

  // ---------------- HUD: progress bar + current level ----------------
  const hud = $("#hud"), xp = $("#xp"), xpLabel = $("#xp-label");
  const levels = $$("[data-lv]");
  let ticking = false;
  function onScroll() {
    ticking = false;
    const y = scrollY, max = document.documentElement.scrollHeight - innerHeight;
    hud.classList.toggle("on", y > innerHeight * .6);
    const pct = Math.max(0, Math.min(100, Math.round(y / max * 100)));
    xp.style.width = pct + "%";
    xpLabel.textContent = pct + "%";
    let cur = levels[0];
    for (const s of levels) if (s.getBoundingClientRect().top < innerHeight * .4) cur = s;
    toReveal = toReveal.filter(el => {
      if (el.getBoundingClientRect().top < innerHeight * .92) { el.classList.add("in"); return false; }
      return true;
    });
    $("#hud-lv").textContent = cur.dataset.lv;
    $("#hud-name").textContent = cur.dataset.name;
  }
  addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  onScroll();

  // ---------------- charts ----------------
  const opts = { actions: false, renderer: "canvas", tooltip: { theme: "dark" } };
  async function embed(id, file) {
    try {
      const spec = await (await fetch(file)).json();
      const res = await vegaEmbed("#" + id, spec, opts);
      views[id] = res.view;
      return res.view;
    } catch (e) {
      $("#" + id).innerHTML = '<p class="chart-error">This chart could not load. If you opened the file directly, run a local server (python -m http.server) and open http://localhost:8000.</p>';
      console.error(id, e);
    }
  }
  function setSig(id, name, val) {
    const v = views[id];
    if (v) v.signal(name, val).runAsync().catch(err => console.error(id, name, err));
  }
  function press(group, btn) {
    group.querySelectorAll("button[data-v]").forEach(b => b.setAttribute("aria-pressed", String(b === btn)));
  }
  function fontsReady() {
    const want = ['600 18px "Pixelify Sans"', '13px "Chakra Petch"', '700 13px "Chakra Petch"'];
    const timeout = new Promise(r => setTimeout(r, 2500));
    return Promise.race([Promise.all(want.map(f => document.fonts.load(f))), timeout]).catch(() => {});
  }

  // Level 1: genre buttons
  const gWrap = $("#genre-btns");
  gWrap.insertAdjacentHTML("beforeend", GENRES.map(g =>
    `<button class="pb small" type="button" data-v="${g}" aria-pressed="${g === "Indie"}">${g}</button>`).join(""));
  gWrap.addEventListener("click", e => {
    const b = e.target.closest("button[data-v]"); if (!b) return;
    press(gWrap, b); state.genre = b.dataset.v; setSig("s1", "genre", state.genre);
    if (state.genre !== "Indie") unlock("genre");
  });

  // Level 1: scroll steps drive the shaded band in the chart
  const steps = $$("#steps1 .step");
  function setStep(n) {
    steps.forEach(s => s.classList.toggle("is-active", +s.dataset.step === n));
    state.step = n === 3 ? 0 : n;
    setSig("s1", "step", state.step);
  }
  const stepIO = new IntersectionObserver(entries => {
    entries.forEach(e => { if (e.isIntersecting) setStep(+e.target.dataset.step); });
  }, { rootMargin: "-45% 0px -45% 0px" });
  steps.forEach(s => stepIO.observe(s));

  // Level 2: year buttons + play
  const yWrap = $("#year-btns");
  yWrap.innerHTML = ["All years", ...YEARS.map(String)].map(v =>
    `<button class="pb small" type="button" data-v="${v}" aria-pressed="${v === "All years"}">${v === "All years" ? "All" : v}</button>`).join("");
  function setCohort(v) {
    state.cohort = v;
    press(yWrap, yWrap.querySelector(`button[data-v="${v}"]`));
    setSig("s2", "cohort", v);
  }
  const playBtn = $("#play-years");
  let timer = null;
  function stopPlay() {
    clearInterval(timer); timer = null;
    playBtn.innerHTML = '<span class="ico play"></span>Play 2006&ndash;2018';
  }
  yWrap.addEventListener("click", e => {
    const b = e.target.closest("button[data-v]"); if (!b) return;
    stopPlay(); setCohort(b.dataset.v);
    if (b.dataset.v !== "All years") unlock("year");
  });
  playBtn.addEventListener("click", () => {
    if (timer) { stopPlay(); return; }
    unlock("year");
    let i = 0;
    setCohort(String(YEARS[0]));
    playBtn.innerHTML = '<span class="ico stop"></span>Stop';
    timer = setInterval(() => {
      i += 1;
      if (i >= YEARS.length) { stopPlay(); return; }
      setCohort(String(YEARS[i]));
    }, 1100);
  });

  // Level 3: cutoff + count
  const cWrap = $("#cutoff-btns"), mWrap = $("#measure-btns");
  cWrap.addEventListener("click", e => {
    const b = e.target.closest("button[data-v]"); if (!b) return;
    press(cWrap, b); state.cutoff = +b.dataset.v; setSig("s3", "cutoff", state.cutoff);
    if (state.cutoff !== 10) unlock("skeptic");
  });
  mWrap.addEventListener("click", e => {
    const b = e.target.closest("button[data-v]"); if (!b) return;
    press(mWrap, b); state.measure = b.dataset.v; setSig("s3", "measure", state.measure);
    if (state.measure !== "Total reviews") unlock("skeptic");
  });

  // Bonus level: price, search, reset, roll a gem
  const pWrap = $("#price-btns");
  pWrap.addEventListener("click", e => {
    const b = e.target.closest("button[data-v]"); if (!b) return;
    press(pWrap, b); state.maxprice = +b.dataset.v; setSig("s4", "maxprice", state.maxprice);
  });
  const sIn = $("#search-in");
  let sTimer = null;
  sIn.addEventListener("input", () => {
    clearTimeout(sTimer);
    sTimer = setTimeout(() => {
      state.search = sIn.value.trim();
      setSig("s4", "search", state.search);
      if (state.search.length >= 2) unlock("search");
    }, 180);
  });
  $("#search-clear").addEventListener("click", () => {
    sIn.value = ""; state.search = ""; setSig("s4", "search", "");
    $("#loot").classList.remove("show");
  });

  let brushArmed = false;
  async function loadExplorer() {
    brushArmed = false;
    const v = await embed("s4", "charts/s4_explorer.json");
    if (!v) return;
    if (state.maxprice !== 10000) setSig("s4", "maxprice", state.maxprice);
    if (state.search) setSig("s4", "search", state.search);
    try {
      v.addSignalListener("brush", (name, val) => {
        if (brushArmed && val && Object.keys(val).length) unlock("brush");
      });
    } catch (err) { console.error("brush listener", err); }
    setTimeout(() => { brushArmed = true; }, 800);
  }
  $("#reset4").addEventListener("click", () => {
    if (views.s4) { views.s4.finalize(); views.s4 = null; }
    $("#s4").innerHTML = '<p class="loading">Loading 20,511 games&hellip;</p>';
    loadExplorer();
  });

  // pixel gem icon for the loot card
  {
    const map = ["...XXXXX...", "..XWWPPPX..", ".XWWPPPPPX.", "XXXXXXXXXXX", "XPPWPPPPDPX", ".XPPWPPPDX.",
                 "..XPPWPDX..", "...XPPDX...", "....XPX....", ".....X.....", "..........."];
    const pal = { X: "#0a0819", W: "#ffffff", P: "#ef5aa0", D: "#a8306d" };
    const ctx = $("#gem-ico").getContext("2d");
    map.forEach((row, y) => [...row].forEach((ch, x) => { if (pal[ch]) { ctx.fillStyle = pal[ch]; ctx.fillRect(x, y, 1, 1); } }));
  }
  let gemList = null;
  async function roll() {
    try {
      if (!gemList) gemList = await (await fetch("data/gems_list.json")).json();
    } catch (err) { console.error("gems", err); return; }
    const pool = gemList.filter(g => g.price <= state.maxprice);
    if (!pool.length) return;
    const g = pool[Math.floor(Math.random() * pool.length)];
    sIn.value = g.name; state.search = g.name; setSig("s4", "search", g.name);
    $("#loot-name").textContent = g.name;
    const price = g.price === 0 ? "Free" : "£" + g.price.toFixed(2);
    $("#loot-meta").innerHTML =
      `Released <b>${esc(g.year)}</b> &middot; <b>${esc(price)}</b> &middot; <b>${esc(g.reviews)}</b> reviews, <b>${esc(g.pct)}%</b> positive &middot; ${esc(g.owners)} owners<br>${esc(g.genres)}`;
    const loot = $("#loot");
    loot.classList.remove("show"); void loot.offsetWidth; loot.classList.add("show");
    unlock("roll");
  }
  $("#roll").addEventListener("click", roll);
  $("#loot-again").addEventListener("click", roll);

  // ---------------- start ----------------
  (async () => {
    await fontsReady();
    await Promise.all([
      embed("s1", "charts/s1_flood.json").then(() => { if (state.step) setSig("s1", "step", state.step); }),
      embed("s2", "charts/s2_longtail.json"),
      embed("s3", "charts/s3_reviews.json"),
      loadExplorer()
    ]);
  })();
}
