# SI 649 Narrative Visualization Project, Team 3 (Pineapple Pie)
# Step 2 of 2: build the four Altair charts and save them as Vega-Lite JSON.
# The article (index.html) loads these JSON files with vega-embed.
# The page's own pixel-style buttons drive the chart parameters (genre, cohort, cutoff,
# measure, maxprice, search) through the Vega view API, so the params here have no bind.
# Run after prepare_data.py:  python make_charts.py

from pathlib import Path
import json
import altair as alt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CHARTS = ROOT / "charts"
CHARTS.mkdir(exist_ok=True)

# ---------- shared look (dark "arcade" theme; colors checked with a CVD/contrast validator) ----------
SURFACE = "#15122e"                      # chart panel background (set in the page CSS)
BLUE, ORANGE, PINK = "#2f9bf0", "#e07a12", "#ef5aa0"
RAMP = {"Bottom 90%": "#2b4f8f", "Next 9%": "#2f86d6", "Top 1%": "#8fd0fa"}   # one hue, dark -> light
SLATE = "#5b5689"                        # "everything else" / unselected
DOT_OFF = "#4a4675"
INK, INK_2, GRID, AXIS = "#ecebff", "#a6a1d0", "#262250", "#4a4675"
GOLD = "#ffd23f"
BODY_FONT, TITLE_FONT = "Chakra Petch, Trebuchet MS, sans-serif", "Pixelify Sans, Chakra Petch, monospace"
GENRES = ["Indie", "Action", "Casual", "Adventure", "Strategy", "Simulation", "RPG"]


def style(chart):
    return (chart.configure(font=BODY_FONT, background="transparent")
            .configure_view(stroke=None)
            .configure_axis(labelColor=INK_2, titleColor=INK_2, gridColor=GRID, domainColor=AXIS,
                            tickColor=AXIS, labelFontSize=12, titleFontSize=12, titleFontWeight="normal")
            .configure_legend(labelColor=INK, titleColor=INK_2, labelFontSize=13, titleFontSize=12,
                              titleFontWeight="normal", symbolType="square", symbolStrokeWidth=0)
            .configure_title(color=INK, font=TITLE_FONT, fontSize=18, fontWeight=600, anchor="start",
                             subtitleColor=INK_2, subtitleFont=BODY_FONT, subtitleFontSize=13, subtitlePadding=4)
            .configure_text(color=INK, font=BODY_FONT))


def save(chart, name):
    spec = style(chart).to_dict()
    (CHARTS / f"{name}.json").write_text(json.dumps(spec))
    print("saved", name)


def halo_text(chart, **kw):
    """Text with a background-colored outline underneath, so lines behind it don't cut through."""
    under = chart.mark_text(stroke=SURFACE, strokeWidth=9, strokeJoin="round", **kw)
    over = chart.mark_text(**kw)
    return under, over


# =====================================================================
# Section 1. The flood: games released per year, split by a chosen genre
# =====================================================================
releases = pd.read_json(DATA / "s1_releases.json")
genre_pick = alt.param(name="genre", value="Indie")      # set by the genre buttons in the page
step = alt.param(name="step", value=0)                   # set by the scroll steps in the page
legend_pick = alt.selection_point(fields=["group"], bind="legend", name="legendpick")
hover = alt.selection_point(name="hover1", fields=["year"], on="pointerover", nearest=True,
                            empty=False, clear="pointerout")

YEAR_SCALE = alt.Scale(domain=[2006, 2018], nice=False, zero=False)


def xq(field="year", title="Release year"):
    return alt.X(f"{field}:Q", title=title, scale=YEAR_SCALE, axis=alt.Axis(format="d", tickCount=7, grid=False))


x_year = xq()
base1 = alt.Chart(releases).transform_filter("datum.genre == genre")

areas = (base1.transform_fold(["tagged", "other"], as_=["key", "count"])
         .transform_calculate(group="datum.key == 'tagged' ? 'Tagged with this genre' : 'Everything else'",
                              order="datum.key == 'tagged' ? 0 : 1")
         .mark_area(line={"strokeWidth": 1.5, "color": SURFACE}, interpolate="monotone")
         .encode(x=x_year,
                 y=alt.Y("count:Q", stack="zero", title="Games released",
                         axis=alt.Axis(format=",d", tickCount=5)),
                 color=alt.Color("group:N", title=None,
                                 scale=alt.Scale(domain=["Tagged with this genre", "Everything else"],
                                                 range=[BLUE, SLATE]),
                                 legend=alt.Legend(orient="top", direction="horizontal")),
                 order="order:Q",
                 opacity=alt.condition(legend_pick, alt.value(0.95), alt.value(0.18)))
         .add_params(legend_pick))

