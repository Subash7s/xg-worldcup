"""
data_loader.py
StatsBomb World Cup shot data loader with smart disk caching.
Loads WC 2018 & 2022 from the free StatsBomb open-data API.
"""
import sys, io
# Force UTF-8 output on Windows so Unicode characters don't crash the process
if sys.stdout and hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
if sys.stderr and hasattr(sys.stderr, 'buffer'):
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import os
import pickle
import threading
import numpy as np
import pandas as pd
from pathlib import Path

CACHE_DIR = Path(__file__).parent / "cache"
WC_COMPETITION_ID = 43          # FIFA World Cup
WC_SEASONS = {"2018": 3, "2022": 106}

# ── In-memory cache & loading state ───────────────────────────────────────────
_shots_cache: dict[str, pd.DataFrame] = {}
_loading_lock = threading.Lock()
_loading_status = {"status": "idle", "progress": 0, "message": "No data loaded yet."}


# ── Status helpers ─────────────────────────────────────────────────────────────
def get_loading_status() -> dict:
    with _loading_lock:
        return _loading_status.copy()


def _set_status(status: str, progress: int, message: str):
    with _loading_lock:
        _loading_status.update({"status": status, "progress": progress, "message": message})


def cache_path(year: str) -> Path:
    return CACHE_DIR / f"wc_shots_{year}.pkl"


def is_cached(year: str) -> bool:
    return cache_path(year).exists()


# ── Data loading ───────────────────────────────────────────────────────────────
def load_year(year: str, force: bool = False) -> pd.DataFrame:
    """Load shot data for one World Cup year; use disk cache when possible."""
    cp = cache_path(year)
    if not force and cp.exists():
        with open(cp, "rb") as f:
            df = pickle.load(f)
        print(f"[cache] WC {year}: {len(df):,} shots loaded from disk.")

        return df

    from statsbombpy import sb  # imported here so backend starts even without it

    season_id = WC_SEASONS[year]
    _set_status("loading", 5, f"Fetching WC {year} match list…")

    matches = sb.matches(competition_id=WC_COMPETITION_ID, season_id=season_id)
    total = len(matches)
    all_shots = []

    for idx, (_, match) in enumerate(matches.iterrows()):
        pct = 5 + int((idx / total) * 90)
        label = f"{match.get('home_team','?')} vs {match.get('away_team','?')}"
        _set_status("loading", pct, f"WC {year} — match {idx+1}/{total}: {label}")

        try:
            events = sb.events(match_id=int(match["match_id"]))
            shots  = events[events["type"] == "Shot"].copy()
            if shots.empty:
                continue

            shots["match_id"]   = int(match["match_id"])
            shots["tournament"] = f"FIFA World Cup {year}"
            shots["year"]       = int(year)
            shots["home_team"]  = str(match.get("home_team", ""))
            shots["away_team"]  = str(match.get("away_team", ""))
            shots["match_date"] = str(match.get("match_date", ""))
            shots["stage"]      = str(match.get("competition_stage", "Group Stage"))
            shots["home_score"] = int(match.get("home_score", 0))
            shots["away_score"] = int(match.get("away_score", 0))
            all_shots.append(shots)
        except Exception as exc:
            print(f"  ⚠ match {match.get('match_id')}: {exc}")

    if not all_shots:
        return pd.DataFrame()

    raw = pd.concat(all_shots, ignore_index=True)
    df  = _flatten(raw)

    CACHE_DIR.mkdir(exist_ok=True)
    with open(cp, "wb") as f:
        pickle.dump(df, f)

    _set_status("idle", 100, f"WC {year} ready — {len(df):,} shots cached.")
    print(f"[done] WC {year}: {len(df):,} shots saved -> {cp}")
    return df


