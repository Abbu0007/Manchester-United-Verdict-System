"""
03_pipeline.py
Manchester United Transfer Analysis System 2016-2026
Pipeline: merges all data sources, applies league quality weights,
calculates PQS, enriches with transfers/injuries/market values.

Run from: E:\\datas\\transfer_analysis\\
Output:   data\\processed\\  (multiple CSVs)
"""

import pandas as pd
import numpy as np
import os
import csv
from datetime import datetime

# ── Paths ────────────────────────────────────────────────────────────────────
# Script lives in src\ — go up one level to project root
SRC_DIR   = os.path.dirname(os.path.abspath(__file__))
BASE_DIR  = os.path.dirname(SRC_DIR)   # E:\datas\transfer_analysis\
RAW_DIR   = os.path.join(BASE_DIR, "data", "raw")
KAGGLE    = os.path.join(RAW_DIR,  "kaggle")
FBREF_DIR = os.path.join(RAW_DIR,  "fbref")
PROC_DIR  = os.path.join(BASE_DIR, "data", "processed")
os.makedirs(PROC_DIR, exist_ok=True)

print(f"  Project root : {BASE_DIR}")
print(f"  Processed dir: {PROC_DIR}")

print("=" * 65)
print("  Manchester United Transfer Analysis — Pipeline")
print("=" * 65)

# ── League quality coefficients ──────────────────────────────────────────────
# Based on UEFA country coefficients + academic studies
LEAGUE_QUALITY = {
    "Premier League":    1.00,
    "La Liga":           0.97,
    "Bundesliga":        0.89,
    "Serie A":           0.88,
    "Ligue 1":           0.74,
    "Eredivisie":        0.68,
    "Primeira Liga":     0.65,
    "Super Lig":         0.58,
    "Liga Argentina":    0.52,
    "Super League":      0.38,   # Chinese
    "Saudi Pro League":  0.35,
    "Liga MX":           0.45,
    "Belgian Pro League":0.62,
    "Scottish Prem":     0.55,
    "Default":           0.60,
}

# ── Man Utd season standings ──────────────────────────────────────────────────
UTD_STANDINGS = {
    "2016-2017": {"pos": 6,  "pts": 69,  "gf": 54, "ga": 29, "gd":  25},
    "2017-2018": {"pos": 2,  "pts": 81,  "gf": 68, "ga": 28, "gd":  40},
    "2018-2019": {"pos": 6,  "pts": 66,  "gf": 65, "ga": 54, "gd":  11},
    "2019-2020": {"pos": 3,  "pts": 66,  "gf": 66, "ga": 36, "gd":  30},
    "2020-2021": {"pos": 2,  "pts": 74,  "gf": 73, "ga": 44, "gd":  29},
    "2021-2022": {"pos": 6,  "pts": 58,  "gf": 57, "ga": 57, "gd":   0},
    "2022-2023": {"pos": 3,  "pts": 75,  "gf": 58, "ga": 43, "gd":  15},
    "2023-2024": {"pos": 8,  "pts": 60,  "gf": 42, "ga": 58, "gd": -16},
    "2024-2025": {"pos": 15, "pts": 42,  "gf": 43, "ga": 73, "gd": -30},
    "2025-2026": {"pos": 3,  "pts": 69,  "gf": 57, "ga": 46, "gd":  11},
}

# Season name converter: "2016-2017" → "16/17"
def season_to_kaggle(s):
    parts = s.split("-")
    return f"{parts[0][2:]}/{parts[1][2:]}"

def kaggle_to_fbref(s):
    """16/17 → 2016-2017"""
    y1, y2 = s.split("/")
    return f"20{y1}-20{y2}"

# ── STEP 1: Load FBref Man Utd enriched data ─────────────────────────────────
print("\n[1/8] Loading FBref Man Utd squad data...")

# Fresh per-season FBref CSVs in raw/fbref are the preferred source of truth
import glob
season_csvs = sorted(glob.glob(os.path.join(FBREF_DIR, "fbref_*.csv")))
if season_csvs:
    fbref = pd.concat([pd.read_csv(f) for f in season_csvs], ignore_index=True)
    fbref.to_csv(os.path.join(PROC_DIR, "fbref_enriched_ALL.csv"), index=False)
    print(f"  Built from {len(season_csvs)} raw season CSVs")
