"""
04_analysis.py
Manchester United Transfer Analysis System 2016-2026
ML Analysis:
  - Pearson correlation (PQS vs league outcomes)
  - Linear + OLS regression
  - Random Forest feature importance
  - XGBoost: squad quality → league finish prediction
  - K-Means clustering (player archetypes)
  - PCA (2D player space)
  - Cosine similarity (scouting — who should they have bought?)
  - Departed player verdict analysis

Run from: E:\\datas\\transfer_analysis\\
"""

import pandas as pd
import numpy as np
import os
import warnings
import joblib
warnings.filterwarnings("ignore")

from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score, mean_absolute_error
from sklearn.model_selection import cross_val_score, LeaveOneOut

try:
    import xgboost as xgb
    XGBOOST_OK = True
except ImportError:
    XGBOOST_OK = False
    print("  ⚠ xgboost not installed — using GradientBoosting as fallback")

SRC_DIR   = os.path.dirname(os.path.abspath(__file__))
BASE_DIR  = os.path.dirname(SRC_DIR)   # project root
PROC_DIR  = os.path.join(BASE_DIR, "data", "processed")
MODEL_DIR = os.path.join(BASE_DIR, "models")
os.makedirs(MODEL_DIR, exist_ok=True)

print("=" * 65)
print("  Manchester United Transfer Analysis — ML Analysis")
print("=" * 65)

# ── Load data ─────────────────────────────────────────────────────────────────
print("\n[1/7] Loading processed data...")

players       = pd.read_csv(os.path.join(PROC_DIR, "players_processed.csv"))
season_sum    = pd.read_csv(os.path.join(PROC_DIR, "season_summary.csv"))
departed_ana  = pd.read_csv(os.path.join(PROC_DIR, "departed_analysis.csv"))
pl_squad      = pd.read_csv(os.path.join(PROC_DIR, "pl_squad_summary.csv"))

print(f"  Players         : {len(players)} rows")
print(f"  Season summary  : {len(season_sum)} rows")
print(f"  Departed        : {len(departed_ana)} rows")
print(f"  PL squad data   : {len(pl_squad)} rows")

# ── 2. Pearson Correlation ────────────────────────────────────────────────────
print("\n[2/7] Pearson Correlation: PQS vs League Outcomes...")

corr_targets = {
    "pts":           "League Points",
    "pos":           "League Position (lower=better)",
    "gd":            "Goal Difference",
    "Transfer_Spend_M": "Transfer Spend (M EUR)",
}

corr_results = []
print(f"\n  {'Variable':<30} {'r':>8} {'p-value':>10} {'Sig':>6}")
print("  " + "-" * 58)

for col, label in corr_targets.items():
    if col not in season_sum.columns: continue
    valid = season_sum[["Avg_PQS", col]].dropna()
    if len(valid) < 4: continue
    r, p = stats.pearsonr(valid["Avg_PQS"], valid[col])
    sig  = "✓" if p < 0.05 else "-"
    print(f"  {label:<30} {r:>8.4f} {p:>10.4f} {sig:>6}")
    corr_results.append({
        "Variable":label, "Column":col,
        "Pearson_r":round(r,4), "p_value":round(p,4),
        "Significant": p < 0.05
    })

pd.DataFrame(corr_results).to_csv(
    os.path.join(PROC_DIR, "correlation_results.csv"), index=False)

# ── 3. Linear Regression (PQS → Points) ──────────────────────────────────────
print("\n[3/7] Linear Regression: PQS → League Outcomes...")

reg_results = []
for col, label in corr_targets.items():
    if col not in season_sum.columns: continue
    valid = season_sum[["Avg_PQS", col]].dropna()
    if len(valid) < 4: continue

    X = valid[["Avg_PQS"]].values
    y = valid[col].values
    model = LinearRegression().fit(X, y)
    y_pred = model.predict(X)
    r2 = r2_score(y, y_pred)

    season_sum[f"Pred_{col}"] = model.predict(
        season_sum[["Avg_PQS"]].fillna(0).values
    ).round(2)

    print(f"\n  {label}:")
    print(f"    Coef={model.coef_[0]:.4f}  Intercept={model.intercept_:.4f}  R²={r2:.4f}")
    print(f"    → 1 unit PQS increase = {model.coef_[0]:+.2f} {label}")

    reg_results.append({
        "Target":label, "Column":col,
        "Coefficient":round(model.coef_[0],4),
        "Intercept":round(model.intercept_,4),
        "R2":round(r2,4),
    })

