"""
pages/1_🎯_Player_Analysis.py
Deep dive into individual player xG — stats card, shot map, breakdown charts.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import matplotlib.pyplot as plt
import api_client as api
from utils import inject_css, metric_card, draw_shot_map, xg_color, xg_label
from utils import GOLD, NAVY, DARK_CARD, ACCENT, GREEN, RED, MUTED, OUTCOME_COLORS

st.set_page_config(page_title="Player Analysis | WC xG", page_icon="🎯", layout="wide")
inject_css()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center;padding:8px 0'>
        <div style='font-size:1.8rem'>🎯</div>
        <div style='font-family:Rajdhani,sans-serif;font-size:1.3rem;font-weight:700;color:#FFD700'>Player Analysis</div>
    </div><hr style='border-color:#1e3050'>
    """, unsafe_allow_html=True)

    health   = api.health() or {}
    in_mem   = health.get("in_memory", {})
    cached   = [yr for yr, ok in in_mem.items() if ok]

    if not cached:
        st.warning("No data loaded. Go to Home page first.")
        st.stop()

    year_opts = ["All"] + sorted(cached, reverse=True)
    sel_year  = st.selectbox("🗓️ Tournament", year_opts)
    year      = None if sel_year == "All" else sel_year

    all_teams = api.teams(year=year)
    sel_team  = st.selectbox("🏳️ Filter by Team", ["All Teams"] + all_teams)
    team      = None if sel_team == "All Teams" else sel_team

    all_players = api.players(year=year, team=team)
    if not all_players:
        st.warning("No players found.")
        st.stop()

    sel_player = st.selectbox("👤 Select Player", all_players)

    st.markdown("---")
    outcome_filter = st.multiselect(
        "Show outcomes",
        ["Goal", "Saved", "Blocked", "Wayward", "Off T", "Post"],
        default=["Goal", "Saved", "Blocked", "Wayward", "Off T", "Post"],
    )

# ── Page header ────────────────────────────────────────────────────────────────
st.markdown(f'<div class="wc-title">🎯 {sel_player}</div>', unsafe_allow_html=True)
st.markdown(f'<div class="wc-sub">Individual shot analysis · FIFA World Cup {"– " + sel_year if sel_year != "All" else "2018 & 2022"}</div>', unsafe_allow_html=True)

# ── Load data ──────────────────────────────────────────────────────────────────
with st.spinner(f"Loading shots for {sel_player}…"):
    shots_raw  = api.shots(year=year, player=sel_player)
    stats      = api.player_stats(player=sel_player, year=year)

if not shots_raw:
    st.warning(f"No shots found for **{sel_player}**.")
    st.stop()

df = pd.DataFrame(shots_raw)
if outcome_filter and "shot_outcome" in df.columns:
    df = df[df["shot_outcome"].isin(outcome_filter)]

# ── Player hero card ───────────────────────────────────────────────────────────
c_card, c_metrics = st.columns([1, 2])

with c_card:
    team_name = stats.get("team", "")
    tournament = stats.get("tournament", "")
    st.markdown(f"""
    <div class="player-hero">
        <div style="font-size:3rem;margin-bottom:8px">🎽</div>
        <div class="player-name">{sel_player}</div>
        <div class="player-team">🏳️ {team_name}</div>
        <div class="player-team" style="margin-top:4px">🏆 {tournament}</div>
    </div>
    """, unsafe_allow_html=True)

with c_metrics:
    m1, m2, m3, m4 = st.columns(4)
    with m1: metric_card("Shots",      str(stats.get("shots", len(df))), icon="🎯")
    with m2: metric_card("Goals",      str(stats.get("goals", int(df["goal"].sum()))), icon="⚽")
    with m3: metric_card("Total xG",   f"{stats.get('total_xg', df['xg'].sum() if 'xg' in df.columns else 0):.2f}", icon="📈")
    with m4:
        diff = stats.get("xg_diff", 0)
        icon = "🟢" if diff >= 0 else "🔴"
        metric_card("Goals − xG", f"{diff:+.2f}", icon=icon)

    m5, m6, m7, m8 = st.columns(4)
    with m5: metric_card("Conversion",   f"{stats.get('conversion_pct', 0):.1f}%", icon="✅")
    with m6: metric_card("xG/Shot",      f"{stats.get('xg_per_shot', df['xg'].mean() if 'xg' in df.columns else 0):.3f}", icon="🔢")
    with m7: metric_card("Avg Distance", f"{stats.get('avg_distance', df['distance'].mean() if 'distance' in df.columns else 0):.1f}m", icon="📏")
    with m8: metric_card("Matches",      str(df["match_id"].nunique() if "match_id" in df.columns else "–"), icon="📅")

# ── Shot map ───────────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">🗺️ Shot Map</div>', unsafe_allow_html=True)
fig_map = draw_shot_map(df, title=f"{sel_player} — All Shots", figsize=(11, 7))
st.pyplot(fig_map, use_container_width=True)
plt.close()