else:
    fbref_path = os.path.join(PROC_DIR, "fbref_enriched_ALL.csv")
    if not os.path.exists(fbref_path):
        fbref_path = os.path.join(RAW_DIR, "fbref_ALL_SEASONS.csv")
    fbref = pd.read_csv(fbref_path)
fbref.columns = fbref.columns.str.strip()

# Rename columns to standard names
col_map = {
    "Gls": "Goals", "Ast": "Assists", "G+A": "G_plus_A",
    "G-PK": "G_minus_PK", "Min": "Minutes",
}
fbref.rename(columns=col_map, inplace=True)

# Ensure numeric
num_cols = ["Goals","Assists","G_plus_A","G_minus_PK","Minutes",
            "MP","Starts","90s","PK","PKatt","CrdY","CrdR","Age"]
for c in num_cols:
    if c in fbref.columns:
        fbref[c] = pd.to_numeric(fbref[c], errors="coerce").fillna(0)

# Simplify position
def simplify_pos(pos):
    if pd.isna(pos): return "MF"
    p = str(pos).split(",")[0].split("/")[0].strip().upper()
    if p == "GK": return "GK"
    if p == "DF": return "DF"
    if p == "FW": return "FW"
    return "MF"

if "Pos" in fbref.columns:
    fbref["Position"] = fbref["Pos"].apply(simplify_pos)
elif "pos" in fbref.columns:
    fbref["Position"] = fbref["pos"].apply(simplify_pos)

# Per-90 stats
fbref["90s_calc"]     = fbref["Minutes"] / 90
fbref["Goals_p90"]    = (fbref["Goals"]     / fbref["90s_calc"]).replace([np.inf, -np.inf], 0).fillna(0).round(3)
fbref["Assists_p90"]  = (fbref["Assists"]   / fbref["90s_calc"]).replace([np.inf, -np.inf], 0).fillna(0).round(3)
fbref["GA_p90"]       = (fbref["G_plus_A"]  / fbref["90s_calc"]).replace([np.inf, -np.inf], 0).fillna(0).round(3)

print(f"  FBref rows loaded: {len(fbref)}")
print(f"  Seasons: {sorted(fbref['Season'].unique())}")

# ── STEP 2: Load departed players data ───────────────────────────────────────
print("\n[2/8] Loading departed players data...")

dep_path = os.path.join(PROC_DIR, "departed_all.csv")
departed = pd.read_csv(dep_path)

for c in ["Goals","Assists","GA90","Min","90s"]:
    if c in departed.columns:
        departed[c] = pd.to_numeric(departed[c], errors="coerce").fillna(0)

# Apply league quality adjustment to departed players
def get_league_quality(league):
    for k, v in LEAGUE_QUALITY.items():
        if k.lower() in str(league).lower():
            return v
    return LEAGUE_QUALITY["Default"]

departed["League_Quality"] = departed["League"].apply(get_league_quality)
departed["GA90_adj"] = (departed["GA90"] * departed["League_Quality"]).round(3)

print(f"  Departed players rows: {len(departed)}")
print(f"  Unique players: {departed['Player'].nunique()}")

# ── STEP 3: Load PL all-teams performance data ───────────────────────────────
print("\n[3/8] Loading PL all-teams performance data...")

pl_path = os.path.join(PROC_DIR, "pl_all_teams_performances.csv")
pl_all  = pd.read_csv(pl_path)

