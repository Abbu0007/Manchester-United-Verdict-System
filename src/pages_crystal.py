"""pages_crystal.py - The Model, Market Explorer, Money Talks."""
from app_core import *
import plotly.graph_objects as go
import plotly.express as px

CLUB_SHORT = {
    "AFC Bournemouth":"Bournemouth","Arsenal FC":"Arsenal","Aston Villa":"Aston Villa",
    "Brentford FC":"Brentford","Brighton & Hove Albion":"Brighton","Burnley FC":"Burnley",
    "Cardiff City":"Cardiff","Chelsea FC":"Chelsea","Crystal Palace":"Crystal Palace",
    "Everton FC":"Everton","Fulham FC":"Fulham","Huddersfield Town":"Huddersfield",
    "Hull City":"Hull City","Ipswich Town":"Ipswich","Leeds United":"Leeds",
    "Leicester City":"Leicester","Liverpool FC":"Liverpool","Luton Town":"Luton",
    "Manchester City":"Man City","Manchester United":"Man Utd","Middlesbrough FC":"Middlesbrough",
    "Newcastle United":"Newcastle","Norwich City":"Norwich","Nottingham Forest":"Forest",
    "Sheffield United":"Sheff Utd","Southampton FC":"Southampton","Stoke City":"Stoke City",
    "Sunderland AFC":"Sunderland","Swansea City":"Swansea","Tottenham Hotspur":"Tottenham",
    "Watford FC":"Watford","West Bromwich Albion":"West Brom","West Ham United":"West Ham",
    "Wolverhampton Wanderers":"Wolves"}

def render_the_model():
    hero("Crystal Ball", 'Predictive <span class="r">Intelligence</span>',
         "Correlation analysis, xG feature importance and the XI finish model")
    corr = load_proc("correlation_results.csv")
    fi = load_proc("xgb_feature_importance.csv")
    utd_pred = load_proc("utd_predicted_finishes.csv")
    model = load_model()
    col1, col2 = st.columns(2)
    with col1:
        sh("PQS vs League Outcomes", "Pearson correlation across ten United seasons")
        cplot = corr.dropna(subset=["Pearson_r"]) if len(corr)>0 else corr
        if len(cplot)>0:
            fig = go.Figure(go.Bar(x=cplot["Pearson_r"], y=cplot["Variable"], orientation="h",
                    marker_color=[UTD_RED if abs(r)>0.5 else AMBER for r in cplot["Pearson_r"]],
                    text=cplot.apply(lambda r: f"r={r['Pearson_r']:.3f}  p={r['p_value']:.3f}", axis=1),
                    textposition="outside", textfont=dict(size=10, color=T()["muted"])))
            style_fig(fig, height=300, showlegend=False)
            fig.update_xaxes(title="Pearson r", range=[-1,1.2])
            st.plotly_chart(fig, width="stretch")
    with col2:
        sh("XI Feature Importance", "What actually drives league finish")
        if len(fi)>0:
            fig2 = go.Figure(go.Bar(x=fi["Importance"], y=fi["Feature"], orientation="h",
                    marker=dict(color=fi["Importance"],
                                colorscale=[[0,"rgba(138,138,153,0.27)"],[1,UTD_RED]], showscale=False)))
            style_fig(fig2, height=300, showlegend=False)
            st.plotly_chart(fig2, width="stretch")
    if len(utd_pred)>0:
        sh("Actual vs Predicted Finish", "Trained on 200 PL club-seasons, leave-one-out validated")
        fig3 = go.Figure()
        fig3.add_trace(go.Scatter(x=utd_pred["season"], y=utd_pred["Actual_Finish"],
                mode="lines+markers+text", name="Actual", line=dict(color=UTD_RED, width=2.5),
                marker=dict(size=10), text=utd_pred["Actual_Finish"].astype(int),
                textposition="top center", textfont=dict(size=11, color=T()["text"])))
        fig3.add_trace(go.Scatter(x=utd_pred["season"], y=utd_pred["Predicted_Finish"],
                mode="lines+markers", name="Predicted", line=dict(color=GOLD, width=2, dash="dot"),
                marker=dict(size=8, symbol="diamond")))
        style_fig(fig3, height=350, legend_h=True)
        fig3.update_yaxes(autorange="reversed", title="League position")
        st.plotly_chart(fig3, width="stretch")
    if model is not None:
        sh("Interactive Finish Predictor", "Set top-XI aggregates and the model returns the finish")
        c1,c2,c3,c4 = st.columns(4)
        with c1:
            xg = st.slider("XI expected goals", 15.0, 90.0, 45.0)
            xa = st.slider("XI expected assists", 10.0, 70.0, 32.0)
        with c2:
            g = st.slider("XI goals", 15, 95, 48)
            a = st.slider("XI assists", 10, 70, 34)
        with c3:
            prog = st.slider("XI progressive actions", 1000, 6000, 3200)
            defa = st.slider("XI defensive actions", 300, 1400, 750)
        with c4:
            sv = st.slider("Keeper save pct", 55.0, 85.0, 70.0)
            ps = st.slider("Keeper PSxG net", -10.0, 12.0, 1.0)
        pred = predict_finish(load_model(), np.array([[xg, xa, g, a, prog, defa, sv, ps]]))
        if pred is not None:
            tier_txt, tier_cls = tier_from_finish(pred)
            st.markdown(f"""<div class="impact"><div style="font-size:0.7rem;opacity:0.55;
                text-transform:uppercase;letter-spacing:0.12em;margin-bottom:8px;">
                Predicted league finish</div><div class="big">{ordinal(pred)}</div></div>""",
                unsafe_allow_html=True)
            st.markdown(f'<div class="tier {tier_cls}">{tier_txt}</div>', unsafe_allow_html=True)

