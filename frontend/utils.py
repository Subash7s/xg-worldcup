"""
utils.py  ·  Shared CSS, theme constants, and pitch-drawing helpers.
"""
import streamlit as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# ── Colour palette ─────────────────────────────────────────────────────────────
GOLD      = "#FFD700"
NAVY      = "#0D1B2A"
DARK_CARD = "#1A2535"
ACCENT    = "#3A86FF"
GREEN     = "#2ECC71"
RED       = "#E74C3C"
ORANGE    = "#F39C12"
WHITE     = "#EAEAEA"
MUTED     = "#8899AA"

# Outcome colours
OUTCOME_COLORS = {
    "Goal":    "#FFD700",
    "Saved":   "#3A86FF",
    "Blocked": "#A855F7",
    "Wayward": "#F97316",
    "Off T":   "#E74C3C",
    "Post":    "#EC4899",
}


# ── Global CSS ─────────────────────────────────────────────────────────────────
def inject_css():
    st.markdown("""
    <link href="https://fonts.googleapis.com/css2?family=Rajdhani:wght@400;600;700&family=Inter:wght@300;400;500;600&display=swap" rel="stylesheet">
    <style>
        /* ── Base ── */
        html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
        .stApp { background: #0D1B2A; color: #EAEAEA; }

        /* ── Sidebar ── */
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0a1628 0%, #111d30 100%);
            border-right: 1px solid #1e3050;
        }
        [data-testid="stSidebar"] * { color: #c8d8e8 !important; }

        /* ── Headers ── */
        .wc-title {
            font-family: 'Rajdhani', sans-serif;
            font-size: 2.6rem; font-weight: 700;
            background: linear-gradient(135deg, #FFD700, #FFA500);
            -webkit-background-clip: text; -webkit-text-fill-color: transparent;
            line-height: 1.1; margin-bottom: 4px;
        }
        .wc-sub {
            font-size: 0.95rem; color: #8899AA; margin-bottom: 1.5rem;
        }
        .section-title {
            font-family: 'Rajdhani', sans-serif;
            font-size: 1.4rem; font-weight: 600; color: #FFD700;
            border-bottom: 2px solid #1e3050; padding-bottom: 6px;
            margin: 1.5rem 0 0.75rem;
        }

        /* ── Metric cards ── */
        .metric-card {
            background: linear-gradient(135deg, #1A2535, #1e3050);
            border: 1px solid #2a4070; border-radius: 14px;
            padding: 1.1rem 1.4rem;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        .metric-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 8px 24px rgba(0,0,0,0.4);
        }
        .metric-val {
            font-family: 'Rajdhani', sans-serif;
            font-size: 2.2rem; font-weight: 700; color: #FFD700; line-height: 1;
        }
        .metric-label { font-size: 0.78rem; color: #8899AA; margin-top: 4px; text-transform: uppercase; letter-spacing: 0.05em; }

        /* ── xG badge ── */
        .xg-badge {
            display: inline-block; padding: 2px 10px;
            border-radius: 20px; font-weight: 700; font-size: 0.85rem;
        }

        /* ── Player card ── */
        .player-hero {
            background: linear-gradient(135deg, #1a2535 0%, #0d1b2a 100%);
            border: 1px solid #FFD700; border-radius: 16px;
            padding: 1.5rem; margin-bottom: 1rem;
        }
        .player-name {
            font-family: 'Rajdhani', sans-serif;
            font-size: 2rem; font-weight: 700; color: #FFD700;
        }
        .player-team { font-size: 1rem; color: #8899AA; margin-top: 2px; }

        /* ── Table ── */
        .stDataFrame { border-radius: 10px; overflow: hidden; }
        [data-testid="stDataFrame"] table { background: #1A2535; }
        [data-testid="stDataFrame"] th { background: #0d1b2a !important; color: #FFD700 !important; }

        /* ── Tabs ── */
        .stTabs [data-baseweb="tab-list"] { background: #111d30; border-radius: 10px; gap: 4px; }
        .stTabs [data-baseweb="tab"] {
            color: #8899AA !important; background: transparent !important;
            border-radius: 8px; font-weight: 500;
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, #1e3a5f, #1a2a4a) !important;
            color: #FFD700 !important;
        }

        /* ── Buttons ── */
        .stButton > button {
            background: linear-gradient(135deg, #1e3a5f, #1a2a4a);
            color: #FFD700; border: 1px solid #FFD700;
            border-radius: 10px; font-weight: 600;
            transition: all 0.2s;
        }
        .stButton > button:hover {
            background: #FFD700; color: #0D1B2A;
            transform: translateY(-2px);
        }

        /* ── Selectbox / slider ── */
        .stSelectbox > div > div { background: #1A2535; border-color: #2a4070; color: #EAEAEA; }
        .stSlider [data-baseweb="slider"] div { background: #FFD700 !important; }

        /* ── Progress bar ── */
        .stProgress > div > div { background: linear-gradient(90deg, #FFD700, #FFA500); }

        /* hide default streamlit branding */
        #MainMenu, footer { visibility: hidden; }
    </style>
    """, unsafe_allow_html=True)