# Direct labels inside the areas (the genre name follows the genre buttons)
lab_tag = base1.transform_filter("datum.year == 2016").transform_calculate(
    y="datum.tagged / 2", t="genre").mark_text(fontSize=14, fontWeight=700, color="white", align="center").encode(
    x=xq(), y=alt.Y("y:Q"), text="t:N")
lab_other = base1.transform_filter("datum.year == 2016").transform_calculate(
    y="datum.tagged + datum.other / 2", t="'Everything else'").mark_text(
    fontSize=12, fontWeight=600, color=INK, align="center").encode(x=xq(), y=alt.Y("y:Q"), text="t:N")

# Shading that follows the scroll steps (step 1 = before 2014, step 2 = 2014 on)
bands = alt.Chart(pd.DataFrame([{"x0": 2006, "x1": 2013.5, "s": 1}, {"x0": 2013.5, "x1": 2018, "s": 2}])) \
    .transform_filter("datum.s == step") \
    .mark_rect(color="#ffffff", opacity=0.06).encode(x=xq("x0"), x2="x1:Q")

policy = pd.DataFrame([{"year": 2012, "label": "Greenlight opens (2012)", "py": 150},
                       {"year": 2017, "label": "Steam Direct replaces it (2017)", "py": 60}])
policy_rules = alt.Chart(policy).mark_rule(strokeDash=[4, 3], color=INK_2).encode(x=xq())
pt_under, pt_over = halo_text(alt.Chart(policy).encode(x=xq(), y=alt.Y("py:Q", scale=None), text="label:N"),
                              align="right", dx=-5, baseline="middle", fontSize=12, color=INK_2)

callout_df = pd.DataFrame([{"year": 2013, "total": 418, "t": "2013: 418 games"},
                           {"year": 2018, "total": 8160, "t": "2018: 8,160 games"}])
co_under, co_over = halo_text(alt.Chart(callout_df).encode(x=xq(), y="total:Q", text="t:N"),
                              align="right", dx=-7, dy=-11, fontSize=13, fontWeight="bold", color=INK)
callout_dots = alt.Chart(callout_df).mark_point(filled=True, size=50, color=GOLD, opacity=1).encode(x=xq(), y="total:Q")

wide = base1.transform_calculate(share="datum.tagged / datum.total")
hover_band = wide.mark_rule(opacity=0, strokeWidth=44).encode(
    x=xq(),
    tooltip=[alt.Tooltip("year:Q", title="Year", format="d"),
             alt.Tooltip("total:Q", title="All games", format=","),
             alt.Tooltip("genre:N", title="Genre"),
             alt.Tooltip("tagged:Q", title="Tagged with genre", format=","),
             alt.Tooltip("share:Q", title="Genre share", format=".0%")]).add_params(hover)
hover_rule = wide.mark_rule(color=INK, strokeWidth=1).encode(x=xq()).transform_filter(hover)

s1 = (alt.layer(bands, areas, lab_tag, lab_other, policy_rules, pt_under, pt_over, hover_rule,
                callout_dots, co_under, co_over, hover_band)
      .add_params(genre_pick, step)
      .properties(width=600, height=360,
                  title=alt.Title("Games released on Steam per year, 2006 to 2018",
                                  subtitle="Hover a year for counts. Click the legend to highlight a group.")))
save(s1, "s1_flood")

# =====================================================================
# Section 2. The long tail: who gets the owners? (filter by release year)
# =====================================================================
brackets = pd.read_json(DATA / "s2_brackets.json")
shares = pd.read_json(DATA / "s2_shares.json")
cohort = alt.param(name="cohort", value="All years")     # set by the year buttons in the page