def render_market_explorer():
    hero("Crystal Ball", 'The <span class="r">Market</span> United Shopped In',
         "Every transfer window 2016-2026 from the full Transfermarkt history")
    th = load_transfers()
    if len(th) == 0:
        info("transfer_history.csv not found in data/raw/kaggle."); return
    profiles_map = load_profiles()
    master = load_master()
    c1, c2 = st.columns([1, 2])
    with c1:
        sel = st.selectbox("Window", ["16/17","17/18","18/19","19/20","20/21",
                                       "21/22","22/23","23/24","24/25","25/26"], index=8)
    with c2:
        direction = st.radio("Direction",
            ["Into the Premier League","Out of the Premier League","United Only"], horizontal=True)
    paid_only = st.toggle("Paid transfers only", value=True)
    fb_season = f"20{sel[:2]}-20{sel[3:]}"
    pl_clubs = {CLUB_SHORT.get(c, c) for c in master[master["season"]==fb_season]["team_c"].unique()}
    w = th[th["season_name"]==sel].copy()
    if direction == "Into the Premier League":
        w = w[w["to_team_name"].isin(pl_clubs)]
    elif direction == "Out of the Premier League":
        w = w[(w["from_team_name"].isin(pl_clubs)) & (~w["to_team_name"].isin(pl_clubs))]
    else:
        w = w[(w["from_team_name"]=="Man Utd") | (w["to_team_name"]=="Man Utd")]
    w = w[w["transfer_type"] != "Return from loan"]
    if paid_only: w = w[w["transfer_fee"] > 0]
    w["player_id"] = w["player_id"].astype(str)
    w["Name"] = w["player_id"].map(profiles_map).fillna("Unknown")
    w["Fee_M"] = (w["transfer_fee"]/1e6).round(2)
    ratemap = master[master["season"]==fb_season].drop_duplicates("player").set_index("player")["rating"]
    w["Rating"] = w["Name"].map(ratemap)
    c1, c2, c3 = st.columns(3)
    mcard(c1, "Transfers Shown", f"{len(w):,}", sel)
    mcard(c2, "Market Volume", f"€{w['Fee_M'].sum():,.0f}M")
    utd_spent = SIGNINGS[SIGNINGS["Season"]==fb_season]["Fee_M"].sum()
    mcard(c3, "United Spent", f"€{utd_spent:.0f}M", "verified fees")
    sh("Biggest Moves of the Window")
    top5 = w.nlargest(5, "Fee_M")
    cols = st.columns(5)
    for i, (_, r) in enumerate(top5.iterrows()):
        dest_logo = team_logo(str(int(r["to_team_id"]))) if pd.notna(r.get("to_team_id")) else None
        perf = master[(master["player"]==r["Name"]) & (master["season"]==fb_season)]
        with cols[i]:
            if len(perf) > 0:
                st.markdown(fifa_card(perf.iloc[0], f"to {r['to_team_name']}", logo=dest_logo),
                            unsafe_allow_html=True)
            else:
                badge = (f'<img class="badge" src="{dest_logo}" referrerpolicy="no-referrer" '
                         f'onerror="this.style.display=\'none\'">' if dest_logo else "")
                st.markdown(f"""<div class="fifa-card"><div style="text-align:right;">{badge}</div>
                    {photo_html(r['Name'], r['player_id'])}
                    <div class="pname">{r['Name']}</div>
                    <div class="pclub">{r['from_team_name']} to {r['to_team_name']}</div></div>""",
                    unsafe_allow_html=True)
            st.markdown(f"""<div style="text-align:center;font-family:'JetBrains Mono',monospace;
                font-weight:800;color:#e0a800;margin-top:6px;">€{r['Fee_M']:.1f}M</div>""",
                unsafe_allow_html=True)
    if direction == "Into the Premier League":
        max_utd = SIGNINGS[SIGNINGS["Season"]==fb_season]["Fee_M"].max()
        if pd.notna(max_utd) and max_utd > 0:
            sh("Alternatives United Could Have Afforded",
               "Signed elsewhere that window for less than United's biggest fee")
            alt = w[(w["to_team_name"]!="Man Utd") & (w["Fee_M"]<=max_utd) & (w["Fee_M"]>0)
                    & (w["Rating"].notna())].nlargest(12, "Rating")
            st.dataframe(alt[["Name","from_team_name","to_team_name","Fee_M","transfer_type","Rating"]]
                         .rename(columns={"from_team_name":"From","to_team_name":"To",
                                          "Fee_M":"Fee (EUR M)","transfer_type":"Type"}),
                         width="stretch", height=360)
    sh("Full Window Ledger", f"{len(w):,} transfers")
    st.dataframe(w[["Name","from_team_name","to_team_name","Fee_M","transfer_type","Rating"]]
                 .sort_values("Fee_M", ascending=False)
                 .rename(columns={"from_team_name":"From","to_team_name":"To",
                                  "Fee_M":"Fee (EUR M)","transfer_type":"Type"}),
                 width="stretch", height=400)

