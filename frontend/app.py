"""
app.py  ·  Home — World Cup xG Dashboard  (Overview + Leaderboard)
Run: streamlit run app.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import api_client as api
from utils import inject_css, metric_card, GOLD, NAVY, DARK_CARD, ACCENT, RED, GREEN, MUTED, OUTCOME_COLORS

st.set_page_config(
    page_title="World Cup xG | Home",
    page_icon="🏆",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center;padding:12px 0'>
        <div style='font-size:2.5rem'>🏆</div>
        <div style='font-family:Rajdhani,sans-serif;font-size:1.4rem;font-weight:700;color:#FFD700'>World Cup xG</div>
        <div style='font-size:0.8rem;color:#8899AA'>Expected Goals Model</div>
    </div>
    <hr style='border-color:#1e3050;margin:8px 0'>
    """, unsafe_allow_html=True)

    # ── Data loader ──
    status = api.loading_status() or {}
    health  = api.health() or {}
    in_mem  = health.get("in_memory", {})
    cached  = [yr for yr, ok in in_mem.items() if ok]

    if not cached:
        st.warning("⚡ No data loaded yet")
        if st.button("🔽 Download World Cup Data", use_container_width=True):
            api.trigger_load()
            st.success("Download started — this takes 3–5 min first time.")
        st.caption("Data: StatsBomb open-data (free)")
    else:
        st.success(f"✅ Data ready: WC {', '.join(cached)}")

    st.markdown("---")

    year_options = ["All"] + sorted(cached, reverse=True)
    sel_year = st.selectbox("🗓️ Tournament", year_options)
    year = None if sel_year == "All" else sel_year

    all_teams = api.teams(year=year)
    sel_team  = st.selectbox("🏳️ Team", ["All Teams"] + all_teams)
    team = None if sel_team == "All Teams" else sel_team

    st.markdown("---")
    st.caption("📐 xG = Expected Goals\nProbability a shot scores based on location, body part, technique, & context.")
    st.markdown("**Data**: StatsBomb Open Data")
    st.markdown("**Model**: XGBoost Classifier")
    if health.get("model_ready"):
        st.success(f"Model AUC: {health.get('model_auc', '?')}")

# ── Title ──────────────────────────────────────────────────────────────────────
st.markdown('<div class="wc-title">🏆 FIFA World Cup xG Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="wc-sub">Real shot-by-shot data · StatsBomb Open Data · XGBoost Expected Goals Model</div>', unsafe_allow_html=True)

if not cached:
    st.info("👈 Click **Download World Cup Data** in the sidebar to get started. Data loads automatically from StatsBomb's free API.")
    st.stop()

# ── Load shots ─────────────────────────────────────────────────────────────────
with st.spinner("Loading shot data…"):
    shots_raw = api.shots(year=year, team=team)

if not shots_raw:
    st.warning("No shots found for the selected filters.")
    st.stop()

df = pd.DataFrame(shots_raw)

# ── Top metrics ────────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">📊 Tournament Overview</div>', unsafe_allow_html=True)
c1, c2, c3, c4, c5 = st.columns(5)
with c1: metric_card("Total Shots",  f"{len(df):,}", icon="🎯")
with c2: metric_card("Goals",        f"{int(df['goal'].sum()):,}", icon="⚽")
with c3: metric_card("Total xG",     f"{df['xg'].sum():.1f}" if 'xg' in df.columns else "–", icon="📈")
with c4: metric_card("Avg xG/Shot",  f"{df['xg'].mean():.3f}" if 'xg' in df.columns else "–", icon="🔢")
with c5: metric_card("Conversion",   f"{df['goal'].mean()*100:.1f}%", icon="✅")

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab_lb, tab_team, tab_dist, tab_body = st.tabs(["🥇 Player Leaderboard", "🏳️ Team Stats", "📏 Distance Analysis", "🦵 Body Part Breakdown"])