# The source file's 2024-25 league_finish is wrong for most clubs (checked
# against the real final Premier League table). Overridden here, once, before
# anything downstream (xi_features, pl_squad_summary, the XGBoost target) uses it.
FINISH_CORRECTION_2024_25 = {
    "Liverpool FC": 1, "Arsenal FC": 2, "Manchester City": 3, "Chelsea FC": 4,
    "Newcastle United": 5, "Aston Villa": 6, "Nottingham Forest": 7,
    "Brighton & Hove Albion": 8, "AFC Bournemouth": 9, "Brentford FC": 10,
    "Fulham FC": 11, "Crystal Palace": 12, "Everton FC": 13, "West Ham United": 14,
    "Manchester United": 15, "Wolverhampton Wanderers": 16, "Tottenham Hotspur": 17,
    "Leicester City": 18, "Ipswich Town": 19, "Southampton FC": 20,
}
mask_24_25 = pl_all["season"] == "24/25"
pl_all.loc[mask_24_25, "league_finish"] = pl_all.loc[mask_24_25, "club"].map(FINISH_CORRECTION_2024_25)

for c in ["goals","assists","appearances","league_finish"]:
    if c in pl_all.columns:
        pl_all[c] = pd.to_numeric(pl_all[c], errors="coerce").fillna(0)

print(f"  PL performance rows: {len(pl_all)}")
print(f"  Clubs: {pl_all['club'].nunique()}, Seasons: {pl_all['season'].nunique()}")

# ── STEP 4: Load Kaggle player profiles ──────────────────────────────────────
print("\n[4/8] Loading Kaggle player profiles...")

profiles_path = os.path.join(KAGGLE, "player_profiles.csv")
profiles = pd.read_csv(profiles_path, usecols=[
    "player_id","player_name","date_of_birth",
    "position","main_position","citizenship","height"
])
profiles["player_id"] = profiles["player_id"].astype(str)
print(f"  Profiles loaded: {len(profiles)}")

# ── STEP 5: Load transfer history ────────────────────────────────────────────
print("\n[5/8] Loading transfer history...")

transfers_path = os.path.join(KAGGLE, "transfer_history.csv")
transfers = pd.read_csv(transfers_path)
transfers["transfer_fee"] = pd.to_numeric(transfers["transfer_fee"], errors="coerce").fillna(0)
transfers["value_at_transfer"] = pd.to_numeric(transfers["value_at_transfer"], errors="coerce").fillna(0)

# Filter Man Utd transfers in our period
TARGET_SEASONS = {"16/17","17/18","18/19","19/20","20/21",
                  "21/22","22/23","23/24","24/25","25/26"}
# Transfermarkt short name "Man Utd" is how this file records the club
utd_to   = transfers[(transfers["to_team_name"]=="Man Utd") &
                     (transfers["season_name"].isin(TARGET_SEASONS))].copy()
utd_from = transfers[(transfers["from_team_name"]=="Man Utd") &
                     (transfers["season_name"].isin(TARGET_SEASONS))].copy()

print(f"  UTD incoming transfers: {len(utd_to)}")
print(f"  UTD outgoing transfers: {len(utd_from)}")

# Save transfer summaries
utd_transfers_all = pd.concat([
    utd_to.assign(direction="IN"),
    utd_from.assign(direction="OUT")
], ignore_index=True)
utd_transfers_all.to_csv(os.path.join(PROC_DIR, "utd_transfers.csv"), index=False)

# ── STEP 6: Load player injuries ─────────────────────────────────────────────
print("\n[6/8] Loading injury data...")

injuries_path = os.path.join(KAGGLE, "player_injuries.csv")
injuries = pd.read_csv(injuries_path)
injuries["days_missed"]  = pd.to_numeric(injuries["days_missed"],  errors="coerce").fillna(0)
injuries["games_missed"] = pd.to_numeric(injuries["games_missed"], errors="coerce").fillna(0)
injuries["player_id"]    = injuries["player_id"].astype(str)

# Aggregate injuries per player per season
injury_agg = injuries.groupby(["player_id","season_name"]).agg(
    total_injuries  = ("injury_reason", "count"),
    total_days_out  = ("days_missed",   "sum"),
    total_games_out = ("games_missed",  "sum"),
).reset_index()

print(f"  Injury records: {len(injuries)}")

# ── STEP 7: Load market values ────────────────────────────────────────────────
print("\n[7/8] Loading market values...")

