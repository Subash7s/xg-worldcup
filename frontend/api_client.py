"""
api_client.py  ·  HTTP wrapper for the FastAPI backend
"""
import requests
import streamlit as st
from typing import Optional

BASE = "http://localhost:8000/api"
TIMEOUT = 15


def _get(path: str, params: dict = None):
    try:
        r = requests.get(f"{BASE}/{path}", params={k: v for k, v in (params or {}).items() if v is not None}, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Cannot reach the backend. Make sure `uvicorn main:app --port 8000` is running.")
        return None
    except Exception as e:
        st.error(f"API error ({path}): {e}")
        return None


def _post(path: str, payload: dict):
    try:
        r = requests.post(f"{BASE}/{path}", json=payload, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        st.error(f"API error ({path}): {e}")
        return None


def health():               return _get("health")
def loading_status():       return _get("loading-status")
def trigger_load():         return requests.post(f"{BASE}/load", timeout=5).json()
def trigger_train():        return requests.post(f"{BASE}/train-model", timeout=5).json()
def competitions():         return _get("competitions") or []
def teams(year=None):       return _get("teams",    {"year": year}) or []
def players(year=None, team=None): return _get("players", {"year": year, "team": team}) or []
def matches(year=None, team=None): return _get("matches", {"year": year, "team": team}) or []

def shots(year=None, team=None, player=None, match_id=None):
    return _get("shots", {"year": year, "team": team, "player": player, "match_id": match_id}) or []

def leaderboard(year=None, team=None, metric="xg", top_n=20):
    return _get("leaderboard", {"year": year, "team": team, "metric": metric, "top_n": top_n}) or []

def team_stats(year=None):  return _get("team-stats", {"year": year}) or []
def player_stats(player, year=None): return _get("player-stats", {"player": player, "year": year}) or {}

def predict_xg(shot: dict):
    return _post("predict", shot) or {"xg": 0.05, "source": "fallback"}