bars = alt.Chart(brackets).transform_filter("datum.cohort == cohort")
bracket_bars = bars.mark_bar(color=BLUE, cornerRadiusEnd=2, height=20).encode(
    y=alt.Y("bracket:N", sort=alt.EncodingSortField("order"), title="Estimated owners",
            axis=alt.Axis(grid=False, ticks=False, domain=False, labelColor=INK, labelFontSize=13)),
    x=alt.X("share:Q", title="Share of games", scale=alt.Scale(domain=[0, 1]),
            axis=alt.Axis(format="%", values=[0, .25, .5, .75, 1])),
    tooltip=[alt.Tooltip("bracket:N", title="Owner range"),
             alt.Tooltip("share:Q", title="Share of games", format=".1%"),
             alt.Tooltip("n:Q", title="Games in this cohort", format=",")])
bracket_labels = bars.mark_text(align="left", dx=5, fontSize=12, fontWeight=600).encode(
    y=alt.Y("bracket:N", sort=alt.EncodingSortField("order")), x="share:Q",
    text=alt.Text("share:Q", format=".0%"))
n_label = bars.transform_filter("datum.order == 0").transform_calculate(
    label="(cohort == 'All years' ? 'All years' : 'Released in ' + cohort) + ': ' + format(datum.n, ',') + ' games'"
).mark_text(align="right", x=320, y=-14, fontSize=13, fontWeight=700, color=GOLD).encode(text="label:N")
left = alt.layer(bracket_bars, bracket_labels, n_label).properties(
    width=320, height=250, title=alt.Title("Most games stay tiny", subtitle="Share of games in each owner range"))

sh = alt.Chart(shares).transform_filter("datum.cohort == cohort")
stack_color = alt.Color("group:N", title="Games ranked by owners",
                        scale=alt.Scale(domain=["Top 1%", "Next 9%", "Bottom 90%"],
                                        range=[RAMP["Top 1%"], RAMP["Next 9%"], RAMP["Bottom 90%"]]),
                        legend=alt.Legend(orient="right"))
stack = sh.mark_bar(width=78, stroke=SURFACE, strokeWidth=2).encode(
    x=alt.X("measure:N", title=None, sort=["Share of games", "Share of owners"],
            axis=alt.Axis(labelAngle=0, ticks=False, domain=False, labelColor=INK, labelFontSize=13)),
    y=alt.Y("value:Q", stack="normalize", title=None, axis=alt.Axis(format="%", values=[0, .25, .5, .75, 1])),
    color=stack_color, order=alt.Order("order:Q", sort="descending"),
    tooltip=[alt.Tooltip("group:N", title="Group of games"), alt.Tooltip("measure:N", title="Measure"),
             alt.Tooltip("value:Q", title="Share", format=".1%")])
stack_text = sh.transform_filter("datum.value >= 0.05").transform_stack(
    stack="value", groupby=["measure"], sort=[alt.SortField("order", order="descending")], as_=["v0", "v1"],
    offset="normalize").transform_calculate(mid="(datum.v0 + datum.v1) / 2").mark_text(
    fontSize=14, fontWeight="bold").encode(
    x=alt.X("measure:N", sort=["Share of games", "Share of owners"]), y=alt.Y("mid:Q"),
    text=alt.Text("value:Q", format=".0%"),
    color=alt.condition("datum.group == 'Top 1%'", alt.value(SURFACE), alt.value("white")))
right = alt.layer(stack, stack_text).properties(
    width=220, height=250, title=alt.Title("A few games get most owners",
                                           subtitle="Games ranked by estimated owners"))

s2 = alt.hconcat(left, right, spacing=56).add_params(cohort).resolve_scale(color="independent")
save(s2, "s2_longtail")

# =====================================================================
# Section 3. Fewer reviews, similar ratings (with two robustness controls)
# =====================================================================
ratings = pd.read_json(DATA / "s3_ratings.json")
volume = pd.read_json(DATA / "s3_volume.json")
cutoff = alt.param(name="cutoff", value=10)               # set by the cutoff buttons
measure = alt.param(name="measure", value="Total reviews")  # set by the count buttons
hover3 = alt.selection_point(name="hover3", fields=["year"], on="pointerover", nearest=True,
                             empty=False, clear="pointerout")
x3 = xq(title=None)
flood_rule = alt.Chart(pd.DataFrame([{"year": 2013.5}])).mark_rule(strokeDash=[4, 3], color=INK_2).encode(x=x3)