mv_path = os.path.join(KAGGLE, "player_market_value.csv")
mv = pd.read_csv(mv_path)
mv["value"]     = pd.to_numeric(mv["value"],     errors="coerce").fillna(0)
mv["player_id"] = mv["player_id"].astype(str)

# Get peak market value per player
mv_peak = mv.groupby("player_id")["value"].max().reset_index()
mv_peak.columns = ["player_id","peak_market_value_eur"]

print(f"  Market value records: {len(mv)}")

# ── STEP 8: Build PQS and save all processed files ────────────────────────────
print("\n[8/8] Calculating PQS and building processed datasets...")

# --- 8a. FBref enriched with PQS ---
fbref_filtered = fbref[fbref["Minutes"] >= 450].copy()

def zscore_group(df, col, group_col="Position"):
    result = df[col].copy()
    for pos in df[group_col].unique():
        mask = df[group_col] == pos
        vals = df.loc[mask, col]
        std  = vals.std()
        if std > 0:
            result[mask] = (vals - vals.mean()) / std
        else:
            result[mask] = 0
    return result.round(4)

fbref_filtered["z_Goals_p90"]   = zscore_group(fbref_filtered, "Goals_p90")
fbref_filtered["z_Assists_p90"] = zscore_group(fbref_filtered, "Assists_p90")
fbref_filtered["z_GA_p90"]      = zscore_group(fbref_filtered, "GA_p90")

# Position-weighted PQS
WEIGHTS = {
    "FW": {"z_Goals_p90":0.50,"z_Assists_p90":0.20,"z_GA_p90":0.30},
    "MF": {"z_Goals_p90":0.20,"z_Assists_p90":0.35,"z_GA_p90":0.45},
    "DF": {"z_Goals_p90":0.10,"z_Assists_p90":0.20,"z_GA_p90":0.70},
    "GK": {"z_Goals_p90":0.05,"z_Assists_p90":0.05,"z_GA_p90":0.90},
}

def calc_pqs(row):
    w = WEIGHTS.get(row["Position"], WEIGHTS["MF"])
    return round(sum(row.get(m,0)*wt for m,wt in w.items()), 4)

fbref_filtered["PQS"] = fbref_filtered.apply(calc_pqs, axis=1)

# Merge with standings
standings_df = pd.DataFrame([
    {"Season": s, **v} for s, v in UTD_STANDINGS.items()
])
fbref_filtered = fbref_filtered.merge(standings_df, on="Season", how="left")

fbref_filtered.to_csv(os.path.join(PROC_DIR, "players_processed.csv"), index=False)
print(f"  ✅ players_processed.csv  — {len(fbref_filtered)} rows")

# --- 8b. Season summary ---
season_summary = fbref_filtered.groupby("Season").agg(
    Avg_PQS         = ("PQS",   "mean"),
    Max_PQS         = ("PQS",   "max"),
    Std_PQS         = ("PQS",   "std"),
    Squad_Size      = ("Player","count"),
    Avg_Goals_p90   = ("Goals_p90",   "mean"),
    Avg_Assists_p90 = ("Assists_p90", "mean"),
    Avg_GA_p90      = ("GA_p90",      "mean"),
).reset_index().round(4)

season_summary = season_summary.merge(standings_df, on="Season", how="left")

# Add transfer spend per season
spend = utd_to.groupby("season_name").agg(
    Transfer_Spend_EUR = ("transfer_fee","sum"),
    Num_Signings       = ("player_id","count"),
).reset_index()
spend["Season"] = spend["season_name"].apply(kaggle_to_fbref)
spend.drop("season_name", axis=1, inplace=True)
season_summary = season_summary.merge(spend, on="Season", how="left")
season_summary["Transfer_Spend_EUR"] = season_summary["Transfer_Spend_EUR"].fillna(0)
season_summary["Num_Signings"]       = season_summary["Num_Signings"].fillna(0)
season_summary["Transfer_Spend_M"]   = (season_summary["Transfer_Spend_EUR"] / 1_000_000).round(2)

season_summary.to_csv(os.path.join(PROC_DIR, "season_summary.csv"), index=False)
print(f"  ✅ season_summary.csv     — {len(season_summary)} rows")

