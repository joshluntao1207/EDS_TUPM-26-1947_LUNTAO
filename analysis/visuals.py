"""Static graphs (PNG) and Plotly animations (HTML) built from the cleaned, filtered data."""
from pathlib import Path

import numpy as np

BASE = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE / "outputs" / "static"
ANIM_DIR = BASE / "outputs" / "animations"
COLORS = ["#e8590c", "#1b6ec2"]
APP = "Application"


def _month(df):
    return df["Flight Date"].dt.to_period("M").astype(str)


def _r(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or np.std(x) == 0 or np.std(y) == 0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def _save(fig, plt, name):
    fig.tight_layout()
    fig.savefig(STATIC_DIR / name, dpi=150)
    plt.close(fig)


def static_graphs(df, groups, acc, wind):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    data = {g: df.loc[df[APP] == g, acc].to_numpy() for g in groups}
    allv = df[acc].to_numpy()
    out = []

    # 1. Histogram: distribution of reported GPS accuracy
    fig, ax = plt.subplots(figsize=(7, 4.2))
    bins = np.histogram_bin_edges(allv, bins=20)
    for g, c in zip(groups, COLORS):
        ax.hist(data[g], bins=bins, alpha=0.75, color=c, label=f"{g} (n={len(data[g])})")
    ax.set(title="Distribution of reported GPS accuracy", xlabel="Reported GPS accuracy (m)",
           ylabel="Number of flights")
    ax.legend()
    _save(fig, plt, "hist_gps_accuracy.png")
    out.append({"file": "hist_gps_accuracy.png", "title": "Histogram of reported GPS accuracy",
                "question": "How is reported GPS accuracy distributed, and do the applications overlap?",
                "finding": f"Across {len(allv)} flights the median is {np.median(allv):.2f} m and the mean "
                           f"{np.mean(allv):.2f} m. Ranges: " +
                           "; ".join(f"{g} {data[g].min():.1f} to {data[g].max():.1f} m" for g in groups) + "."})

    # 2. Boxplot: group comparison
    fig, ax = plt.subplots(figsize=(6, 4.2))
    bp = ax.boxplot([data[g] for g in groups], patch_artist=True)
    for patch, c in zip(bp["boxes"], COLORS):
        patch.set(facecolor=c, alpha=0.7)
    ax.set_xticklabels([f"{g}\n(n={len(data[g])})" for g in groups])
    ax.set(title="Reported GPS accuracy by application", ylabel="Reported GPS accuracy (m)")
    _save(fig, plt, "box_by_application.png")
    med = {g: float(np.median(data[g])) for g in groups}
    iqr = {g: float(np.subtract(*np.percentile(data[g], [75, 25]))) for g in groups}
    out.append({"file": "box_by_application.png", "title": "Boxplot by application",
                "question": "How do the two approved groups differ in level and spread?",
                "finding": "Medians: " + "; ".join(f"{g} {med[g]:.2f} m" for g in groups) +
                           ". IQR: " + "; ".join(f"{g} {iqr[g]:.2f} m" for g in groups) + "."})

    # 3. Scatter: wind speed vs reported accuracy
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for g, c in zip(groups, COLORS):
        s = df[df[APP] == g]
        ax.scatter(s[wind], s[acc], s=14, color=c, alpha=0.75, label=g)
    ax.set(title="Wind speed vs reported GPS accuracy", xlabel="Wind speed (m/s)",
           ylabel="Reported GPS accuracy (m)")
    ax.legend()
    _save(fig, plt, "scatter_wind_accuracy.png")
    r_all = _r(df[wind], df[acc])
    r_g = {g: _r(df.loc[df[APP] == g, wind], df.loc[df[APP] == g, acc]) for g in groups}
    fmt = lambda v: "undefined" if v is None else f"{v:.3f}"
    out.append({"file": "scatter_wind_accuracy.png", "title": "Wind speed vs reported GPS accuracy",
                "question": "Is wind speed associated with reported GPS accuracy, overall and within each group?",
                "finding": f"Pooled Pearson r = {fmt(r_all)}; within groups: " +
                           "; ".join(f"{g} r = {fmt(r_g[g])}" for g in groups) +
                           ". This is association only, and pooling two groups can inflate r."})
    return out


def animations(df, groups, acc, wind):
    import plotly.graph_objects as go

    ANIM_DIR.mkdir(parents=True, exist_ok=True)
    df = df.assign(month=_month(df))
    months = sorted(df["month"].unique())
    xr = [0, float(df[wind].max()) * 1.05]
    yr = [0, float(df[acc].max()) * 1.1]
    play = dict(frame=dict(duration=900, redraw=True), fromcurrent=True, transition=dict(duration=0))
    pause = dict(frame=dict(duration=0, redraw=False), mode="immediate", transition=dict(duration=0))
    menu = [dict(type="buttons", direction="left", x=1.0, xanchor="right", y=1.12, yanchor="bottom",
                 buttons=[dict(label="Play", method="animate", args=[None, play]),
                          dict(label="Pause", method="animate", args=[[None], pause])])]

    def slider(prefix):
        return [dict(currentvalue=dict(prefix=prefix), steps=[
            dict(method="animate", label=m, args=[[m], dict(mode="immediate",
                 frame=dict(duration=0, redraw=True), transition=dict(duration=0))]) for m in months])]

    out = []

    # Animation 1: cumulative flights revealed month by month (scatter)
    def sc(sub):
        return [go.Scatter(x=sub.loc[sub[APP] == g, wind], y=sub.loc[sub[APP] == g, acc], mode="markers",
                           name=g, marker=dict(color=c, size=7)) for g, c in zip(groups, COLORS)]
    fig = go.Figure(data=sc(df[df["month"] <= months[0]]),
                    frames=[go.Frame(name=m, data=sc(df[df["month"] <= m])) for m in months])
    fig.update_layout(title="Cumulative flights revealed by month", updatemenus=menu, sliders=slider("Flights up to: "),
                      xaxis=dict(title="Wind speed (m/s)", range=xr), yaxis=dict(title="Reported GPS accuracy (m)", range=yr),
                      margin=dict(b=110, t=90), height=560)
    fig.write_html(ANIM_DIR / "cumulative_scatter.html", include_plotlyjs=True, auto_play=False)
    out.append({"file": "cumulative_scatter.html", "title": "Animation 1: cumulative flights by month",
                "meaning": "Frame variable: calendar month of Flight Date (chronological). Each frame shows all flights "
                           f"up to that month, from {months[0]} to {months[-1]}. Axes are fixed across frames.",
                "finding": "Watch whether the two applications stay in separate clouds as flights accumulate."})

    # Animation 2: distribution of reported accuracy per application, month by month (box)
    def bx(sub):
        return [go.Box(y=sub.loc[sub[APP] == g, acc], name=g, marker_color=c, boxpoints="all", jitter=0.4)
                for g, c in zip(groups, COLORS)]
    fig = go.Figure(data=bx(df[df["month"] == months[0]]),
                    frames=[go.Frame(name=m, data=bx(df[df["month"] == m])) for m in months])
    fig.update_layout(title="Reported GPS accuracy per application, one month per frame", updatemenus=menu,
                      sliders=slider("Month: "), yaxis=dict(title="Reported GPS accuracy (m)", range=yr), margin=dict(b=110, t=90), height=560)
    fig.write_html(ANIM_DIR / "monthly_boxes.html", include_plotlyjs=True, auto_play=False)
    counts = df.groupby("month").size()
    out.append({"file": "monthly_boxes.html", "title": "Animation 2: monthly distributions by application",
                "meaning": "Frame variable: calendar month of Flight Date. Each frame shows only the flights of that "
                           f"month ({int(counts.min())} to {int(counts.max())} flights per frame). An empty box means "
                           "that application had no flights that month. The y-axis is fixed.",
                "finding": "Compare whether each application's level and spread stay similar from month to month."})
    return out


def make_all(df, groups, acc, wind):
    return {"static": static_graphs(df, groups, acc, wind), "animations": animations(df, groups, acc, wind)}
