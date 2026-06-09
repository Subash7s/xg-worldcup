"""
main.py  ·  FastAPI backend — World Cup xG Model API
Run:  uvicorn main:app --host 0.0.0.0 --port 8000 --reload
"""

from __future__ import annotations
import pandas as pd
from fastapi import FastAPI, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional

import data_loader as dl
import xg_model as xgm

# ── App init ───────────────────────────────────────────────────────────────────
app = FastAPI(title="World Cup xG API", version="2.0.0", docs_url="/docs")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_model: dict | None = None


@app.on_event("startup")
async def startup():
    global _model
    dl.try_load_from_cache()          # load disk-cached data instantly
    _model = xgm.load()               # load pre-trained model if exists
    if _model is None:
        all_shots = _all_shots()
        if all_shots is not None and not all_shots.empty:
            _model = xgm.train(all_shots)


# ── Helpers ────────────────────────────────────────────────────────────────────
def _all_shots() -> pd.DataFrame | None:
    parts = list(dl._shots_cache.values())
    return pd.concat(parts, ignore_index=True) if parts else None


SHOT_COLS = [
    "x", "y", "end_x", "end_y", "end_z",
    "distance", "angle", "xg", "goal", "shot_outcome",
    "shot_body_part", "shot_technique", "shot_type",
    "minute", "period", "player", "team",
    "match_id", "tournament", "year", "stage",
    "home_team", "away_team", "match_date",
    "under_pressure", "home_score", "away_score",
]


# ── Health ─────────────────────────────────────────────────────────────────────
@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "cached": {yr: dl.is_cached(yr) for yr in dl.WC_SEASONS},
        "in_memory": {yr: yr in dl._shots_cache for yr in dl.WC_SEASONS},
        "model_ready": _model is not None,
        "model_auc": round(_model["cv_auc"], 4) if _model else None,
    }


@app.get("/api/loading-status")
def loading_status():
    return dl.get_loading_status()


# ── Data loading trigger ───────────────────────────────────────────────────────
@app.post("/api/load")
def trigger_load(background_tasks: BackgroundTasks, force: bool = False):
    background_tasks.add_task(dl.preload_all, force)
    return {"message": "Data loading started in background."}


@app.post("/api/train-model")
def trigger_train(background_tasks: BackgroundTasks):
    global _model
    def _do():
        global _model
        shots = _all_shots()
        if shots is not None and not shots.empty:
            _model = xgm.train(shots)
    background_tasks.add_task(_do)
    return {"message": "Model training started."}


# ── Metadata ───────────────────────────────────────────────────────────────────
@app.get("/api/competitions")
def competitions():
    return [
        {"id": yr, "name": f"FIFA World Cup {yr}",
         "season_id": sid, "cached": dl.is_cached(yr)}
        for yr, sid in dl.WC_SEASONS.items()
    ]


@app.get("/api/teams")
def teams(year: Optional[str] = None):
    return dl.get_teams(year=year)


@app.get("/api/players")
def players(year: Optional[str] = None, team: Optional[str] = None):
    return dl.get_players(year=year, team=team)


@app.get("/api/matches")
def matches(year: Optional[str] = None, team: Optional[str] = None):
    df = dl.get_matches(year=year, team=team)
    if df.empty:
        return []
    return df.to_dict(orient="records")


# ── Shots ──────────────────────────────────────────────────────────────────────
@app.get("/api/shots")
def shots(
    year:     Optional[str] = None,
    team:     Optional[str] = None,
    player:   Optional[str] = None,
    match_id: Optional[int] = None,
):
    df = dl.get_shots(year=year, team=team, player=player, match_id=match_id)
    if df.empty:
        return []
    cols = [c for c in SHOT_COLS if c in df.columns]
    return (
        df[cols]
        .dropna(subset=["x", "y"])
        .replace({float("nan"): None})
        .to_dict(orient="records")
    )


