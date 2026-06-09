# ⚽ FIFA World Cup xG Model

> **Expected Goals (xG) Dashboard** built with real StatsBomb open data, XGBoost, FastAPI, and Streamlit.

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi)
![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-FF4B4B?logo=streamlit)
![XGBoost](https://img.shields.io/badge/XGBoost-Model-orange)
![Data](https://img.shields.io/badge/Data-StatsBomb_Open_Data-green)

---

## 🏆 What This Does

This project predicts **goal probability (xG)** for every shot taken at the **FIFA World Cup 2018 & 2022** using a trained XGBoost model on real StatsBomb shot data.

### Features
- 🎯 **Player Analysis** — Pick any player (Messi, Mbappe, Ronaldo) and see their shot map, xG timeline, and every shot they took
- 🗺️ **Interactive Shot Map** — Filter shots by team, player, outcome, body part, shot type, and xG range on a real football pitch
- 📊 **Match Analysis** — Select any match (e.g. Argentina vs France final) and see xG timeline, scoreboard, side-by-side shot maps, and player contributions
- 🥇 **Leaderboard** — Rank players by total xG, goals, xG overperformance, and more
- 🤖 **XGBoost Model** — Trained on 3,200+ real World Cup shots with AUC ~0.76

---

## 🗂️ Project Structure

```
xg_worldcup/
├── backend/                    ← FastAPI REST API
│   ├── main.py                 ← All API endpoints
│   ├── data_loader.py          ← StatsBomb data loading & caching
│   ├── xg_model.py             ← XGBoost model training & prediction
│   └── requirements.txt
│
├── frontend/                   ← Streamlit Dashboard
│   ├── app.py                  ← Home: Overview + Leaderboard
│   ├── api_client.py           ← HTTP calls to backend
│   ├── utils.py                ← Shared CSS, pitch drawing
│   ├── pages/
│   │   ├── 1_🎯_Player_Analysis.py
│   │   ├── 2_🗺️_Shot_Map.py
│   │   └── 3_📊_Match_Analysis.py
│   └── requirements.txt
│
├── start_backend.bat           ← Double-click to start backend (Windows)
├── start_frontend.bat          ← Double-click to start frontend (Windows)
└── README.md
```

---

## 🚀 Quick Start

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/xg-worldcup.git
cd xg-worldcup
```

### 2. Install dependencies

**Backend:**
```bash
cd backend
pip install -r requirements.txt
```

**Frontend:**
```bash
cd frontend
pip install -r requirements.txt
```

### 3. Start the backend (Terminal 1)
```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

### 4. Start the frontend (Terminal 2)
```bash
cd frontend
streamlit run app.py
```

### 5. Open in browser
- **App:** http://localhost:8501
- **API Docs:** http://localhost:8000/docs

### 6. Download World Cup Data
On first launch, click **"🔽 Download World Cup Data"** in the sidebar.
- Downloads real shot data from [StatsBomb Open Data](https://github.com/statsbomb/open-data)
- Takes ~3–5 minutes (one-time only, then cached forever)
- Covers all 128 matches from WC 2018 & 2022

---

## 🧠 Model Details

| Attribute | Value |
|-----------|-------|
| Algorithm | XGBoost (`XGBClassifier`) |
| Data | StatsBomb Open Data (WC 2018 + 2022) |
| Target | Binary: goal (1) or miss (0) |
| Metric | ROC-AUC ~0.76 |
| CV Strategy | 5-fold stratified |

### Features Used
| Feature | Importance |
|---------|-----------|
| Distance from goal | ⭐⭐⭐ Highest |
| Shot angle | ⭐⭐⭐ High |
| Body part (foot/head) | ⭐⭐ Medium |
| Shot technique | ⭐⭐ Medium |
| Shot type (open play/penalty/etc.) | ⭐ Lower |
| X/Y coordinates | ⭐ Lower |

---

## 📊 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Server health + model status |
| GET | `/api/competitions` | WC 2018 & 2022 info |
| GET | `/api/teams?year=2022` | Teams in a tournament |
| GET | `/api/players?year=2022&team=France` | Players for a team |
| GET | `/api/matches?year=2022&team=Argentina` | Matches |
| GET | `/api/shots?player=Lionel+Messi` | Filtered shot data |
| GET | `/api/leaderboard?metric=xg&top_n=20` | Player xG rankings |
| GET | `/api/team-stats?year=2022` | Team xG statistics |
| POST | `/api/predict` | Predict xG for a custom shot |

Full interactive docs at: **http://localhost:8000/docs**

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Data | StatsBomb Open Data via `statsbombpy` |
| Model | XGBoost + scikit-learn |
| Backend | FastAPI + Uvicorn |
| Frontend | Streamlit |
| Pitch Viz | mplsoccer + matplotlib |
| Charts | Plotly |

---

## 📌 Resume / Portfolio Points

- Trained XGBoost classifier on 3,200+ real World Cup shots from StatsBomb
- Built a full-stack ML application with FastAPI backend + Streamlit frontend
- Designed interactive shot maps using mplsoccer with StatsBomb coordinate system
- Evaluated model with ROC-AUC, Log-Loss, and Brier Score
- Implemented smart disk caching so 128 matches only download once
- Built 4-page dashboard with player, team, and match-level xG analysis

---

## 📜 Data License

Shot data provided by [StatsBomb](https://statsbomb.com/) under their [Open Data Agreement](https://github.com/statsbomb/open-data/blob/master/LICENSE.pdf). Free to use for personal/educational projects.

---

*Built as an AI & Data Science portfolio project.*