def _flatten(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise nested StatsBomb columns -> clean flat DataFrame."""

    def _str(val):
        if isinstance(val, dict):
            return val.get("name", str(val))
        return str(val) if pd.notna(val) else ""

    # Coordinates
    if "location" in df.columns:
        df["x"] = df["location"].apply(lambda l: l[0] if isinstance(l, list) and len(l) >= 2 else np.nan)
        df["y"] = df["location"].apply(lambda l: l[1] if isinstance(l, list) and len(l) >= 2 else np.nan)

    if "shot_end_location" in df.columns:
        df["end_x"] = df["shot_end_location"].apply(lambda l: l[0] if isinstance(l, list) else np.nan)
        df["end_y"] = df["shot_end_location"].apply(lambda l: l[1] if isinstance(l, list) else np.nan)
        df["end_z"] = df["shot_end_location"].apply(lambda l: l[2] if isinstance(l, list) and len(l) > 2 else 0.0)

    # String columns (may come back as dicts)
    for col in ["player", "team", "shot_outcome", "shot_body_part", "shot_technique", "shot_type", "position"]:
        if col in df.columns:
            df[col] = df[col].apply(_str)

    # Binary goal flag
    df["goal"] = (df.get("shot_outcome", pd.Series(dtype=str)) == "Goal").astype(int)

    # Rename StatsBomb xG
    if "shot_statsbomb_xg" in df.columns:
        df = df.rename(columns={"shot_statsbomb_xg": "xg"})

    # Derived geometry
    if "x" in df.columns and "y" in df.columns:
        df["distance"] = np.sqrt((120 - df["x"]) ** 2 + (40 - df["y"]) ** 2)
        dx = (120 - df["x"]).clip(lower=0.1)
        dy = (df["y"] - 40).abs()
        df["angle"] = np.degrees(np.arctan(8 * dx / (dx ** 2 + dy ** 2 - 16))).clip(0, 90)

    # under_pressure → bool
    if "under_pressure" in df.columns:
        df["under_pressure"] = df["under_pressure"].fillna(False).astype(bool)

    return df


# ── Public API ─────────────────────────────────────────────────────────────────
def get_shots(year: str = None, team: str = None, player: str = None,
              match_id: int = None) -> pd.DataFrame:
    years = [year] if year else list(WC_SEASONS.keys())
    parts = []
    for yr in years:
        if yr in _shots_cache:
            parts.append(_shots_cache[yr])
    if not parts:
        return pd.DataFrame()
    df = pd.concat(parts, ignore_index=True)
    if team:
        df = df[df["team"] == team]
    if player:
        df = df[df["player"] == player]
    if match_id:
        df = df[df["match_id"] == int(match_id)]
    return df


def get_teams(year: str = None) -> list[str]:
    df = get_shots(year=year)
    return sorted(df["team"].unique().tolist()) if not df.empty else []


def get_players(year: str = None, team: str = None) -> list[str]:
    df = get_shots(year=year, team=team)
    return sorted(df["player"].unique().tolist()) if not df.empty else []


def get_matches(year: str = None, team: str = None) -> pd.DataFrame:
    df = get_shots(year=year, team=team)
    if df.empty:
        return pd.DataFrame()
    cols = ["match_id", "home_team", "away_team", "match_date", "stage",
            "home_score", "away_score", "tournament", "year"]
    avail = [c for c in cols if c in df.columns]
    return df[avail].drop_duplicates("match_id").sort_values("match_date")


def preload_all(force: bool = False):
    """Start background thread to load both World Cup years."""
    def _run():
        _set_status("loading", 0, "Starting World Cup data download…")
        for yr in WC_SEASONS:
            try:
                _shots_cache[yr] = load_year(yr, force=force)
            except Exception as exc:
                _set_status("error", 0, f"Error loading WC {yr}: {exc}")
                return
        _set_status("done", 100, "✅ Both World Cups loaded and ready!")

    t = threading.Thread(target=_run, daemon=True)
    t.start()
    return t


def try_load_from_cache():
    """On startup, load whatever is already on disk."""
    for yr in WC_SEASONS:
        if is_cached(yr) and yr not in _shots_cache:
            _shots_cache[yr] = load_year(yr)