pd.DataFrame(reg_results).to_csv(
    os.path.join(PROC_DIR, "regression_results.csv"), index=False)
season_sum.to_csv(os.path.join(PROC_DIR, "season_summary.csv"), index=False)

# ── 4. Random Forest — Feature Importance ────────────────────────────────────
print("\n[4/7] Random Forest: Feature Importance...")

feature_cols = [c for c in ["Goals_p90","Assists_p90","GA_p90",
                             "Minutes","MP","Starts"] if c in players.columns]
target_col   = "PQS"

rf_data = players[feature_cols + [target_col]].dropna()
X_rf = rf_data[feature_cols].values
y_rf = rf_data[target_col].values

rf = RandomForestRegressor(n_estimators=300, max_depth=6, random_state=42, n_jobs=-1)
rf.fit(X_rf, y_rf)

importance_df = pd.DataFrame({
    "Feature":   feature_cols,
    "Importance": rf.feature_importances_.round(4),
}).sort_values("Importance", ascending=False)

print(f"\n  {'Feature':<20} {'Importance':>12}  Bar")
print("  " + "-" * 50)
for _, row in importance_df.iterrows():
    bar = "█" * int(row["Importance"] * 50)
    print(f"  {row['Feature']:<20} {row['Importance']:>8.4f}  {bar}")

importance_df.to_csv(os.path.join(PROC_DIR, "feature_importance.csv"), index=False)
joblib.dump(rf, os.path.join(MODEL_DIR, "random_forest_pqs.pkl"))

# ── 5. XGBoost — Squad Quality → League Finish ───────────────────────────────
print("\n[5/7] XGBoost: Squad PQS → League Position...")

# Use PL all-teams squad data (200 club-season data points)
xi_path = os.path.join(PROC_DIR, "xi_features.csv")
if os.path.exists(xi_path):
    pl_squad = pd.read_csv(xi_path)
xgb_features = ["XI_xG","XI_xA","XI_Goals","XI_Assists",
                "XI_ProgActions","XI_DefActions","XI_SavePct","XI_PSxGNet"]
xgb_target   = "league_finish"

# club/season kept alongside so leave-one-out predictions can be traced back
# to a specific club-season afterward (needed for the Utd table below)
xgb_data = pl_squad[xgb_features + [xgb_target, "club", "season"]].dropna(
    subset=xgb_features + [xgb_target])
xgb_data = xgb_data[xgb_data[xgb_target] > 0].reset_index(drop=True)

X_xgb = xgb_data[xgb_features].values
y_xgb = xgb_data[xgb_target].values

print(f"  Training data: {len(xgb_data)} club-season rows")

def new_xgb_model():
    if XGBOOST_OK:
        return xgb.XGBRegressor(
            n_estimators=200, max_depth=4, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8, random_state=42, verbosity=0)
    return GradientBoostingRegressor(
        n_estimators=200, max_depth=4, learning_rate=0.05,
        subsample=0.8, random_state=42)

# Leave-one-out: each club-season is predicted once, by a model that never
# trained on it. Pooling all held-out predictions gives an honest MAE and
# R² — the only fair accuracy estimate on a dataset this small.
loo = LeaveOneOut()
y_pred_loo = np.zeros_like(y_xgb, dtype=float)
for train_idx, test_idx in loo.split(X_xgb):
    fold_model = new_xgb_model()
    fold_model.fit(X_xgb[train_idx], y_xgb[train_idx])
    y_pred_loo[test_idx] = fold_model.predict(X_xgb[test_idx])

mae_loo = mean_absolute_error(y_xgb, y_pred_loo)
r2_loo  = r2_score(y_xgb, y_pred_loo)

# Final model, fit on all 200 rows — this is the model saved and used live
# in the dashboard for counterfactuals. Its own fit is NOT used to report
# accuracy: scoring it against its own training data is in-sample and
# overstates how good the model actually is.
xgb_model = new_xgb_model()
xgb_model.fit(X_xgb, y_xgb)
y_pred_xgb = xgb_model.predict(X_xgb)
r2_xgb     = r2_score(y_xgb, y_pred_xgb)

print(f"  XGBoost in-sample R² : {r2_xgb:.4f}  (fit to all data, not a fair accuracy estimate)")
print(f"  LOO R²               : {r2_loo:.4f}  (honest, held-out estimate)")
print(f"  LOO MAE              : {mae_loo:.2f} positions")
print(f"  Interpretation       : predicts finish within ±{mae_loo:.1f} places on a season never seen")