# --- 8c. Departed players with league quality adjustment ---
# Calculate pre vs post UTD GA90 (league-adjusted)
dep_utd  = departed[departed["Club_Type"]=="AT_UTD"].copy()
dep_post = departed[departed["Club_Type"]=="POST_UTD"].copy()

dep_utd_agg = dep_utd.groupby("Player").agg(
    GA90_at_utd   = ("GA90",     "mean"),
    Mins_at_utd   = ("Min",      "sum"),
    Seasons_at_utd= ("Season",   "count"),
).reset_index()

dep_post_agg = dep_post.groupby("Player").agg(
    GA90_post_raw  = ("GA90",    "mean"),
    GA90_post_adj  = ("GA90_adj","mean"),
    Mins_post      = ("Min",     "sum"),
    Leagues_post   = ("League",  lambda x: ", ".join(x.unique()[:2])),
).reset_index()

dep_merged = dep_utd_agg.merge(dep_post_agg, on="Player", how="left")
dep_merged["GA90_delta"]     = (dep_merged["GA90_post_adj"] - dep_merged["GA90_at_utd"]).round(3)
dep_merged["GA90_delta_raw"] = (dep_merged["GA90_post_raw"] - dep_merged["GA90_at_utd"]).round(3)

def verdict(row):
    if pd.isna(row["GA90_post_adj"]): return "Retired/No Data"
    d = row["GA90_delta"]
    if d > 0.15:  return "CLUB FAILED PLAYER"
    if d > 0.05:  return "Slight Improvement"
    if d < -0.15: return "Player Issue"
    if d < -0.05: return "Slight Decline"
    return "Similar Output"

dep_merged["Verdict"] = dep_merged.apply(verdict, axis=1)
dep_merged = dep_merged.round(4)
dep_merged.to_csv(os.path.join(PROC_DIR, "departed_analysis.csv"), index=False)
print(f"  ✅ departed_analysis.csv  — {len(dep_merged)} rows")

# --- 8d. PL all-teams with squad PQS (for XGBoost) ---
# Aggregate per club per season
# Total cards combine yellows, second yellows and straight reds per squad
pl_all["cards_all"] = (pd.to_numeric(pl_all.get("yellow_cards",0), errors="coerce").fillna(0)
                       + pd.to_numeric(pl_all.get("second_yellow",0), errors="coerce").fillna(0)
                       + pd.to_numeric(pl_all.get("red_cards",0), errors="coerce").fillna(0))
pl_all["clean_sheets"] = pd.to_numeric(pl_all.get("clean_sheets",0), errors="coerce").fillna(0)

pl_squad = pl_all.groupby(["season","club","league_finish"]).agg(
    Total_Goals        = ("goals",        "sum"),
    Total_Assists      = ("assists",      "sum"),
    Squad_Goals_p90    = ("GA90_est",     "mean"),
    Squad_Depth        = ("appearances",  lambda x: (x>0).sum()),
    Top_Scorer_G       = ("goals",        "max"),
    Avg_GA90           = ("GA90_est",     "mean"),
    Total_Clean_Sheets = ("clean_sheets", "sum"),
    Total_Cards        = ("cards_all",    "sum"),
).reset_index().round(4)

pl_squad.to_csv(os.path.join(PROC_DIR, "pl_squad_summary.csv"), index=False)
print(f"  ✅ pl_squad_summary.csv   — {len(pl_squad)} rows")

# --- 8e. Save fixtures ---
fix_path = os.path.join(PROC_DIR, "fixtures_ALL.csv")
if not os.path.exists(fix_path):
    import shutil
    src = os.path.join(BASE_DIR, "data", "processed", "fixtures_ALL.csv")
    if os.path.exists(src):
        shutil.copy(src, fix_path)
print(f"  ✅ fixtures_ALL.csv       — already in processed/")

# --- 8f. Career data across ALL leagues for every player in the PL dataset ---
print("\n  Extracting all-league careers (this reads the full 154MB performance file)...")

