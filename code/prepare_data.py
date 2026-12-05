# SI 649 Narrative Visualization Project, Team 3 (Pineapple Pie)
# Step 1 of 2: clean steam.csv and save the small tables our charts use.
#
# Data: Steam Store Games (Clean Dataset) by Nik Davis
# https://www.kaggle.com/datasets/nikdavis/steam-store-games
# Download steam.csv from Kaggle and put it in this folder (code/).
# Run:  python prepare_data.py   (then python make_charts.py)

from pathlib import Path
import json
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data"
OUT.mkdir(exist_ok=True)

df = pd.read_csv(HERE / "steam.csv")
print("rows, cols:", df.shape)  # (27075, 18)

# ---------- cleaning ----------
df["year"] = pd.to_datetime(df["release_date"]).dt.year
own = df["owners"].str.split("-", expand=True).astype(int)
df["own_lo"] = own[0]
df["own_mid"] = (own[0] + own[1]) / 2          # midpoint of the SteamSpy range
df["n_reviews"] = df["positive_ratings"] + df["negative_ratings"]
df["pct_pos"] = df["positive_ratings"] / df["n_reviews"]

YEARS = range(2006, 2019)                      # 2019 is a partial year, so we stop at 2018
GENRES = ["Indie", "Action", "Casual", "Adventure", "Strategy", "Simulation", "RPG"]
for g in GENRES:
    df[g] = df["genres"].str.split(";").apply(lambda lst, g=g: g in lst)

# ---------- Section 1: releases per year, split by a chosen genre ----------
rows = []
for g in GENRES:
    for y in YEARS:
        sub = df[df["year"] == y]
        tagged = int(sub[g].sum())
        rows.append({"genre": g, "year": y, "tagged": tagged,
                     "other": int(len(sub) - tagged), "total": int(len(sub))})
releases = pd.DataFrame(rows)
releases.to_json(OUT / "s1_releases.json", orient="records")
print(releases[releases.genre == "Indie"][["year", "total", "tagged"]].to_string(index=False))

# ---------- Section 2: owner brackets and concentration, by release year ----------
BRACKETS = [("0-20k", 0, 20000), ("20-50k", 20000, 50000), ("50-100k", 50000, 100000),
            ("100-200k", 100000, 200000), ("200-500k", 200000, 500000),
            ("500k-1M", 500000, 1000000), ("1M+", 1000000, 10**10)]


def bracket(lo):
    for name, a, b in BRACKETS:
        if a <= lo < b:
            return name


df["bracket"] = df["own_lo"].apply(bracket)
cohorts = [("All years", df)] + [(str(y), df[df["year"] == y]) for y in YEARS]

bracket_rows, share_rows = [], []
for label, sub in cohorts:
    counts = sub["bracket"].value_counts(normalize=True)
    for i, (name, _, _) in enumerate(BRACKETS):
        bracket_rows.append({"cohort": label, "bracket": name, "order": i,
                             "share": float(counts.get(name, 0.0)), "n": int(len(sub))})
    s = np.sort(sub["own_mid"].values)[::-1]
    n, total = len(s), s.sum()
    k1, k10 = max(1, int(n * 0.01)), max(1, int(n * 0.10))
    groups = [("Top 1%", s[:k1].sum() / total, k1 / n),
              ("Next 9%", s[k1:k10].sum() / total, (k10 - k1) / n),
              ("Bottom 90%", s[k10:].sum() / total, (n - k10) / n)]
    for gi, (gname, own_share, game_share) in enumerate(groups):
        share_rows.append({"cohort": label, "group": gname, "order": gi,
                           "measure": "Share of games", "value": float(game_share)})
        share_rows.append({"cohort": label, "group": gname, "order": gi,
                           "measure": "Share of owners", "value": float(own_share)})

pd.DataFrame(bracket_rows).to_json(OUT / "s2_brackets.json", orient="records")
shares = pd.DataFrame(share_rows)
shares.to_json(OUT / "s2_shares.json", orient="records")
print(shares[shares.measure == "Share of owners"].pivot(index="cohort", columns="group", values="value").round(3))

# check with the lower bound too (we report a range in the article)
s = np.sort(df["own_lo"].values)[::-1]
print("top 10% share, lower bound:", round(s[: int(len(s) * 0.1)].sum() / s.sum(), 3))