# ── Per-shot xG timeline ───────────────────────────────────────────────────────
st.markdown('<div class="section-title">⏱️ xG Timeline</div>', unsafe_allow_html=True)
if "minute" in df.columns and "xg" in df.columns:
    df_sorted = df.sort_values("minute")
    df_sorted["cumxg"] = df_sorted["xg"].cumsum()
    fig_tl = go.Figure()
    fig_tl.add_trace(go.Scatter(
        x=df_sorted["minute"], y=df_sorted["cumxg"],
        mode="lines+markers",
        line=dict(color=GOLD, width=2),
        marker=dict(
            size=df_sorted["xg"] * 30 + 6,
            color=[OUTCOME_COLORS.get(str(o), MUTED) for o in df_sorted.get("shot_outcome", ["?"] * len(df_sorted))],
            line=dict(color="white", width=0.5),
        ),
        hovertemplate="<b>Minute %{x}</b><br>Shot xG: %{text:.3f}<br>Cumulative xG: %{y:.3f}",
        text=df_sorted["xg"],
        name="Cumulative xG",
    ))
    # Mark goals
    goals = df_sorted[df_sorted["goal"] == 1]
    if not goals.empty:
        fig_tl.add_trace(go.Scatter(
            x=goals["minute"], y=goals["cumxg"],
            mode="markers", name="Goal",
            marker=dict(symbol="star", size=18, color=GOLD, line=dict(color="white", width=1)),
        ))
    fig_tl.update_layout(
        plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD, font_color=MUTED,
        height=300, showlegend=True,
        xaxis=dict(title="Match Minute", gridcolor="#1e3050"),
        yaxis=dict(title="Cumulative xG", gridcolor="#1e3050"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    st.plotly_chart(fig_tl, use_container_width=True)

# ── Breakdown charts ───────────────────────────────────────────────────────────
st.markdown('<div class="section-title">📊 Shot Breakdown</div>', unsafe_allow_html=True)
bc1, bc2, bc3 = st.columns(3)

with bc1:
    if "shot_outcome" in df.columns:
        oc = df["shot_outcome"].value_counts().reset_index()
        oc.columns = ["outcome", "count"]
        fig_oc = px.pie(oc, values="count", names="outcome", title="Outcomes",
                        color="outcome", color_discrete_map=OUTCOME_COLORS, hole=0.4)
        fig_oc.update_layout(plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD, font_color=MUTED, height=280)
        st.plotly_chart(fig_oc, use_container_width=True)

with bc2:
    if "shot_body_part" in df.columns:
        bp = df.groupby("shot_body_part").agg(shots=("goal","count"), goals=("goal","sum")).reset_index()
        fig_bp = px.bar(bp, x="shot_body_part", y=["shots","goals"],
                        title="By Body Part", barmode="group",
                        color_discrete_sequence=[ACCENT, GOLD])
        fig_bp.update_layout(plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD, font_color=MUTED, height=280,
                             xaxis=dict(gridcolor="#1e3050"), yaxis=dict(gridcolor="#1e3050"))
        st.plotly_chart(fig_bp, use_container_width=True)

with bc3:
    if "shot_type" in df.columns:
        st_cnt = df["shot_type"].value_counts().reset_index()
        st_cnt.columns = ["type", "count"]
        fig_tp = px.bar(st_cnt, x="type", y="count", title="By Shot Type",
                        color="count", color_continuous_scale=["#1a2535", GOLD])
        fig_tp.update_layout(plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD, font_color=MUTED,
                             height=280, coloraxis_showscale=False,
                             xaxis=dict(gridcolor="#1e3050"), yaxis=dict(gridcolor="#1e3050"))
        st.plotly_chart(fig_tp, use_container_width=True)

# ── Shot-by-shot table ─────────────────────────────────────────────────────────
st.markdown('<div class="section-title">📋 Shot-by-Shot Log</div>', unsafe_allow_html=True)
table_cols = ["minute", "period", "shot_outcome", "xg", "shot_body_part",
              "shot_technique", "shot_type", "distance", "angle",
              "home_team", "away_team", "stage", "under_pressure"]
show_cols  = [c for c in table_cols if c in df.columns]
df_show    = df[show_cols].sort_values("xg", ascending=False) if "xg" in df.columns else df[show_cols]

cfg = {}
if "xg" in df_show.columns:       cfg["xg"]       = st.column_config.NumberColumn("xG", format="%.3f")
if "distance" in df_show.columns: cfg["distance"]  = st.column_config.NumberColumn("Dist (m)", format="%.1f")
if "angle" in df_show.columns:    cfg["angle"]     = st.column_config.NumberColumn("Angle °", format="%.1f")
if "shot_outcome" in df_show.columns:
    cfg["shot_outcome"] = st.column_config.TextColumn("Outcome")

st.dataframe(df_show.reset_index(drop=True), column_config=cfg,
             use_container_width=True, hide_index=True, height=400)
