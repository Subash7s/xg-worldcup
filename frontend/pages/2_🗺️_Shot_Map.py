"""
pages/2_🗺️_Shot_Map.py
Interactive World Cup shot map with rich filtering controls.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import plotly.express as px
import api_client as api
from utils import inject_css, draw_shot_map, metric_card
from utils import GOLD, NAVY, DARK_CARD, ACCENT, MUTED, OUTCOME_COLORS

st.set_page_config(page_title="Shot Map | WC xG", page_icon="🗺️", layout="wide")
inject_css()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center;padding:8px 0'>
        <div style='font-size:1.8rem'>🗺️</div>
        <div style='font-family:Rajdhani,sans-serif;font-size:1.3rem;font-weight:700;color:#FFD700'>Shot Map Explorer</div>
    </div><hr style='border-color:#1e3050'>
    """, unsafe_allow_html=True)

    health = api.health() or {}
    cached = [yr for yr, ok in health.get("in_memory", {}).items() if ok]
    if not cached:
        st.warning("No data loaded. Go to Home page first.")
        st.stop()

    year_opts = ["All"] + sorted(cached, reverse=True)
    sel_year  = st.selectbox("🗓️ Tournament", year_opts)
    year      = None if sel_year == "All" else sel_year

    all_teams = api.teams(year=year)
    sel_team  = st.selectbox("🏳️ Team", ["All Teams"] + all_teams)
    team      = None if sel_team == "All Teams" else sel_team

    all_players = api.players(year=year, team=team)
    sel_player  = st.selectbox("👤 Player", ["All Players"] + all_players)
    player      = None if sel_player == "All Players" else sel_player

    st.markdown("---")
    st.markdown("**🎛️ Filters**")
    outcome_opts = ["Goal", "Saved", "Blocked", "Wayward", "Off T", "Post"]
    outcomes     = st.multiselect("Outcomes", outcome_opts, default=outcome_opts)

    body_part_opts = ["Right Foot", "Left Foot", "Head", "No Touch", "Chest"]
    body_parts     = st.multiselect("Body Part", body_part_opts, default=body_part_opts)

    shot_type_opts = ["Open Play", "Free Kick", "Corner", "Penalty", "Kick Off"]
    shot_types     = st.multiselect("Shot Type", shot_type_opts, default=shot_type_opts)

    xg_range = st.slider("xG range", 0.0, 1.0, (0.0, 1.0), 0.01)

    st.markdown("---")
    map_type = st.radio("Map style", ["Half Pitch (attacking)", "Full Pitch"])

# ── Header ─────────────────────────────────────────────────────────────────────
title_parts = []
if sel_player != "All Players": title_parts.append(sel_player)
if sel_team   != "All Teams":   title_parts.append(sel_team)
if sel_year   != "All":         title_parts.append(f"WC {sel_year}")
map_title = " · ".join(title_parts) if title_parts else "All World Cup Shots"

st.markdown(f'<div class="wc-title">🗺️ Shot Map</div>', unsafe_allow_html=True)
st.markdown(f'<div class="wc-sub">{map_title}</div>', unsafe_allow_html=True)

# ── Load & filter data ─────────────────────────────────────────────────────────
with st.spinner("Loading shots…"):
    raw = api.shots(year=year, team=team, player=player)

if not raw:
    st.warning("No shots found for selected filters.")
    st.stop()

df = pd.DataFrame(raw)

# Apply sidebar filters
if outcomes and "shot_outcome" in df.columns:
    df = df[df["shot_outcome"].isin(outcomes)]
if body_parts and "shot_body_part" in df.columns:
    df = df[df["shot_body_part"].isin(body_parts)]
if shot_types and "shot_type" in df.columns:
    df = df[df["shot_type"].isin(shot_types)]
if "xg" in df.columns:
    df = df[(df["xg"] >= xg_range[0]) & (df["xg"] <= xg_range[1])]

# ── Summary metrics ────────────────────────────────────────────────────────────
c1, c2, c3, c4, c5 = st.columns(5)
with c1: metric_card("Shots Shown",  f"{len(df):,}", icon="🎯")
with c2: metric_card("Goals",        f"{int(df['goal'].sum()):,}", icon="⚽")
with c3: metric_card("Total xG",     f"{df['xg'].sum():.2f}" if "xg" in df.columns else "–", icon="📈")
with c4: metric_card("Avg xG/Shot",  f"{df['xg'].mean():.3f}" if "xg" in df.columns else "–", icon="🔢")
with c5: metric_card("Conversion",   f"{df['goal'].mean()*100:.1f}%", icon="✅")

# ── Shot map ───────────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">⚽ Pitch View</div>', unsafe_allow_html=True)

sample_size = 2000
df_plot = df.sample(min(sample_size, len(df)), random_state=42) if len(df) > sample_size else df
if len(df) > sample_size:
    st.caption(f"ℹ️ Showing a random sample of {sample_size:,} out of {len(df):,} shots for performance.")

half = (map_type == "Half Pitch (attacking)")
fig  = draw_shot_map(df_plot, title=f"{map_title} ({len(df_plot):,} shots)", half_pitch=half, figsize=(12, 8))
st.pyplot(fig, use_container_width=True)
plt.close()

# ── Legend ─────────────────────────────────────────────────────────────────────
st.markdown("""
<div style='display:flex;gap:16px;flex-wrap:wrap;margin:8px 0'>
""" + "".join([
    f"<span style='background:{c};color:#000;padding:3px 12px;border-radius:20px;font-size:0.8rem;font-weight:600'>{o}</span>"
    for o, c in OUTCOME_COLORS.items()
]) + "</div>", unsafe_allow_html=True)
st.caption("Dot size ∝ xG value · ⭐ Stars = Goals")

# ── Heat map option ────────────────────────────────────────────────────────────
with st.expander("🔥 Density Heatmap"):
    try:
        from mplsoccer import Pitch
        from scipy.stats import gaussian_kde
        pitch_h = Pitch(pitch_type="statsbomb", pitch_color=NAVY,
                       line_color="#2a4070", half=half)
        fig_h, ax_h = pitch_h.draw(figsize=(12, 7))
        fig_h.patch.set_facecolor(NAVY)
        if not df_plot.empty and "x" in df_plot.columns:
            pitch_h.kdeplot(df_plot["x"], df_plot["y"], ax=ax_h,
                           cmap="hot", levels=100, fill=True, alpha=0.65)
        ax_h.set_title("Shot Density Heatmap", color=GOLD, fontsize=14)
        st.pyplot(fig_h, use_container_width=True)
        plt.close()
    except Exception as e:
        st.info(f"Heatmap unavailable: {e}")

# ── Shot list table ────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">📋 Shot List</div>', unsafe_allow_html=True)
show_cols = [c for c in ["player","team","minute","shot_outcome","xg","shot_body_part",
                          "shot_technique","shot_type","distance","angle","stage",
                          "home_team","away_team","under_pressure"] if c in df.columns]

sort_col = "xg" if "xg" in df.columns else "minute"
df_table = df[show_cols].sort_values(sort_col, ascending=False).reset_index(drop=True)

col_cfg = {}
if "xg"       in df_table.columns: col_cfg["xg"]       = st.column_config.NumberColumn("xG",        format="%.3f")
if "distance" in df_table.columns: col_cfg["distance"]  = st.column_config.NumberColumn("Dist (m)", format="%.1f")
if "angle"    in df_table.columns: col_cfg["angle"]     = st.column_config.NumberColumn("Angle °",  format="%.1f")

st.dataframe(df_table, column_config=col_cfg, use_container_width=True,
             hide_index=True, height=400)