# ── Metric card helper ─────────────────────────────────────────────────────────
def metric_card(label: str, value: str, delta: str = "", icon: str = ""):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-val">{icon} {value}</div>
        <div class="metric-label">{label}</div>
        {"<div style='font-size:0.8rem;color:#2ECC71;margin-top:4px'>" + delta + "</div>" if delta else ""}
    </div>
    """, unsafe_allow_html=True)


# ── xG colour ─────────────────────────────────────────────────────────────────
def xg_color(xg: float) -> str:
    if xg >= 0.4:  return GREEN
    if xg >= 0.2:  return GOLD
    if xg >= 0.08: return ORANGE
    return RED


def xg_label(xg: float) -> str:
    if xg >= 0.4:  return "Big Chance 🟢"
    if xg >= 0.2:  return "Good Chance 🟡"
    if xg >= 0.08: return "Half Chance 🟠"
    return "Low Chance 🔴"


# ── Pitch drawing ──────────────────────────────────────────────────────────────
def draw_shot_map(shots_df: pd.DataFrame, title: str = "Shot Map",
                  half_pitch: bool = True, figsize=(10, 7)) -> plt.Figure:
    """Draw a mplsoccer half-pitch shot map; falls back to simple scatter."""
    try:
        from mplsoccer import Pitch, VerticalPitch
        pitch = Pitch(
            pitch_type="statsbomb",
            pitch_color=NAVY, line_color="#2a4070",
            goal_type="box", corner_arcs=True,
            half=half_pitch,
        )
        fig, ax = pitch.draw(figsize=figsize)
        fig.patch.set_facecolor(NAVY)

        if shots_df.empty:
            ax.set_title(title, color=GOLD, fontsize=14, pad=10)
            return fig

        for outcome, grp in shots_df.groupby("shot_outcome") if "shot_outcome" in shots_df.columns else [("?", shots_df)]:
            color  = OUTCOME_COLORS.get(str(outcome), MUTED)
            is_goal = str(outcome) == "Goal"
            marker  = "*" if is_goal else "o"
            sizes   = (grp["xg"] * 600 + 30) if "xg" in grp.columns else 60
            ax.scatter(grp["x"], grp["y"],
                       c=color, s=sizes,
                       marker=marker,
                       alpha=0.85 if is_goal else 0.65,
                       linewidths=0.5, edgecolors="white" if is_goal else "none",
                       zorder=5 if is_goal else 4,
                       label=outcome)

        ax.legend(loc="lower left", facecolor=DARK_CARD, edgecolor="#2a4070",
                  labelcolor=WHITE, fontsize=9, markerscale=1.2)
        ax.set_title(title, color=GOLD, fontfamily="DejaVu Sans", fontsize=14, pad=10)
        return fig

    except Exception as e:
        # Fallback: simple matplotlib scatter
        fig, ax = plt.subplots(figsize=figsize)
        fig.patch.set_facecolor(NAVY)
        ax.set_facecolor(NAVY)
        if not shots_df.empty and "x" in shots_df.columns:
            c = shots_df["xg"] if "xg" in shots_df.columns else 0.1
            sc = ax.scatter(shots_df["x"], shots_df["y"], c=c,
                            cmap="RdYlGn", vmin=0, vmax=0.7,
                            s=80, alpha=0.7, edgecolors="white", linewidths=0.3)
            plt.colorbar(sc, ax=ax, label="xG")
        ax.set_title(title, color=GOLD, fontsize=14)
        ax.set_xlim(60, 122); ax.set_ylim(0, 80)
        ax.tick_params(colors=MUTED)
        for sp in ax.spines.values(): sp.set_edgecolor("#2a4070")
        return fig
