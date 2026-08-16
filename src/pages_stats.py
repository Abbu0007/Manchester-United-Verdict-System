"""pages_stats.py - United Squads, Squad DNA, The Departed, Season Rewind."""
from app_core import *
import plotly.graph_objects as go
import plotly.express as px

def _row_photo(name, master):
    hit = master[master["player"].str.lower()==str(name).lower()]
    pid = hit.iloc[0]["player_id"] if len(hit)>0 and hit.iloc[0]["player_id"] else None
    return photo_html(name, pid, 42)

def render_united_squads():
    hero("Stat Lab", 'Every <span class="r">United Squad</span>',
         "Complete rosters 2016-2026 with real minutes, and full United career totals")
    players = load_proc("players_processed.csv")
    master = load_master()
    view = st.radio("View", ["Season Roster","Player at United"], horizontal=True)

    if view == "Season Roster":
        sel = st.selectbox("Season", sorted(players["Season"].unique()))
        df = players[players["Season"]==sel].sort_values("PQS", ascending=False)
        top_g = df.loc[df["Goals"].idxmax()]; top_a = df.loc[df["Assists"].idxmax()]
        c1,c2,c3,c4 = st.columns(4)
        mcard(c1, "Squad Size", str(len(df)), "over 450 minutes")
        mcard(c2, "Top Scorer", top_g["Player"], f"{int(top_g['Goals'])} goals", "pos")
        mcard(c3, "Top Assister", top_a["Player"], f"{int(top_a['Assists'])} assists")
        mcard(c4, "Average Age", f"{df['Age'].mean():.1f}")
        sh("Season Standouts", "Highest PQS in this squad")
        for _, r in df.head(5).iterrows():
            st.markdown(f"""<div style="display:flex;align-items:center;gap:14px;background:{T()['card']};
                border:1px solid {T()['border']};border-radius:12px;padding:10px 16px;margin-bottom:8px;">
                {_row_photo(r['Player'], master)}<div style="flex:1;">
                <div style="font-weight:800;color:{T()['text']};"><a class="plink" target="_self"
                href="?player={qlink(r['Player'])}">{r['Player']}</a>
                <span style="opacity:0.55;font-weight:400;font-size:0.78rem;"> {r['Position']} · age {int(r['Age'])}</span></div>
                <div style="font-family:'JetBrains Mono',monospace;font-size:0.74rem;opacity:0.6;">
                {int(r['MP'])} apps · {int(r['Minutes']):,} min · {int(r['Goals'])}G {int(r['Assists'])}A</div></div>
                <div style="font-family:'JetBrains Mono',monospace;font-weight:900;font-size:1.2rem;color:#DA020E;">
                {r['PQS']:.2f}</div></div>""", unsafe_allow_html=True)
        sh("Full Roster")
        cols_show = [c for c in ["Player","Position","Age","MP","Starts","Minutes",
                                 "Goals","Assists","G_plus_A","CrdY","CrdR","PQS"] if c in df.columns]
        st.dataframe(df[cols_show].rename(columns={"Minutes":"Min","G_plus_A":"G+A"}),
                     width="stretch", height=520)
    else:
        pick = st.selectbox("Player", sorted(players["Player"].unique()))
        pr = players[players["Player"]==pick].sort_values("Season")
        tot_mp, tot_min = int(pr["MP"].sum()), int(pr["Minutes"].sum())
        tot_g, tot_a = int(pr["Goals"].sum()), int(pr["Assists"].sum())
        n90 = max(tot_min/90, 1)
        c1,c2,c3,c4,c5 = st.columns(5)
        mcard(c1, "Seasons", str(pr["Season"].nunique()),
              f"{pr['Season'].iloc[0]} to {pr['Season'].iloc[-1]}")
        mcard(c2, "Appearances", f"{tot_mp}", f"{int(pr['Starts'].sum())} starts")
        mcard(c3, "Minutes", f"{tot_min:,}")
        mcard(c4, "Goals + Assists", f"{tot_g}G {tot_a}A", f"{(tot_g+tot_a)/n90:.2f} per 90", "pos")
        mcard(c5, "Best PQS", f"{pr['PQS'].max():.2f}", f"avg {pr['PQS'].mean():.2f}")
        col1, col2 = st.columns([1, 2])
        with col1:
            hit = master[(master["player"].str.lower()==pick.lower())
                         & (master["team_c"]=="Manchester United")]
            if len(hit) > 0:
                st.markdown(fifa_card(hit.sort_values("rating").iloc[-1], "Manchester United"),
                            unsafe_allow_html=True)
        with col2:
            sh("Output by Season")
            fig = go.Figure()
            fig.add_trace(go.Bar(x=pr["Season"], y=pr["Goals"], name="Goals", marker_color=UTD_RED))
            fig.add_trace(go.Bar(x=pr["Season"], y=pr["Assists"], name="Assists", marker_color=GOLD))
            fig.add_trace(go.Scatter(x=pr["Season"], y=pr["PQS"], name="PQS", yaxis="y2",
                                     mode="lines+markers", line=dict(color=GREEN, width=2.2)))
            fig.update_layout(barmode="stack",
                              yaxis2=dict(overlaying="y", side="right", title="PQS", showgrid=False))
            style_fig(fig, height=320, legend_h=True)
            st.plotly_chart(fig, width="stretch")
        sh("Season-by-Season at United")
        cols_show = [c for c in ["Season","Position","Age","MP","Starts","Minutes",
                                 "Goals","Assists","G_plus_A","PQS"] if c in pr.columns]
        st.dataframe(pr[cols_show], width="stretch", height=320)