# ── Leaderboard ────────────────────────────────────────────────────────────────
with tab_lb:
    st.markdown('<div class="section-title">🥇 Top Players by xG</div>', unsafe_allow_html=True)
    metric_opts = {"Total xG": "xg", "Goals": "goals", "Shots": "shots", "xG per Shot": "xg_per_shot", "xG Overperformance": "xg_diff"}
    col_a, col_b = st.columns([2, 1])
    with col_a:
        met_label = st.selectbox("Rank by", list(metric_opts.keys()))
    with col_b:
        top_n = st.slider("Show top", 5, 30, 15)

    lb_data = api.leaderboard(year=year, team=team, metric=metric_opts[met_label], top_n=top_n)
    if lb_data:
        lb_df = pd.DataFrame(lb_data)
        col_x = metric_opts[met_label] if metric_opts[met_label] in lb_df.columns else "shots"

        fig_lb = px.bar(
            lb_df.sort_values(col_x),
            x=col_x, y="player", orientation="h",
            color=col_x, color_continuous_scale=["#1a2535", GOLD],
            text=col_x,
            hover_data=["team", "shots", "goals"] + (["xg", "xg_diff"] if "xg" in lb_df.columns else []),
        )
        fig_lb.update_traces(texttemplate="%{text:.2f}", textposition="outside",
                             marker_line_width=0)
        fig_lb.update_layout(
            plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD,
            font_color=MUTED, coloraxis_showscale=False,
            xaxis=dict(title=met_label, gridcolor="#1e3050", color=MUTED),
            yaxis=dict(title="", color=MUTED),
            height=max(400, top_n * 28),
            margin=dict(l=10, r=80, t=20, b=10),
        )
        st.plotly_chart(fig_lb, use_container_width=True)

        # Table
        display_cols = ["player", "team", "shots", "goals"]
        if "xg" in lb_df.columns: display_cols += ["xg", "xg_per_shot", "xg_diff"]
        st.dataframe(
            lb_df[display_cols].reset_index(drop=True),
            column_config={
                "xg":         st.column_config.NumberColumn("Total xG", format="%.3f"),
                "xg_per_shot": st.column_config.NumberColumn("xG/Shot", format="%.3f"),
                "xg_diff":    st.column_config.NumberColumn("Goals-xG", format="%+.2f"),
            },
            use_container_width=True, hide_index=True,
        )

# ── Team Stats ─────────────────────────────────────────────────────────────────
with tab_team:
    st.markdown('<div class="section-title">🏳️ Team Performance</div>', unsafe_allow_html=True)
    ts = api.team_stats(year=year)
    if ts:
        ts_df = pd.DataFrame(ts)
        if "xg" in ts_df.columns and "goals" in ts_df.columns:
            fig_team = px.scatter(
                ts_df, x="xg", y="goals", text="team",
                size="shots", color="xg_diff" if "xg_diff" in ts_df.columns else "shots",
                color_continuous_scale=["#E74C3C", "#2ECC71"],
                color_continuous_midpoint=0,
                hover_data=["shots", "conversion"],
                title="xG vs Goals — bubble size = shots taken",
            )
            # Perfect calibration line
            lim = max(ts_df["xg"].max(), ts_df["goals"].max()) + 2
            fig_team.add_shape(type="line", x0=0, y0=0, x1=lim, y1=lim,
                               line=dict(dash="dash", color=MUTED, width=1))
            fig_team.update_traces(textposition="top center", textfont_size=10)
            fig_team.update_layout(
                plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD,
                font_color=MUTED, height=450,
                xaxis=dict(title="Expected Goals (xG)", gridcolor="#1e3050"),
                yaxis=dict(title="Actual Goals", gridcolor="#1e3050"),
            )
            st.plotly_chart(fig_team, use_container_width=True)

        st.dataframe(ts_df.reset_index(drop=True), use_container_width=True, hide_index=True)

