from pathlib import Path


def edit(path, pairs, append=None):
    p = Path(path)
    s = p.read_text(encoding="utf-8")
    for old, new in pairs:
        assert old in s, f"Could not find text to replace in {path}:\n{old[:60]}"
        s = s.replace(old, new, 1)
    if append:
        s += append
    p.write_text(s, encoding="utf-8")
    print("updated", path)


edit("analysis/pipeline.py", [
    ('''    corr = {"x": WIND, "y": ACC, "method": "Pearson", "n": len(df), "r": pearson(df[WIND], df[ACC])}
    return {"stats": stats, "groups": groups, "correlation": corr}''',
     '''    corr = {"x": WIND, "y": ACC, "method": "Pearson", "n": len(df), "r": pearson(df[WIND], df[ACC])}
    group_corr = {}
    for g in GROUPS:  # within-group r: pooled r can be inflated by the group split
        sub = df[df["Application"] == g]
        try:
            group_corr[g] = {"n": len(sub), "r": pearson(sub[WIND], sub[ACC])}
        except PipelineError as exc:
            group_corr[g] = {"n": len(sub), "r": None, "note": str(exc)}
    keep = df.loc[~df[f"{ALT} outlier"], ALT]  # sensitivity check: altitude without flagged outliers
    alt_wo = describe(keep) if len(keep) >= 3 else None
    return {"stats": stats, "groups": groups, "correlation": corr,
            "group_correlation": group_corr, "altitude_without_outliers": alt_wo}'''),
    ('''    results = analyze(df)
    CLEAN_FILE''',
     '''    results = analyze(df)
    try:
        from analysis import visuals
        figures = visuals.make_all(df, GROUPS, ACC, WIND)
    except ImportError as exc:
        raise PipelineError("matplotlib and plotly are required. Run: pip install -r requirements.txt") from exc
    CLEAN_FILE'''),
    ('"ddof": DDOF, "preview"', '"ddof": DDOF, "figures": figures, "preview"'),
])

edit("templates/dashboard.html", [
    ('''  <h2>Group comparison''',
     '''  <p>Pearson r within each group (association only): {% for g, d in s.group_correlation.items() %}{{ g }} {{ '%.3f'|format(d.r) if d.r is not none else 'undefined' }} (n = {{ d.n }}){% if not loop.last %}; {% endif %}{% endfor %}.</p>
  {% if s.altitude_without_outliers %}<p>Altitude without the flagged outlier(s): mean {{ '%.1f'|format(s.altitude_without_outliers.mean) }} m, median {{ '%.1f'|format(s.altitude_without_outliers.median) }} m, std {{ '%.1f'|format(s.altitude_without_outliers.std) }} m (n = {{ s.altitude_without_outliers.count }}).</p>{% endif %}

  <h2>Group comparison'''),
    ('''  <h2>Graphs and animations</h2>
  <div class="card empty"><p>Three static graphs and two playable animations are the next build step.</p></div>
''',
     '''  <h2>Static graphs</h2>
  {% for f in s.figures.static %}<div class="card fig"><img src="{{ url_for('output_file', filename='static/' + f.file) }}" alt="{{ f.title }}">
    <div><h3>{{ f.title }}</h3><p><strong>Question:</strong> {{ f.question }}</p><p>{{ f.finding }}</p></div></div>{% endfor %}
  <h2>Animations</h2>
  {% for a in s.figures.animations %}<div class="card"><h3>{{ a.title }}</h3>
    <iframe class="anim" src="{{ url_for('output_file', filename='animations/' + a.file) }}" title="{{ a.title }}"></iframe>
    <p>{{ a.meaning }}</p><p>{{ a.finding }}</p></div>{% endfor %}
'''),
])

edit("static/css/style.css", [], append='''
.fig{display:grid;grid-template-columns:minmax(0,1.3fr) 1fr;gap:1rem;align-items:center;margin:1rem 0}
.fig img{width:100%;height:auto}
.anim{width:100%;height:520px;border:1px solid var(--line);border-radius:6px;background:#fff}
@media(max-width:760px){.fig{grid-template-columns:1fr}}
''')

edit("requirements.txt", [], append="\nmatplotlib==3.11.2\nplotly==7.2.0\n")