# Save model
model_name = "xgboost_finish_xi.pkl" if XGBOOST_OK else "gbm_finish_xi.pkl"
joblib.dump(xgb_model, os.path.join(MODEL_DIR, model_name))

# Man Utd actual vs predicted finish, using the leave-one-out predictions
# above (not the in-sample model) so the dashboard chart matches the
# honestly validated numbers reported in the thesis
print(f"\n  Man Utd actual vs LOO-predicted league finishes:")
xgb_data["Predicted_Finish"] = y_pred_loo.round(1)
utd_xgb_data = xgb_data[xgb_data["club"] == "Manchester United"].copy()

if len(utd_xgb_data) > 0:
    utd_xgb_data["Actual_Finish"] = utd_xgb_data[xgb_target]
    print(utd_xgb_data[["season","Actual_Finish","Predicted_Finish"]].to_string(index=False))
    utd_xgb_data.to_csv(os.path.join(PROC_DIR, "utd_predicted_finishes.csv"), index=False)

# Save feature importance for XGBoost
xgb_imp = pd.DataFrame({
    "Feature":   xgb_features,
    "Importance": xgb_model.feature_importances_.round(4)
}).sort_values("Importance", ascending=False)
xgb_imp.to_csv(os.path.join(PROC_DIR, "xgb_feature_importance.csv"), index=False)

xgb_results = pd.DataFrame({
    "Model": [model_name], "R2_in_sample": [round(r2_xgb, 4)],
    "R2_LOO": [round(r2_loo, 4)], "LOO_MAE": [round(mae_loo, 4)],
    "N_Training": [len(xgb_data)]
})
xgb_results.to_csv(os.path.join(PROC_DIR, "xgb_results.csv"), index=False)

# ── 6. K-Means + PCA ──────────────────────────────────────────────────────────
print("\n[6/7] K-Means Clustering + PCA...")

cluster_cols = [c for c in ["Goals_p90","Assists_p90","GA_p90","PQS"]
                if c in players.columns]
cluster_data = players[["Player","Season","Position"] + cluster_cols].dropna().copy()

X_clust = cluster_data[cluster_cols].values
scaler  = StandardScaler()
X_scaled = scaler.fit_transform(X_clust)

# Elbow method
inertias = []
for k in range(2, 9):
    km = KMeans(n_clusters=k, random_state=42, n_init=10)
    km.fit(X_scaled)
    inertias.append({"k":k, "inertia":km.inertia_})
pd.DataFrame(inertias).to_csv(os.path.join(PROC_DIR, "kmeans_elbow.csv"), index=False)

# Final clustering k=4
km4 = KMeans(n_clusters=4, random_state=42, n_init=10)
cluster_data["Cluster"] = km4.fit_predict(X_scaled)

# Label clusters by PQS
means = cluster_data.groupby("Cluster")["PQS"].mean().sort_values()
labels = {
    means.index[0]: "Low Impact",
    means.index[1]: "Solid Contributor",
    means.index[2]: "Key Player",
    means.index[3]: "Elite Performer",
}
cluster_data["Cluster_Label"] = cluster_data["Cluster"].map(labels)

print(f"\n  Player archetypes:")
for lbl in ["Low Impact","Solid Contributor","Key Player","Elite Performer"]:
    grp = cluster_data[cluster_data["Cluster_Label"]==lbl]
    top3 = grp.nlargest(3,"PQS")[["Player","Season","PQS"]].values
    print(f"\n  [{lbl}] — {len(grp)} player-seasons")
    for p in top3:
        print(f"    • {p[0]} ({p[1]}) PQS={p[2]:.3f}")

# PCA
pca   = PCA(n_components=2, random_state=42)
X_pca = pca.fit_transform(X_scaled)
cluster_data["PCA_1"] = X_pca[:,0].round(4)
cluster_data["PCA_2"] = X_pca[:,1].round(4)

ev = pca.explained_variance_ratio_
print(f"\n  PCA variance explained: PC1={ev[0]:.1%} PC2={ev[1]:.1%} (total={sum(ev):.1%})")

cluster_data.to_csv(os.path.join(PROC_DIR, "player_clusters.csv"), index=False)
joblib.dump(km4,    os.path.join(MODEL_DIR, "kmeans_k4.pkl"))
joblib.dump(scaler, os.path.join(MODEL_DIR, "cluster_scaler.pkl"))
joblib.dump(pca,    os.path.join(MODEL_DIR, "pca_model.pkl"))