def render_squad_dna():
    hero("Stat Lab", 'Squad <span class="r">DNA</span>',
         "Player Quality Score distribution across ten United squads")
    players = load_proc("players_processed.csv")
    master = load_master()
    seasons = sorted(players["Season"].unique())
    sel = st.selectbox("Season", ["All Seasons"] + seasons)
    df = players if sel=="All Seasons" else players[players["Season"]==sel]
    col1, col2 = st.columns([1.1, 1])
    with col1:
        sh("Top Players by PQS")
        for _, r in df.nlargest(8, "PQS").iterrows():
            st.markdown(f"""<div style="display:flex;align-items:center;gap:14px;background:{T()['card']};
                border:1px solid {T()['border']};border-radius:12px;padding:10px 16px;margin-bottom:8px;">
                {_row_photo(r['Player'], master)}<div style="flex:1;">
                <div style="font-weight:800;color:{T()['text']};"><a class="plink" target="_self"
                href="?player={qlink(r['Player'])}">{r['Player']}</a>
                <span style="opacity:0.55;font-weight:400;font-size:0.78rem;"> {r['Season']} · {r['Position']}</span></div>
                <div style="font-family:'JetBrains Mono',monospace;font-size:0.74rem;opacity:0.6;">
                G90 {r.get('Goals_p90',0):.2f} · A90 {r.get('Assists_p90',0):.2f} · {int(r.get('Minutes',0)):,} mins</div></div>
                <div style="font-family:'JetBrains Mono',monospace;font-weight:900;font-size:1.25rem;color:#DA020E;">
                {r['PQS']:.2f}</div></div>""", unsafe_allow_html=True)
    with col2:
        sh("PQS by Position")
        fig = go.Figure()
        for pos, c in [("FW",UTD_RED),("MF",AMBER),("DF",BLUE),("GK",VIOLET)]:
            sub = df[df["Position"]==pos]["PQS"].dropna()
            if len(sub)>0: fig.add_trace(go.Box(y=sub, name=pos, marker_color=c, boxmean=True))
        style_fig(fig, height=420, showlegend=False)
        st.plotly_chart(fig, width="stretch")
    clusters = load_proc("player_clusters.csv")
    if len(clusters)>0 and "PCA_1" in clusters.columns:
        sh("Player Archetype Space", "K-Means clusters on two principal components")
        cmap = {"Elite Performer":UTD_RED,"Key Player":AMBER,"Solid Contributor":BLUE,
                "Low Impact":"rgba(136,136,144,0.47)"}
        fig = go.Figure()
        for lbl, c in cmap.items():
            sub = clusters[clusters["Cluster_Label"]==lbl]
            fig.add_trace(go.Scatter(x=sub["PCA_1"], y=sub["PCA_2"], mode="markers", name=lbl,
                    marker=dict(size=7, color=c, opacity=0.8),
                    customdata=sub[["Player","Season","PQS"]].values,
                    hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<br>PQS %{customdata[2]:.2f}<extra></extra>"))
        style_fig(fig, height=420, legend_h=True)
        st.plotly_chart(fig, width="stretch")
    sh("Goals vs Assists per 90", "Bubble size is minutes played")
    pdf = df.dropna(subset=["Goals_p90","Assists_p90"])
    fig = px.scatter(pdf, x="Goals_p90", y="Assists_p90", size="Minutes", color="Position",
                     color_discrete_map={"FW":UTD_RED,"MF":AMBER,"DF":BLUE,"GK":VIOLET},
                     hover_name="Player", size_max=38)
    style_fig(fig, height=420, legend_h=True)
    st.plotly_chart(fig, width="stretch")

def render_the_departed():
    hero("Stat Lab", 'The Players <span class="r">United Wasted</span>',
         "Before-vs-after output for 40 departures, adjusted for destination league quality")
    dep = load_proc("departed_analysis.csv")
    if len(dep) == 0:
        info("Run 03_pipeline.py first."); return
    verdicts = dep["Verdict"].value_counts()
    chipmap = {"CLUB FAILED PLAYER":"chip-fail","Slight Improvement":"chip-ok",
               "Similar Output":"chip-neu","Slight Decline":"chip-neu",
               "Player Issue":"chip-warn","Retired/No Data":"chip-neu"}
    cols = st.columns(min(len(verdicts),5))
    for i,(v,c) in enumerate(list(verdicts.items())[:5]):
        cols[i].markdown(f"""<div class="mcard" style="text-align:center;">
            <span class="chip {chipmap.get(v,'chip-neu')}">{v}</span>
            <div class="val" style="margin-top:10px;">{c}</div>
            <div class="sub">players</div></div>""", unsafe_allow_html=True)
    pdep = dep[dep["GA90_post_adj"].notna()].sort_values("GA90_delta", ascending=False)
    sh("Output at United vs After Leaving", "League-adjusted GA90 comparison")
    fig = go.Figure()
    fig.add_trace(go.Bar(name="At United", x=pdep["Player"], y=pdep["GA90_at_utd"],
                         marker_color="rgba(138,138,153,0.4)"))
    fig.add_trace(go.Bar(name="After (adjusted)", x=pdep["Player"], y=pdep["GA90_post_adj"],
            marker_color=[GREEN if d>0.05 else (UTD_RED if d<-0.05 else "#8a8a99")
                          for d in pdep["GA90_delta"]]))
    style_fig(fig, height=420, legend_h=True)
    fig.update_layout(barmode="group"); fig.update_xaxes(tickangle=-45, tickfont=dict(size=9))
    st.plotly_chart(fig, width="stretch")
    sh("GA90 Delta After Departure", "Positive bars mean the club failed the player")
    p2 = pdep.sort_values("GA90_delta")
    fig2 = go.Figure(go.Bar(x=p2["Player"], y=p2["GA90_delta"],
            marker_color=[GREEN if d>0 else UTD_RED for d in p2["GA90_delta"]],
            text=p2["GA90_delta"].apply(lambda x: f"{x:+.2f}"), textposition="outside",
            textfont=dict(size=9, color=T()["muted"])))
    style_fig(fig2, height=390, showlegend=False)
    fig2.update_xaxes(tickangle=-45, tickfont=dict(size=9))
    st.plotly_chart(fig2, width="stretch")
    sh("Player-by-Player Evidence")
    st.dataframe(dep[["Player","GA90_at_utd","GA90_post_adj","GA90_delta","Leagues_post","Verdict"]]
                 .sort_values("GA90_delta", ascending=False), width="stretch", height=420)

def render_season_rewind():
    hero("Stat Lab", 'Ten Years, <span class="r">One Story</span>',
         "Season-by-season results, squad quality and spending")
    season = load_proc("season_summary.csv")
    fixtures = load_proc("fixtures_ALL.csv")
    master = load_master()
    careers = load_proc("careers_all_leagues.csv")
    sel = st.selectbox("Season", sorted(season["Season"].unique(), reverse=True))
    row = season[season["Season"]==sel].iloc[0]
    spend_sel = SIGNINGS[SIGNINGS["Season"]==sel]["Fee_M"].sum()
    c1,c2,c3,c4 = st.columns(4)
    mcard(c1, "League Position", ordinal(row["pos"]))
    mcard(c2, "Points", f"{int(row['pts'])}")
    mcard(c3, "Avg PQS", f"{row['Avg_PQS']:.3f}", vclass="neg" if row["Avg_PQS"]<0 else "pos")
    mcard(c4, "Transfer Spend", f"€{spend_sel:.0f}M",
          f"{len(SIGNINGS[SIGNINGS['Season']==sel])} signings")
    fx = fixtures[fixtures["Season"]==sel].reset_index(drop=True) if len(fixtures)>0 else pd.DataFrame()
    if len(fx) > 0:
        col1, col2 = st.columns([1,2])
        with col1:
            sh("Results")
            vc = fx["Result"].value_counts()
            w,d,l = int(vc.get("W",0)), int(vc.get("D",0)), int(vc.get("L",0))
            fig = go.Figure(go.Bar(x=["Wins","Draws","Losses"], y=[w,d,l],
                    marker_color=[GREEN,AMBER,UTD_RED], text=[w,d,l], textposition="outside",
                    textfont=dict(size=14, color=T()["text"])))
            style_fig(fig, height=300, showlegend=False)
            st.plotly_chart(fig, width="stretch")
        with col2:
            sh("Goals For and Against per Match")
            fx["MW"] = range(1, len(fx)+1)
            fig2 = go.Figure()
            fig2.add_trace(go.Bar(x=fx["MW"], y=fx["GF"].astype(float), name="For",
                    marker_color=GREEN, customdata=fx["Opponent"],
                    hovertemplate="MW %{x} vs %{customdata}<br>GF %{y}<extra></extra>"))
            fig2.add_trace(go.Bar(x=fx["MW"], y=-fx["GA"].astype(float), name="Against",
                    marker_color=UTD_RED, customdata=fx["Opponent"],
                    hovertemplate="MW %{x} vs %{customdata}<br>GA %{y}<extra></extra>"))
            style_fig(fig2, height=300, legend_h=True)
            fig2.update_layout(barmode="relative"); fig2.update_xaxes(title="Matchweek")
            st.plotly_chart(fig2, width="stretch")
    s_sign = SIGNINGS[SIGNINGS["Season"]==sel]
    if len(s_sign) > 0:
        sh("Signings This Season", "Cards show United-season stats where available, else prior-club form")
        cols = st.columns(min(len(s_sign), 5))
        for i, (_, r) in enumerate(s_sign.iterrows()):
            hit = master[(master["player"].str.lower()==r["Player"].lower())
                         & (master["team_c"]=="Manchester United") & (master["season"]==sel)]
            with cols[i % 5]:
                fee_txt = "Free" if r["Fee_M"]==0 else f"€{r['Fee_M']:.1f}M"
                if len(hit) > 0:
                    st.markdown(fifa_card(hit.iloc[0], f"Manchester United {season_short(sel)}"),
                                unsafe_allow_html=True)
                else:
                    prior = _career_prior(careers, master, r["Player"], sel, r["Pos"])
                    if prior:
                        st.markdown(fifa_card(prior, prior["club_line"]), unsafe_allow_html=True)
                    else:
                        st.markdown(f"""<div class="fifa-card"><div class="pname">{r['Player']}</div>
                            <div class="pclub">{r['From']}</div></div>""", unsafe_allow_html=True)
                st.markdown(f"""<div style="text-align:center;font-family:'JetBrains Mono',monospace;
                    font-weight:800;color:{'#189d55' if r['Fee_M']==0 else '#e0a800'};margin-top:6px;">
                    {fee_txt}</div>""", unsafe_allow_html=True)

def _career_prior(careers, master, name, before_season, pos):
    if len(careers) == 0: return None
    rows = careers[(careers["name"].astype(str).apply(clean_name).str.lower()==name.lower())
                   & (careers["apps"]>=5)].copy()
    rows["yr"] = rows["season"].astype(str).str[:2].apply(lambda x: 2000+int(x) if x.isdigit() else 0)
    rows = rows[rows["yr"] < season_year(before_season)]
    if len(rows)==0: return None
    r = rows.sort_values("yr").iloc[-1]
    pos_pool = master[master["pos_s"]==pos]
    base = float((pos_pool["goals_per90"]+pos_pool["assists_per90"] <= r["GA90_adj"]).mean())
    return {"player": clean_name(r["name"]), "pos_s": pos, "player_id": str(r["player_id"]),
            "rating": int(np.clip(45+base*54, 40, 99)), "goals": r["goals"],
            "npxg_per90": r["G90"]*r["league_quality"], "sca_per90": 0,
            "xg_assist_per90": r["A90"]*r["league_quality"],
            "gk_clean_sheets": r.get("clean_sheets",0), "gk_save_pct": 0, "gk_psxg_net": 0,
            "tkl_int_p90": 0, "aerials_won_pct": 0, "prog_p90": 0,
            "club_line": f"{r['club']} - {r['competition']} {r['season']}"}
