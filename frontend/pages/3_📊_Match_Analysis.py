"""
pages/3_📊_Match_Analysis.py
Head-to-head match breakdown: xG timeline, side-by-side shot maps, key stats.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import api_client as api
from utils import inject_css, draw_shot_map, metric_card
from utils import GOLD, NAVY, DARK_CARD, ACCENT, GREEN, RED, MUTED, OUTCOME_COLORS, WHITE

st.set_page_config(page_title="Match Analysis | WC xG", page_icon="📊", layout="wide")
inject_css()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center;padding:8px 0'>
        <div style='font-size:1.8rem'>📊</div>
        <div style='font-family:Rajdhani,sans-serif;font-size:1.3rem;font-weight:700;color:#FFD700'>Match Analysis</div>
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
    sel_team  = st.selectbox("🏳️ Filter matches by team (optional)", ["Any Team"] + all_teams)
    team      = None if sel_team == "Any Team" else sel_team

    matches_raw = api.matches(year=year, team=team)
    if not matches_raw:
        st.warning("No matches found.")
        st.stop()

    matches_df = pd.DataFrame(matches_raw)
    def _match_label(row):
        score = f"{int(row.get('home_score',0))}–{int(row.get('away_score',0))}"
        stage = row.get("stage","")
        return f"{row.get('home_team','?')} {score} {row.get('away_team','?')}  [{stage}]"
    matches_df["label"] = matches_df.apply(_match_label, axis=1)
    match_labels = matches_df["label"].tolist()
    sel_label    = st.selectbox("⚽ Select Match", match_labels)

    sel_match = matches_df[matches_df["label"] == sel_label].iloc[0]
    match_id  = int(sel_match["match_id"])
    home_team = sel_match.get("home_team", "Home")
    away_team = sel_match.get("away_team", "Away")
    home_score = int(sel_match.get("home_score", 0))
    away_score = int(sel_match.get("away_score", 0))

# ── Header — scoreboard ────────────────────────────────────────────────────────
st.markdown(f"""
<div style='text-align:center;padding:24px 0 8px;'>
    <div style='font-family:Rajdhani,sans-serif;font-size:1rem;color:#8899AA;letter-spacing:0.1em;text-transform:uppercase'>
        {sel_match.get("stage","")} · {sel_match.get("match_date","")[:10]}
    </div>
    <div style='display:flex;justify-content:center;align-items:center;gap:32px;margin-top:10px'>
        <div style='font-family:Rajdhani,sans-serif;font-size:2.2rem;font-weight:700;color:#EAEAEA'>{home_team}</div>
        <div style='font-family:Rajdhani,sans-serif;font-size:3.5rem;font-weight:700;
                    background:linear-gradient(135deg,#FFD700,#FFA500);
                    -webkit-background-clip:text;-webkit-text-fill-color:transparent'>
            {home_score} – {away_score}
        </div>
        <div style='font-family:Rajdhani,sans-serif;font-size:2.2rem;font-weight:700;color:#EAEAEA'>{away_team}</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ── Load match shots ───────────────────────────────────────────────────────────
with st.spinner("Loading match data…"):
    raw = api.shots(match_id=match_id)

if not raw:
    st.warning("No shot data for this match.")
    st.stop()

df = pd.DataFrame(raw)
df_home = df[df["team"] == home_team] if "team" in df.columns else pd.DataFrame()
df_away = df[df["team"] == away_team] if "team" in df.columns else pd.DataFrame()


def _team_xg(tdf): return tdf["xg"].sum() if "xg" in tdf.columns and not tdf.empty else 0


home_xg = _team_xg(df_home)
away_xg = _team_xg(df_away)

# ── xG comparison cards ────────────────────────────────────────────────────────
st.markdown('<div class="section-title">📈 Expected Goals Comparison</div>', unsafe_allow_html=True)

h1, h2, h3, h4, h5 = st.columns(5)
with h1: metric_card(f"{home_team} xG",    f"{home_xg:.2f}", icon="⚽")
with h2: metric_card(f"{home_team} Shots", str(len(df_home)), icon="🎯")
with h3: metric_card("Match xG Total",     f"{home_xg + away_xg:.2f}", icon="📊")
with h4: metric_card(f"{away_team} Shots", str(len(df_away)), icon="🎯")
with h5: metric_card(f"{away_team} xG",    f"{away_xg:.2f}", icon="⚽")

# ── xG progress bar comparison ────────────────────────────────────────────────
total_xg = home_xg + away_xg + 0.001
home_pct  = home_xg / total_xg * 100
away_pct  = away_xg / total_xg * 100
st.markdown(f"""
<div style='margin:16px 0 8px;'>
    <div style='display:flex;justify-content:space-between;font-size:0.85rem;color:#8899AA;margin-bottom:4px'>
        <span>{home_team}</span><span>{away_team}</span>
    </div>
    <div style='display:flex;border-radius:8px;overflow:hidden;height:24px;'>
        <div style='width:{home_pct:.0f}%;background:linear-gradient(90deg,#3A86FF,#2563EB);
                    display:flex;align-items:center;justify-content:center;
                    font-size:0.8rem;font-weight:700;color:white'>{home_xg:.2f}</div>
        <div style='width:{away_pct:.0f}%;background:linear-gradient(90deg,#E74C3C,#C0392B);
                    display:flex;align-items:center;justify-content:center;
                    font-size:0.8rem;font-weight:700;color:white'>{away_xg:.2f}</div>
    </div>
    <div style='text-align:center;font-size:0.78rem;color:#8899AA;margin-top:4px'>xG share</div>
</div>
""", unsafe_allow_html=True)

# ── xG Timeline ───────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">⏱️ xG Timeline</div>', unsafe_allow_html=True)
if "minute" in df.columns and "xg" in df.columns:
    fig_tl = go.Figure()
    for tdf, tname, color in [(df_home, home_team, ACCENT), (df_away, away_team, RED)]:
        if tdf.empty: continue
        ts = tdf.sort_values("minute").copy()
        ts["cumxg"] = ts["xg"].cumsum()
        fig_tl.add_trace(go.Scatter(
            x=ts["minute"], y=ts["cumxg"],
            mode="lines+markers", name=tname,
            line=dict(color=color, width=2.5),
            marker=dict(
                size=ts["xg"] * 25 + 5,
                color=[GOLD if g == 1 else color for g in ts.get("goal", [0]*len(ts))],
                line=dict(color="white", width=0.5),
            ),
            hovertemplate=f"<b>{tname}</b><br>Minute: %{{x}}<br>Shot xG: %{{text:.3f}}<br>Cumulative xG: %{{y:.3f}}",
            text=ts["xg"],
        ))
        goals_t = ts[ts["goal"] == 1]
        if not goals_t.empty:
            fig_tl.add_trace(go.Scatter(
                x=goals_t["minute"], y=goals_t["cumxg"],
                mode="markers", name=f"{tname} ⚽",
                marker=dict(symbol="star", size=20, color=GOLD, line=dict(color="white", width=1)),
                showlegend=False,
            ))

    # Half-time line
    fig_tl.add_vline(x=45, line_dash="dash", line_color=MUTED, annotation_text="HT",
                     annotation_font_color=MUTED, annotation_font_size=10)
    fig_tl.add_vline(x=90, line_dash="dash", line_color=MUTED, annotation_text="FT",
                     annotation_font_color=MUTED, annotation_font_size=10)

    fig_tl.update_layout(
        plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD, font_color=MUTED,
        height=320,
        xaxis=dict(title="Match Minute", gridcolor="#1e3050", range=[0, 95]),
        yaxis=dict(title="Cumulative xG", gridcolor="#1e3050"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
    )
    st.plotly_chart(fig_tl, use_container_width=True)

# ── Side-by-side shot maps ─────────────────────────────────────────────────────
st.markdown('<div class="section-title">🗺️ Shot Maps</div>', unsafe_allow_html=True)
col_m1, col_m2 = st.columns(2)
with col_m1:
    fig_home = draw_shot_map(df_home, title=f"{home_team} ({home_score} goals, {home_xg:.2f} xG)", figsize=(7, 5))
    st.pyplot(fig_home, use_container_width=True)
    plt.close()
with col_m2:
    fig_away = draw_shot_map(df_away, title=f"{away_team} ({away_score} goals, {away_xg:.2f} xG)", figsize=(7, 5))
    st.pyplot(fig_away, use_container_width=True)
    plt.close()

# ── Player contributions ───────────────────────────────────────────────────────
st.markdown('<div class="section-title">👤 Player Contributions</div>', unsafe_allow_html=True)
pc1, pc2 = st.columns(2)

for col, tdf, tname in [(pc1, df_home, home_team), (pc2, df_away, away_team)]:
    with col:
        if tdf.empty or "player" not in tdf.columns:
            continue
        player_agg = tdf.groupby("player").agg(
            shots=("goal","count"), goals=("goal","sum"),
            xg=("xg","sum") if "xg" in tdf.columns else ("goal","sum"),
        ).reset_index().sort_values("xg", ascending=False)

        fig_p = go.Figure(go.Bar(
            x=player_agg["xg" if "xg" in player_agg.columns else "shots"],
            y=player_agg["player"],
            orientation="h",
            marker=dict(
                color=player_agg["goals"].astype(float),
                colorscale=[[0, DARK_CARD], [1, GOLD]],
                line=dict(width=0),
            ),
            text=[f"{v:.2f}" for v in player_agg.get("xg", player_agg["shots"])],
            textposition="outside",
            hovertemplate="<b>%{y}</b><br>xG: %{x:.3f}<br>Goals: %{marker.color:.0f}",
        ))
        fig_p.update_layout(
            title=dict(text=tname, font=dict(color=GOLD, size=14)),
            plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD, font_color=MUTED,
            height=max(250, len(player_agg) * 32 + 60),
            xaxis=dict(title="xG", gridcolor="#1e3050"),
            yaxis=dict(title="", color=MUTED),
            margin=dict(l=10, r=60, t=40, b=10),
        )
        st.plotly_chart(fig_p, use_container_width=True)

# ── Shot log ──────────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">📋 All Shots</div>', unsafe_allow_html=True)
show_cols = [c for c in ["minute","player","team","shot_outcome","xg",
                          "shot_body_part","shot_type","distance","under_pressure"] if c in df.columns]
df_log = df[show_cols].sort_values("minute").reset_index(drop=True) if "minute" in df.columns else df[show_cols]

cfg = {}
if "xg" in df_log.columns:       cfg["xg"]      = st.column_config.NumberColumn("xG",       format="%.3f")
if "distance" in df_log.columns: cfg["distance"] = st.column_config.NumberColumn("Dist (m)", format="%.1f")
st.dataframe(df_log, column_config=cfg, use_container_width=True, hide_index=True, height=380)