# ── 7. Cosine Similarity — Scouting (who should they have bought?) ────────────
print("\n[7/7] Cosine Similarity: Scouting Analysis...")

from sklearn.metrics.pairwise import cosine_similarity

# For each departed player at their UTD level, find most similar PL players
# who were available in that season elsewhere

scout_cols = [c for c in ["Goals_p90","Assists_p90","GA_p90"] if c in players.columns]

dep_utd_players = pd.read_csv(
    os.path.join(PROC_DIR, "departed_all.csv") if
    os.path.exists(os.path.join(PROC_DIR,"departed_all.csv")) else
    os.path.join(BASE_DIR,"data","processed","departed_all.csv")
)

# Load PL all teams for comparison pool
pl_all = pd.read_csv(os.path.join(PROC_DIR, "pl_all_teams_performances.csv"))
pl_pool = pl_all[
    (~pl_all["club"].str.contains("Manchester United", na=False)) &
    (pl_all["appearances"] >= 10)
].copy()

scouting_results = []

# Look at key departed players who left in last 5 seasons
target_players = [
    "Marcus Rashford","Scott McTominay","Jadon Sancho",
    "Anthony Martial","Romelu Lukaku","Fred",
]

for player_name in target_players:
    dep_rows = dep_utd_players[
        (dep_utd_players["Player"]==player_name) &
        (dep_utd_players["Club_Type"]=="AT_UTD")
    ]
    if len(dep_rows) == 0: continue

    # Get avg stats at Utd
    avg_g90  = dep_rows["G90"].astype(float).mean()
    avg_a90  = dep_rows["A90"].astype(float).mean()
    avg_ga90 = dep_rows["GA90"].astype(float).mean()

    player_vec = np.array([[avg_g90, avg_a90, avg_ga90]])

    # Find similar players in PL pool
    pool_vals = pl_pool[["G90_est","A90_est","GA90_est"]].fillna(0).values
    if pool_vals.shape[0] == 0: continue

    sims = cosine_similarity(player_vec, pool_vals)[0]
    top_idx = sims.argsort()[-5:][::-1]

    for idx in top_idx:
        row = pl_pool.iloc[idx]
        scouting_results.append({
            "Target_Player":  player_name,
            "Target_GA90_utd": round(avg_ga90, 3),
            "Similar_Player": row["player_name"],
            "Similar_Club":   row["club"],
            "Similar_Season": row["season"],
            "Similar_GA90":   round(float(row["GA90_est"]), 3),
            "Cosine_Sim":     round(float(sims[idx]), 4),
        })

scouting_df = pd.DataFrame(scouting_results)
if len(scouting_df) > 0:
    scouting_df.to_csv(os.path.join(PROC_DIR, "scouting_alternatives.csv"), index=False)
    print(f"  ✅ scouting_alternatives.csv — {len(scouting_df)} rows")
    print(f"\n  Sample — alternatives to Marcus Rashford:")
    rashford = scouting_df[scouting_df["Target_Player"]=="Marcus Rashford"].head(3)
    print(rashford[["Similar_Player","Similar_Club","Similar_Season",
                    "Similar_GA90","Cosine_Sim"]].to_string(index=False))

# ── Final Summary ─────────────────────────────────────────────────────────────
print("\n" + "=" * 65)
print("  ANALYSIS COMPLETE")
print("=" * 65)
print(f"\n  Models saved to models/:")
for f in sorted(os.listdir(MODEL_DIR)):
    size = os.path.getsize(os.path.join(MODEL_DIR,f))/1024
    print(f"    {f:<35} {size:>8.1f} KB")

print(f"\n  Processed files:")
for f in sorted(os.listdir(PROC_DIR)):
    fp = os.path.join(PROC_DIR,f)
    if os.path.isfile(fp):
        size = os.path.getsize(fp)/1024
        print(f"    {f:<40} {size:>8.1f} KB")

print("\n  Key findings:")
top = corr_results[0] if corr_results else {}
if top:
    print(f"    Best PQS correlation: {top.get('Variable','')} r={top.get('Pearson_r','')}")
print(f"    XGBoost LOO R²: {r2_loo:.4f} (predicts finish within ±{mae_loo:.1f} places)")

elite = cluster_data[cluster_data["Cluster_Label"]=="Elite Performer"]
print(f"    Elite performers: {len(elite)} player-seasons identified")

print("\n  Next: Run 06_dashboard.py to launch the web app")
print("=" * 65)