# Transfermarkt competition ids mapped to league quality coefficients
DOMESTIC_LEAGUES = {
    "GB1":1.00,"ES1":0.97,"L1":0.89,"IT1":0.88,"FR1":0.74,"NL1":0.68,"PO1":0.65,
    "TR1":0.58,"BE1":0.62,"A1":0.55,"C1":0.55,"SC1":0.55,"GB2":0.55,"L2":0.50,
    "ES2":0.50,"IT2":0.48,"FR2":0.48,"RU1":0.52,"GR1":0.50,"UKR1":0.50,"MLS1":0.45,
    "SA1":0.35,"CSL":0.38,"BRA1":0.60,"MEX1":0.45,"DK1":0.50,"NO1":0.45,"SE1":0.45,
    "PL1":0.48,"KR1":0.40,"J1":0.45}
# Name keywords that mark cups, youth and continental rows to exclude
NON_LEAGUE = ("cup","pokal","copa","coupe","beker","champions","europa","conference",
              "uefa","youth","u17","u18","u19","u21","u23","play-off","playoff",
              "qualif","super cup","trophy","shield","friendly","supercopa","supercoppa",
              "trophee","jugend","supertaca","community")

career_ids = set(pl_all["player_id"].astype(str).unique()) | set(utd_transfers_all["player_id"].astype(str).unique())
chunks, kept = [], 0
perf_path = os.path.join(KAGGLE, "player_performances.csv")
for chunk in pd.read_csv(perf_path, chunksize=400_000, dtype={"player_id":str}):
    c = chunk[chunk["player_id"].isin(career_ids)].copy()
    name_l = c["competition_name"].astype(str).str.lower()
    c = c[~name_l.apply(lambda x: any(k in x for k in NON_LEAGUE))]
    chunks.append(c); kept += len(c)
careers = pd.concat(chunks, ignore_index=True)

# Attach league quality using the id map with a modest default for unknown leagues
careers["league_quality"] = careers["competition_id"].map(DOMESTIC_LEAGUES).fillna(0.55)
for col in ["goals","assists","nb_on_pitch","clean_sheets","goals_conceded",
            "yellow_cards","second_yellow_cards","direct_red_cards"]:
    careers[col] = pd.to_numeric(careers[col], errors="coerce").fillna(0)

# Per-90 estimates use the same 70-minutes-per-appearance proxy as the PL table
careers["est_90s"]    = (careers["nb_on_pitch"]*70/90).round(2)
careers["G90"]        = np.where(careers["est_90s"]>0, careers["goals"]/careers["est_90s"], 0).round(3)
careers["A90"]        = np.where(careers["est_90s"]>0, careers["assists"]/careers["est_90s"], 0).round(3)
careers["GA90"]       = (careers["G90"]+careers["A90"]).round(3)
careers["GA90_adj"]   = (careers["GA90"]*careers["league_quality"]).round(3)
careers["cs_rate"]    = np.where(careers["nb_on_pitch"]>0, careers["clean_sheets"]/careers["nb_on_pitch"], 0).round(3)
careers["conceded_pa"]= np.where(careers["nb_on_pitch"]>0, careers["goals_conceded"]/careers["nb_on_pitch"], 0).round(3)
careers["cards_all"]  = careers["yellow_cards"]+careers["second_yellow_cards"]+careers["direct_red_cards"]

# Attach display names from the profile table
name_map = dict(zip(profiles["player_id"].astype(str), profiles["player_name"]))
careers["name"] = careers["player_id"].map(name_map)

out_cols = ["player_id","name","season_name","competition_id","competition_name","team_name",
            "league_quality","nb_on_pitch","goals","assists","G90","A90","GA90","GA90_adj",
            "clean_sheets","goals_conceded","cs_rate","conceded_pa","cards_all"]
careers = careers[out_cols].rename(columns={"season_name":"season","competition_name":"competition",
            "team_name":"club","nb_on_pitch":"apps","goals_conceded":"conceded"})
careers.to_csv(os.path.join(PROC_DIR, "careers_all_leagues.csv"), index=False)
print(f"  ✅ careers_all_leagues.csv — {len(careers)} rows for {careers['player_id'].nunique()} players")