# ---------- Section 3: rating and review volume by release year ----------
# Ratings: mean share of positive reviews, for three minimum review cutoffs.
# Volume: median reviews per game, as a total and per year on sale (to reduce the age effect).
COLLECTED = pd.Timestamp("2019-05-01")          # the dataset stops here
df["years_on_sale"] = (COLLECTED - pd.to_datetime(df["release_date"])).dt.days / 365.25
df["reviews_per_year"] = df["n_reviews"] / df["years_on_sale"]

rating_rows, volume_rows = [], []
for y in YEARS:
    yr = df[df.year == y]
    for th in [10, 20, 50]:
        rating_rows.append({"year": y, "threshold": th,
                            "avg_pct_pos": float(yr.loc[yr.n_reviews >= th, "pct_pos"].mean()),
                            "n_rated": int((yr.n_reviews >= th).sum())})
    volume_rows.append({"year": y, "measure": "Total reviews", "value": float(yr["n_reviews"].median()),
                        "n_games": int(len(yr))})
    volume_rows.append({"year": y, "measure": "Reviews per year on sale",
                        "value": float(yr["reviews_per_year"].median()), "n_games": int(len(yr))})
ratings = pd.DataFrame(rating_rows)
volume = pd.DataFrame(volume_rows)
ratings.to_json(OUT / "s3_ratings.json", orient="records")
volume.to_json(OUT / "s3_volume.json", orient="records")
print(ratings.pivot(index="year", columns="threshold", values="avg_pct_pos").round(3))
print(volume.pivot(index="year", columns="measure", values="value").round(1))

rated = df[df["n_reviews"] >= 10]

# ---------- Explorer: every game with 10+ reviews (loaded by URL, not inlined) ----------
def short_owners(r):
    def f(v):
        v = int(v)
        return f"{v // 1_000_000}M" if v >= 1_000_000 else (f"{v // 1000}k" if v >= 1000 else str(v))
    lo, hi = r.split("-")
    return f"{f(lo)}-{f(hi)}"


rated = rated.assign(owners_lab=rated["owners"].map(short_owners))
games = rated[["name", "year", "n_reviews", "pct_pos", "price", "owners_lab"] + GENRES].copy()
games["pct_pos"] = games["pct_pos"].round(4)
for g in GENRES:
    games[g] = games[g].astype(int)
games.to_csv(OUT / "games_10plus.csv", index=False)   # CSV keeps the file small
# One baseline per price preset used in the explorer (10000 = any price), so the black tick
# always compares the box with games under the same price filter.
PRICE_PRESETS = [10000, 0, 4.99, 9.99, 19.99]
baseline = []
for p in PRICE_PRESETS:
    pool = rated[rated.price <= p]
    for g in GENRES:
        baseline.append({"k": f"{g}|{p:g}", "genre": g, "maxprice": p, "all_share": float(pool[g].mean())})
with open(OUT / "genre_baseline.json", "w") as f:
    json.dump(baseline, f)

gems = rated[(rated.n_reviews <= 100) & (rated.pct_pos >= 0.9)]
gem_list = pd.DataFrame({"name": gems["name"], "year": gems["year"].astype(int), "price": gems["price"].round(2),
                         "reviews": gems["n_reviews"].astype(int), "pct": (gems["pct_pos"] * 100).round(0).astype(int),
                         "owners": gems["owners_lab"],
                         "genres": gems["genres"].str.replace(";", ", ")})
gem_list.to_json(OUT / "gems_list.json", orient="records", force_ascii=False)
print("games with 10+ reviews:", len(rated), "| 10-100 reviews and 90%+ positive:", len(gems))
for g in GENRES:
    print(f"  {g:<11} gems {gems[g].mean():.0%}  vs all {rated[g].mean():.0%}")
in_range = rated[rated.n_reviews <= 100]
print("gems as share of games with 10-100 reviews:", round(len(gems) / len(in_range), 3))
print("gems under 10 GBP:", round((gems.price < 10).mean(), 3), "| median price", gems.price.median())

# extra numbers quoted in the article
print("share of games released 2014-2018:", round(df.year.between(2014, 2018).mean(), 3))
print("games in the lowest owner range:", int((df.own_lo == 0).sum()))
for col in ["own_lo", "own_mid"]:
    s_ = np.sort(df[col].values)[::-1]
    print(col, "top 1%:", round(s_[: int(len(s_) * .01)].sum() / s_.sum(), 3))
hi = own[1].values
s_ = np.sort(hi)[::-1]
print("high end: top 1%", round(s_[: int(len(s_) * .01)].sum() / s_.sum(), 3),
      "top 10%", round(s_[: int(len(s_) * .1)].sum() / s_.sum(), 3))