def line_panel(base, field, color, ytitle, scale, fmt, label_years, title, tip, add_hover):
    line = base.mark_line(color=color, strokeWidth=2.5, interpolate="monotone",
                          point=alt.OverlayMarkDef(size=40, filled=True, color=color, shape="square")) \
        .encode(x=x3, y=alt.Y(f"{field}:Q", title=ytitle, scale=scale,
                              axis=alt.Axis(format=fmt, tickCount=4,
                                            values=[10, 100, 1000] if fmt == "~s" else alt.Undefined)))
    pts = base.mark_rule(opacity=0, strokeWidth=40).encode(x=x3, tooltip=tip)
    if add_hover:
        pts = pts.add_params(hover3)
    rule = base.mark_rule(color=INK, opacity=0.6).encode(x=x3).transform_filter(hover3)
    hl = base.mark_point(size=110, filled=True, color=GOLD, shape="square", opacity=1).encode(
        x=x3, y=f"{field}:Q").transform_filter(hover3)
    lab_fmt = fmt if fmt != "~s" else ",.0f"
    labels = base.transform_filter(f"indexof([{label_years}], datum.year) >= 0")
    hover_lab = base.transform_filter(hover3)
    l_under, l_over = halo_text(labels.encode(x=x3, y=f"{field}:Q", text=alt.Text(f"{field}:Q", format=lab_fmt)),
                                dy=-14, fontSize=13, fontWeight="bold", color=INK)
    h_under, h_over = halo_text(hover_lab.encode(x=x3, y=f"{field}:Q", text=alt.Text(f"{field}:Q", format=lab_fmt)),
                                dy=-14, fontSize=13, fontWeight="bold", color=GOLD)
    return alt.layer(flood_rule, line, rule, hl, l_under, l_over, h_under, h_over, pts).properties(
        width=620, height=160, title=title)


r3 = alt.Chart(ratings).transform_filter("datum.threshold == cutoff")
top = line_panel(r3, "avg_pct_pos", BLUE, "% positive", alt.Scale(domain=[0.6, 0.85]), ".0%", "2006, 2014, 2018",
                 alt.Title("Ratings barely moved",
                           subtitle="Average share of positive reviews per game, games above the cutoff"),
                 [alt.Tooltip("year:Q", title="Release year", format="d"),
                  alt.Tooltip("avg_pct_pos:Q", title="Avg % positive", format=".1%"),
                  alt.Tooltip("threshold:Q", title="Minimum reviews"),
                  alt.Tooltip("n_rated:Q", title="Games counted", format=",")], True)
v3 = alt.Chart(volume).transform_filter("datum.measure == measure")
bottom = line_panel(v3, "value", ORANGE, "Reviews (log scale)", alt.Scale(type="log", domain=[10, 1500]), "~s",
                    "2013, 2018",
                    alt.Title("But each game gets far fewer reviews",
                              subtitle="Median reviews per game, all games, log scale. Newer games had less time to collect them."),
                    [alt.Tooltip("year:Q", title="Release year", format="d"),
                     alt.Tooltip("measure:N", title="Measure"),
                     alt.Tooltip("value:Q", title="Median", format=",.0f"),
                     alt.Tooltip("n_games:Q", title="Games released", format=",")], False)
ft_under, ft_over = halo_text(alt.Chart(pd.DataFrame([{"year": 2013.5, "t": "The flood begins"}])).encode(x=x3, text="t:N"),
                              align="left", dx=5, y=4, baseline="top", fontSize=12, color=INK_2)
top = alt.layer(top, ft_under, ft_over)
s3 = alt.vconcat(top, bottom, spacing=30).add_params(cutoff, measure)
save(s3, "s3_reviews")

# =====================================================================
# Explorer. Hidden gems: can games with few reviews still be well liked?
# =====================================================================
games = alt.Data(url="data/games_10plus.csv",
                 format=alt.DataFormat(type="csv", parse={"year": "number", "n_reviews": "number",
                                                          "pct_pos": "number", "price": "number",
                                                          **{g: "number" for g in GENRES}}))
maxprice = alt.param(name="maxprice", value=10000)       # set by the price buttons (10000 = any price)
search = alt.param(name="search", value="")              # set by the search box and the "roll a gem" button
brush = alt.selection_interval(name="brush", encodings=["x", "y"], value={"x": [10, 100], "y": [0.9, 1.0]})