# --- 8g. Teacher dataset: PL master table, top-XI squad features, price table ---
print("\n  Building pl_master from players.csv (advanced xG dataset)...")
PC = {"Manchester Utd":"Manchester United","Newcastle Utd":"Newcastle United",
      "Newcastle United":"Newcastle United","Tottenham":"Tottenham Hotspur",
      "Tottenham Hotspur":"Tottenham Hotspur","Nott'ham Forest":"Nottingham Forest",
      "Nottingham Forest":"Nottingham Forest","West Ham":"West Ham United",
      "West Ham United":"West Ham United","Wolves":"Wolverhampton Wanderers",
      "Brighton":"Brighton & Hove Albion","West Brom":"West Bromwich Albion",
      "Sheffield Utd":"Sheffield United","Bournemouth":"AFC Bournemouth",
      "Arsenal":"Arsenal FC","Liverpool":"Liverpool FC","Chelsea":"Chelsea FC",
      "Everton":"Everton FC","Fulham":"Fulham FC","Burnley":"Burnley FC",
      "Watford":"Watford FC","Southampton":"Southampton FC","Brentford":"Brentford FC",
      "Middlesbrough":"Middlesbrough FC","Sunderland":"Sunderland AFC",
      "Huddersfield":"Huddersfield Town"}
MCOLS = ["player","team","season","league","power_rating","nationality","position","age",
         "games","games_starts","minutes","minutes_90s","goals","assists","xg","npxg",
         "xg_assist","goals_per90","assists_per90","xg_per90","npxg_per90","xg_assist_per90",
         "sca","sca_per90","gca","gca_per90","tackles","interceptions","tackles_interceptions",
         "blocks","clearances","errors","aerials_won","aerials_lost","aerials_won_pct",
         "progressive_passes","progressive_carries","passes_into_final_third","pass_xa",
         "cards_yellow","cards_red","touches_att_pen_area","take_ons_won","shots","shots_on_target",
         "gk_games","gk_minutes","gk_goals_against","gk_saves","gk_save_pct","gk_clean_sheets",
         "gk_clean_sheets_pct","gk_psxg","gk_psxg_net","gk_psxg_net_per90","gk_pens_saved"]
TARGET_FB = {"2016-2017","2017-2018","2018-2019","2019-2020","2020-2021",
             "2021-2022","2022-2023","2023-2024","2024-2025","2025-2026"}
pm = pd.read_csv(os.path.join(RAW_DIR, "players.csv"), usecols=MCOLS, low_memory=False)
pm = pm[(pm["league"]=="premier-league") & (pm["season"].isin(TARGET_FB))].copy()
pm["team_c"] = pm["team"].map(PC).fillna(pm["team"])
pm["pos_s"] = pm["position"].astype(str).str.split(",").str[0].str.strip()
for c in MCOLS:
    if c in ("player","team","season","league","nationality","position"): continue
    pm[c] = pd.to_numeric(pm[c].astype(str).str.replace(",",""), errors="coerce").fillna(0)
pm["tkl_int_p90"] = np.where(pm["minutes_90s"]>0, pm["tackles_interceptions"]/pm["minutes_90s"], 0)
pm["def_p90"] = np.where(pm["minutes_90s"]>0,
                         (pm["tackles_interceptions"]+pm["blocks"]+pm["clearances"])/pm["minutes_90s"], 0)
pm["prog_p90"] = np.where(pm["minutes_90s"]>0,
                          (pm["progressive_passes"]+pm["progressive_carries"])/pm["minutes_90s"], 0)
pm.to_csv(os.path.join(PROC_DIR, "pl_master.csv"), index=False)
print(f"  ✅ pl_master.csv — {len(pm)} rows, {pm['team_c'].nunique()} clubs")

