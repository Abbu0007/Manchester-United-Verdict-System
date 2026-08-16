# Manchester United Transfer Analysis System

A data science project measuring the quality of Manchester United's transfer
decisions between 2016 and 2026 using position aware player ratings, league
adjusted career tracking, and a machine learning model that predicts league
finish from squad quality. Built as an undergraduate thesis project.

## What is in this repository

- `src/03_pipeline.py`, integrates six public data sources into one pipeline
- `src/04_analysis.py`, statistics and the XGBoost prediction model, leave one out validated
- `src/06_dashboard.py`, `app_core.py`, and the `pages_*.py` modules, the interactive Streamlit dashboard
- `data/processed/`, every generated dataset the dashboard reads from
- `models/`, the trained model files
- `assets/players/`, local player photographs

## Data this project depends on that is not included here

A few source files are too large for GitHub, or simply not needed once the
pipeline has already produced the processed data in this repository. If you
only want to run the dashboard, you do not need any of them, the dashboard
reads from `data/processed/` and `models/`, which are already included. You
only need the files below if you want to rerun the pipeline from scratch.

Put these files in `data/raw/kaggle/` inside the project folder:

- `database.sqlite`
- `player_performances.csv`
- `transfer_history.csv`
- `player_teammates_played_with.csv`
- `player_market_value.csv`
- `team_competitions_seasons.csv`
- `player_injuries.csv`

These come from the Kaggle dataset "Football Data from Transfermarkt" by
David Cariboo, available at
https://www.kaggle.com/datasets/davidcariboo/player-scores

Put this file directly in `data/raw/`:

- `players.csv`, the advanced statistics dataset covering one hundred and
  seventy thousand player seasons across fourteen leagues, provided as part
  of coursework. If you are rebuilding this project from a different source,
  see `src/03_pipeline.py` for the exact column names it expects.

## Setup

```bash
pip install --break-system-packages pandas numpy scipy scikit-learn xgboost joblib streamlit plotly openpyxl
```

## Running the dashboard

```bash
python3 -m streamlit run src/06_dashboard.py
```

## Rebuilding the data from scratch

Only needed if you have added or changed the raw source files above.

```bash
python3 src/03_pipeline.py
python3 src/04_analysis.py
```

## Method

Six public data sources are combined into a position aware rating system,
scoring goalkeepers on shot prevention, defenders on tackles and aerial
duels, midfielders on progression and chance creation, and forwards on
non penalty expected goals, rather than judging every position on goals
and assists. Departed players are tracked across fourteen leagues with
their output adjusted for the relative strength of the league they moved
to. A gradient boosted model, trained on two hundred Premier League club
seasons and validated one season at a time, predicts league finish from
squad quality to within roughly three places. The dashboard lets any
Manchester United squad from the last ten seasons be rebuilt inside its
real transfer budget, with every alternative signing priced at its actual
market value at the time.
