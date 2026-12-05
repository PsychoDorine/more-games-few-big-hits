# More Games, Few Big Hits
SI 649 Narrative Visualization Project · Team 3 (Pineapple Pie)
Qianwei (Joyce) Tao, Jiani (Jennie) Zhang, Yinuo (Dorine) Liu

A data journalism article about how crowded the Steam store got (2006 to 2018) and where game ownership went. The page is styled like a retro PC game: a title screen built from falling pixel blocks (one block = 50 games released that year), four "levels", a progress bar, achievements for trying each interaction, and a "roll a random hidden gem" button.

## Files
- `index.html` the article
- `assets/style.css`, `assets/app.js` page design and behaviour (title-screen skyline, HUD, achievements, the pixel buttons that drive the charts)
- `fonts/` Pixelify Sans, Press Start 2P, Chakra Petch (SIL Open Font License), bundled so nothing loads from a font CDN
- `lib/` Vega, Vega-Lite and vega-embed (BSD-3 licenses included), so the page works without a CDN
- `charts/` four Vega-Lite specs made by Altair
- `data/` small tables made from steam.csv (the raw file is not in the repo)
- `code/prepare_data.py` cleans steam.csv and writes `data/`
- `code/make_charts.py` builds the Altair charts and writes `charts/`
- `code/make_backup.py` (optional) writes presentation backups to `backup/`: screenshots of every chart and a scripted demo video
- `backup/` the latest screenshots and `demo_walkthrough.mp4`

## How the controls work
The charts keep their parameters (`genre`, `step`, `cohort`, `cutoff`, `measure`, `maxprice`, `search`) inside the Vega-Lite specs, but they have no built-in widgets. The page's own buttons set them through the Vega view API (`view.signal(name, value)`), which is what lets them look like game buttons. The scroll steps in Level 1 set `step`, and the "Play 2006–2018" button steps `cohort` through the years.

## Rebuild
1. Download `steam.csv` from https://www.kaggle.com/datasets/nikdavis/steam-store-games and put it in `code/`.
2. `pip install -r code/requirements.txt` (pandas, numpy, Altair 5.4+ or 6)
3. `cd code && python prepare_data.py && python make_charts.py`

## View locally
`python -m http.server 8000` in this folder, then open http://localhost:8000.
Opening index.html by double click will not load the charts, because the browser blocks file reads.

## Publish on GitHub Pages
Push this folder to a public repo. Settings > Pages > Deploy from branch > main / root. Then open the site in a private (incognito) window to check it works without being logged in.