# Top-11 by minutes per club-season aggregated into XI features for the finish model
FINISH_MAP = pl_all.groupby(["season","club"])["league_finish"].first().to_dict()
rows = []
for (t, s), g in pm.groupby(["team_c","season"]):
    xi = g.nlargest(11, "minutes")
    gk = xi[xi["pos_s"]=="GK"]
    gk = gk.iloc[0] if len(gk)>0 else g.nlargest(1, "gk_minutes").iloc[0]
    fin = FINISH_MAP.get((season_to_kaggle(s), t), np.nan)
    rows.append({"club":t, "season":s, "league_finish":fin,
        "XI_xG":xi["xg"].sum(), "XI_xA":xi["xg_assist"].sum(),
        "XI_Goals":xi["goals"].sum(), "XI_Assists":xi["assists"].sum(),
        "XI_ProgActions":xi["progressive_passes"].sum()+xi["progressive_carries"].sum(),
        "XI_DefActions":xi["tackles_interceptions"].sum()+xi["blocks"].sum(),
        "XI_SavePct":gk["gk_save_pct"], "XI_PSxGNet":gk["gk_psxg_net"]})
xi_df = pd.DataFrame(rows).round(3)
xi_df.to_csv(os.path.join(PROC_DIR, "xi_features.csv"), index=False)
print(f"  ✅ xi_features.csv — {len(xi_df)} club-seasons, {xi_df['league_finish'].notna().sum()} with finish")

# Market price per PL player-season from Kaggle valuations nearest July 1.
# Vectorized nearest-date join (merge_asof) instead of scanning all 900k+
# market value rows once per player-season — same result, seconds not minutes.
print("  Building player price table...")
import unicodedata as _ud
import re
def _norm(n):
    n = _ud.normalize("NFKD", str(n)).encode("ascii","ignore").decode()
    return re.sub(r"[^a-z]", "", n.lower()) if n else ""

names_clean = profiles["player_name"].astype(str).str.replace(r"\s*\(\d+\)\s*$", "", regex=True)
prof_ids = {}
for name, pid in zip(names_clean, profiles["player_id"].astype(str)):
    prof_ids.setdefault(_norm(name), pid)

mv["date"] = pd.to_datetime(mv["date_unix"], errors="coerce")
mv_valid = mv.dropna(subset=["date"])

pm_lookup = pm[["player","season"]].drop_duplicates().reset_index(drop=True)
pm_lookup["player_id"] = pm_lookup["player"].apply(lambda n: prof_ids.get(_norm(n), ""))
pm_lookup["ref_date"]  = pm_lookup["season"].apply(lambda s: pd.Timestamp(int(s[:4]), 7, 1))

# merge_asof requires both sides sorted by the join column
mv_sorted = mv_valid[["player_id","date","value"]].sort_values("date")
has_pid = pm_lookup[pm_lookup["player_id"] != ""].sort_values("ref_date")
no_pid  = pm_lookup[pm_lookup["player_id"] == ""].copy()
merged = pd.merge_asof(has_pid, mv_sorted, left_on="ref_date", right_on="date",
                        by="player_id", direction="nearest")
merged["value_eur"] = merged["value"].fillna(0.0)
no_pid["value_eur"] = 0.0
price_df = pd.concat([merged[["player","season","player_id","value_eur"]],
                       no_pid[["player","season","player_id","value_eur"]]], ignore_index=True)
price_df.to_csv(os.path.join(PROC_DIR, "player_prices.csv"), index=False)
print(f"  ✅ player_prices.csv — {len(price_df)} rows, "
      f"{(price_df['value_eur']>0).sum()} priced")

# ── Final Summary ─────────────────────────────────────────────────────────────
print("\n" + "=" * 65)
print("  PIPELINE COMPLETE")
print("=" * 65)
print(f"\n  Output files in data/processed/:")
for f in sorted(os.listdir(PROC_DIR)):
    fp   = os.path.join(PROC_DIR, f)
    if os.path.isfile(fp):
        size = os.path.getsize(fp) / 1024
        print(f"    {f:<40} {size:>8.1f} KB")

print(f"\n  Season summary (PQS vs League Position):")
print(season_summary[["Season","Avg_PQS","pos","pts","Transfer_Spend_M"]].to_string(index=False))
print("\n  Next: Run 04_analysis.py")
print("=" * 65)