def render_money_talks():
    hero("Crystal Ball", 'Bargains and <span class="r">Burned Millions</span>',
         "Fee paid versus quality delivered for every United signing 2016-2026")
    players = load_proc("players_processed.csv")
    pqs = players.groupby("Player")["PQS"].mean().reset_index()
    vfm = SIGNINGS.merge(pqs, on="Player", how="left")
    vfm["PQS"] = vfm["PQS"].fillna(0)
    vfm["VFM"] = np.where(vfm["Fee_M"]>0, vfm["PQS"]/(vfm["Fee_M"]/10), vfm["PQS"]*2).round(3)
    best = vfm.loc[vfm["VFM"].idxmax()]
    big = vfm[vfm["Fee_M"]>=40]
    worst = big.loc[big["VFM"].idxmin()]
    c1,c2,c3,c4 = st.columns(4)
    mcard(c1, "Total Invested", f"€{vfm['Fee_M'].sum():,.0f}M", "36 signings")
    mcard(c2, "Best Value", best["Player"], f"VFM {best['VFM']:.2f}", "pos")
    mcard(c3, "Worst Big Buy", worst["Player"], f"€{worst['Fee_M']:.0f}M for PQS {worst['PQS']:.2f}", "neg")
    mcard(c4, "Free Transfers", str(len(vfm[vfm["Fee_M"]==0])), "Zlatan, Cavani, Eriksen")
    sh("Fee vs Quality Delivered", "Top-left is a bargain, bottom-right is burned money")
    fig = px.scatter(vfm, x="Fee_M", y="PQS", color="Pos", text="Player",
                     color_discrete_map={"FW":UTD_RED,"MF":AMBER,"DF":BLUE,"GK":VIOLET},
                     size=np.maximum(vfm["Fee_M"], 8), size_max=34)
    fig.update_traces(textposition="top center", textfont=dict(size=9, color=T()["muted"]))
    style_fig(fig, height=470, legend_h=True)
    fig.update_xaxes(title="Fee (EUR M)"); fig.update_yaxes(title="Average PQS at United")
    st.plotly_chart(fig, width="stretch")
    col1, col2 = st.columns(2)
    with col1:
        sh("Best Value Signings")
        for _, r in vfm.nlargest(6, "VFM").iterrows():
            fee = "Free" if r["Fee_M"]==0 else f"€{r['Fee_M']:.0f}M"
            st.markdown(f"""<div style="display:flex;justify-content:space-between;align-items:center;
                background:{T()['card']};border:1.5px solid rgba(34,181,102,0.35);border-radius:11px;
                padding:10px 16px;margin-bottom:8px;">
                <div><span style="font-weight:800;">{r['Player']}</span>
                <span style="opacity:0.5;font-size:0.75rem;"> {r['Season']} · {fee}</span></div>
                <span class="chip chip-ok">VFM {r['VFM']:.2f}</span></div>""", unsafe_allow_html=True)
    with col2:
        sh("The Money Pits")
        for _, r in big.nsmallest(6, "VFM").iterrows():
            st.markdown(f"""<div style="display:flex;justify-content:space-between;align-items:center;
                background:{T()['card']};border:1.5px solid rgba(218,2,14,0.3);border-radius:11px;
                padding:10px 16px;margin-bottom:8px;">
                <div><span style="font-weight:800;">{r['Player']}</span>
                <span style="opacity:0.5;font-size:0.75rem;"> {r['Season']} · €{r['Fee_M']:.0f}M</span></div>
                <span class="chip chip-fail">PQS {r['PQS']:.2f}</span></div>""", unsafe_allow_html=True)
    sh("Complete Signing Ledger")
    st.dataframe(vfm.sort_values("VFM", ascending=False)
                 .rename(columns={"Fee_M":"Fee (EUR M)","PQS":"Avg PQS","VFM":"VFM Index"}),
                 width="stretch", height=400)