# ── Distance Analysis ──────────────────────────────────────────────────────────
with tab_dist:
    st.markdown('<div class="section-title">📏 Shot Distance vs xG</div>', unsafe_allow_html=True)
    if "distance" in df.columns and "xg" in df.columns:
        sample = df.sample(min(3000, len(df)), random_state=42)
        color_col = "shot_body_part" if "shot_body_part" in df.columns else "goal"
        fig_dist = px.scatter(
            sample, x="distance", y="xg", color=color_col, opacity=0.45,
            trendline="lowess", trendline_scope="overall",
            color_discrete_map={"Right Foot": ACCENT, "Left Foot": GREEN, "Head": "#A855F7"},
            labels={"distance": "Distance (m)", "xg": "xG", "shot_body_part": "Body Part"},
            title="Shot distance vs Expected Goals",
        )
        fig_dist.update_layout(plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD,
                               font_color=MUTED, height=380,
                               xaxis=dict(gridcolor="#1e3050"),
                               yaxis=dict(gridcolor="#1e3050"))
        st.plotly_chart(fig_dist, use_container_width=True)

        # Histogram
        col_h1, col_h2 = st.columns(2)
        with col_h1:
            fig_dh = px.histogram(df, x="distance", color="shot_outcome" if "shot_outcome" in df.columns else None,
                                  nbins=30, title="Shot distance distribution",
                                  color_discrete_map=OUTCOME_COLORS)
            fig_dh.update_layout(plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD,
                                 font_color=MUTED, height=280,
                                 xaxis=dict(gridcolor="#1e3050"),
                                 yaxis=dict(gridcolor="#1e3050", title="Count"))
            st.plotly_chart(fig_dh, use_container_width=True)
        with col_h2:
            if "angle" in df.columns:
                fig_ah = px.histogram(df, x="angle", color="shot_outcome" if "shot_outcome" in df.columns else None,
                                      nbins=25, title="Shot angle distribution",
                                      color_discrete_map=OUTCOME_COLORS)
                fig_ah.update_layout(plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD,
                                     font_color=MUTED, height=280,
                                     xaxis=dict(gridcolor="#1e3050"),
                                     yaxis=dict(gridcolor="#1e3050", title="Count"))
                st.plotly_chart(fig_ah, use_container_width=True)

# ── Body Part ──────────────────────────────────────────────────────────────────
with tab_body:
    st.markdown('<div class="section-title">🦵 Breakdown by Body Part & Situation</div>', unsafe_allow_html=True)
    col_bp1, col_bp2 = st.columns(2)
    with col_bp1:
        if "shot_body_part" in df.columns:
            bp_agg = df.groupby("shot_body_part").agg(
                shots=("goal","count"), goals=("goal","sum"),
                xg=("xg","sum") if "xg" in df.columns else ("goal","sum"),
            ).reset_index()
            fig_bp = px.bar(bp_agg, x="shot_body_part", y=["shots","goals"],
                            barmode="group", title="Shots & Goals by Body Part",
                            color_discrete_sequence=[ACCENT, GOLD])
            fig_bp.update_layout(plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD,
                                 font_color=MUTED, height=320,
                                 xaxis=dict(gridcolor="#1e3050"),
                                 yaxis=dict(gridcolor="#1e3050"))
            st.plotly_chart(fig_bp, use_container_width=True)
    with col_bp2:
        if "shot_type" in df.columns:
            st_agg = df.groupby("shot_type").agg(
                shots=("goal","count"), goals=("goal","sum"),
            ).reset_index()
            fig_st = px.pie(st_agg, values="shots", names="shot_type",
                            title="Shot type distribution",
                            color_discrete_sequence=px.colors.qualitative.Set3)
            fig_st.update_layout(plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD,
                                 font_color=MUTED, height=320)
            st.plotly_chart(fig_st, use_container_width=True)

    if "shot_technique" in df.columns and "xg" in df.columns:
        tech_agg = df.groupby("shot_technique").agg(
            shots=("goal","count"), goals=("goal","sum"), avg_xg=("xg","mean"),
        ).reset_index().sort_values("avg_xg", ascending=False)
        fig_tech = px.bar(tech_agg, x="shot_technique", y="avg_xg",
                          color="avg_xg", color_continuous_scale=["#1a2535", GOLD],
                          title="Average xG by Shot Technique", text="avg_xg")
        fig_tech.update_traces(texttemplate="%{text:.3f}", textposition="outside")
        fig_tech.update_layout(plot_bgcolor=NAVY, paper_bgcolor=DARK_CARD,
                               font_color=MUTED, height=320, coloraxis_showscale=False,
                               xaxis=dict(gridcolor="#1e3050"),
                               yaxis=dict(gridcolor="#1e3050"))
        st.plotly_chart(fig_tech, use_container_width=True)