# ── Analytics ──────────────────────────────────────────────────────────────────
@app.get("/api/leaderboard")
def leaderboard(
    year:   Optional[str] = None,
    team:   Optional[str] = None,
    metric: str = "xg",
    top_n:  int = 20,
):
    df = dl.get_shots(year=year, team=team)
    if df.empty:
        return []

    agg_dict: dict = {"shots": ("goal", "count"), "goals": ("goal", "sum")}
    if "xg" in df.columns:
        agg_dict["xg"]         = ("xg", "sum")
        agg_dict["xg_per_shot"] = ("xg", "mean")
    agg = df.groupby(["player", "team"]).agg(**agg_dict).reset_index()
    if "xg" in agg.columns:
        agg["xg_diff"] = (agg["goals"] - agg["xg"]).round(2)
    valid_metric = metric if metric in agg.columns else "shots"
    return agg.sort_values(valid_metric, ascending=False).head(top_n).round(3).to_dict(orient="records")


@app.get("/api/team-stats")
def team_stats(year: Optional[str] = None):
    df = dl.get_shots(year=year)
    if df.empty:
        return []

    agg_dict: dict = {"shots": ("goal", "count"), "goals": ("goal", "sum")}
    if "xg" in df.columns:
        agg_dict["xg"] = ("xg", "sum")
    agg = df.groupby("team").agg(**agg_dict).reset_index()
    agg["conversion"] = (agg["goals"] / agg["shots"].clip(lower=1) * 100).round(1)
    if "xg" in agg.columns:
        agg["xg_diff"] = (agg["goals"] - agg["xg"]).round(2)
    return agg.sort_values("xg" if "xg" in agg.columns else "shots", ascending=False).round(3).to_dict(orient="records")


@app.get("/api/player-stats")
def player_stats(player: str, year: Optional[str] = None):
    df = dl.get_shots(year=year, player=player)
    if df.empty:
        return {}

    stats: dict = {
        "player":         player,
        "team":           df["team"].iloc[0] if "team" in df.columns else "",
        "tournament":     df["tournament"].iloc[0] if "tournament" in df.columns else "",
        "shots":          int(len(df)),
        "goals":          int(df["goal"].sum()),
        "conversion_pct": round(float(df["goal"].mean()) * 100, 1),
    }
    if "xg" in df.columns:
        stats["total_xg"]    = round(float(df["xg"].sum()), 3)
        stats["xg_per_shot"] = round(float(df["xg"].mean()), 3)
        stats["xg_diff"]     = round(float(df["goal"].sum() - df["xg"].sum()), 3)
    if "distance" in df.columns:
        stats["avg_distance"] = round(float(df["distance"].mean()), 1)
    if "shot_body_part" in df.columns:
        stats["body_part_counts"] = df["shot_body_part"].value_counts().to_dict()
    if "shot_outcome" in df.columns:
        stats["outcome_counts"] = df["shot_outcome"].value_counts().to_dict()
    return stats


# ── xG Predictor ──────────────────────────────────────────────────────────────
class ShotIn(BaseModel):
    x:              float = 105.0
    y:              float = 40.0
    distance:       float = 15.0
    angle:          float = 45.0
    minute:         int   = 60
    shot_body_part: str   = "Right Foot"
    shot_technique: str   = "Normal"
    shot_type:      str   = "Open Play"


@app.post("/api/predict")
def predict(shot: ShotIn):
    global _model
    if _model is None:
        shots = _all_shots()
        if shots is not None and not shots.empty:
            _model = xgm.train(shots)

    if _model:
        xg = xgm.predict(_model, shot.model_dump())
        return {"xg": round(xg, 4), "source": "xgboost_model",
                "model_auc": round(_model["cv_auc"], 4)}
    else:
        xg = xgm.fallback_xg(shot.distance, shot.angle)
        return {"xg": round(xg, 4), "source": "formula_fallback"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