sc = alt.Chart(games).transform_filter("datum.price <= maxprice")
x4 = alt.X("n_reviews:Q", title="Number of reviews (log scale)",
           scale=alt.Scale(type="log", domain=[9, 3000000], nice=False),
           axis=alt.Axis(format="~s", values=[10, 100, 1000, 10000, 100000, 1000000]))
y4 = alt.Y("pct_pos:Q", title="% positive reviews", scale=alt.Scale(domain=[0, 1.02], nice=False),
           axis=alt.Axis(format="%", values=[0, .2, .4, .6, .8, 1]))
tip4 = [alt.Tooltip("name:N", title="Game"), alt.Tooltip("year:Q", title="Released", format="d"),
        alt.Tooltip("price:Q", title="Price (£)", format=".2f"),
        alt.Tooltip("n_reviews:Q", title="Reviews", format=","),
        alt.Tooltip("pct_pos:Q", title="% positive", format=".0%"),
        alt.Tooltip("owners_lab:N", title="Est. owners")]
dots = sc.mark_circle(size=12).encode(
    x=x4, y=y4, tooltip=tip4,
    color=alt.condition(brush, alt.value(BLUE), alt.value(DOT_OFF)),
    opacity=alt.condition(brush, alt.value(0.7), alt.value(0.45))).add_params(brush)
# Plain substring match (no regex), so any typed character is safe
found = sc.transform_filter("search != '' && indexof(lower(datum.name), lower(search)) >= 0")
found_dots = found.mark_circle(size=120, color=PINK, stroke=SURFACE, strokeWidth=2, opacity=1).encode(
    x="n_reviews:Q", y="pct_pos:Q", tooltip=tip4)
found_top = found.transform_window(rank="row_number()", sort=[alt.SortField("n_reviews", order="descending")]) \
    .transform_filter("datum.rank <= 5")
fl_under, fl_over = halo_text(found_top.encode(x="n_reviews:Q", y="pct_pos:Q", text="name:N"),
                              align="left", dx=9, fontSize=12, fontWeight="bold", color=INK)
scatter = alt.layer(dots, found_dots, fl_under, fl_over).properties(
    width=440, height=360,
    title=alt.Title("Every game with 10+ reviews", subtitle="Drag a box to select games. Hover a dot to see its name."))

sel = sc.transform_filter(brush)
mix = (sel.transform_aggregate(n="count()", **{g: f"mean({g})" for g in GENRES})
       .transform_fold(GENRES, as_=["genre", "share"])
       .transform_calculate(k="datum.genre + '|' + maxprice")
       .transform_lookup(lookup="k",
                         from_=alt.LookupData(data=alt.Data(url="data/genre_baseline.json"), key="k",
                                              fields=["all_share"])))
y_gen = alt.Y("genre:N", sort=GENRES, title=None,
              axis=alt.Axis(ticks=False, domain=False, grid=False, labelColor=INK, labelFontSize=13))
mix_bars = mix.mark_bar(color=BLUE, cornerRadiusEnd=2, height=18).encode(
    y=y_gen, x=alt.X("share:Q", title="Share of selected games with this genre",
                     scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%", values=[0, .25, .5, .75, 1])),
    tooltip=[alt.Tooltip("genre:N", title="Genre"),
             alt.Tooltip("share:Q", title="Games in your box", format=".0%"),
             alt.Tooltip("all_share:Q", title="All 10+ review games (same price filter)", format=".0%")])
mix_ticks = mix.mark_tick(color=INK, thickness=3, size=28).encode(y=y_gen, x="all_share:Q")
mix_text = mix.mark_text(align="left", x=272, fontSize=13).encode(
    y=y_gen, text="lab:N").transform_calculate(
    lab="format(datum.share, '.0%') + ' vs ' + format(datum.all_share, '.0%')")
count_text = sel.transform_aggregate(n="count()").transform_calculate(
    t="format(datum.n, ',') + ' games in your box'").mark_text(
    align="left", x=0, y=-14, fontSize=14, fontWeight="bold", color=GOLD).encode(text="t:N")
genre_panel = alt.layer(mix_bars, mix_ticks, mix_text, count_text).properties(
    width=260, height=360,
    title=alt.Title("Genre mix of the selected games",
                    subtitle="White tick = all games with 10+ reviews. Labels: your box vs all"))

s4 = alt.hconcat(scatter, genre_panel, spacing=44).add_params(search, maxprice)
save(s4, "s4_explorer")
