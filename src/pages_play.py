"""pages_play.py - Player Search (global), Fantasy Pitch, Transfer Duel."""
from app_core import *
import plotly.graph_objects as go

RADAR = {
    "GK": [("gk_clean_sheets","Clean Sheets",0),("gk_save_pct","Save Pct",0),
           ("gk_psxg_net","PSxG Net",0),("minutes","Minutes",0),("cards_yellow","Discipline",1)],
    "DF": [("tkl_int_p90","Tkl+Int/90",0),("aerials_won_pct","Aerial Pct",0),
           ("def_p90","Def Actions/90",0),("prog_p90","Progression/90",0),("errors","Errors",1)],
    "MF": [("prog_p90","Progression/90",0),("xg_assist_per90","xA/90",0),
           ("sca_per90","SCA/90",0),("tkl_int_p90","Tkl+Int/90",0),("minutes","Minutes",0)],
    "FW": [("npxg_per90","npxG/90",0),("sca_per90","SCA/90",0),
           ("goals_per90","Goals/90",0),("xg_assist_per90","xA/90",0),("minutes","Minutes",0)]}

def render_player_search():
    hero("Play Zone", 'Player <span class="r">Card Collection</span>',
         "Search 170,710 player-seasons across 14 leagues, 1992 to today")
    qp_player = st.query_params.get("player")
    q = st.text_input("Search any player, any era", value=qp_player or "",
                      placeholder="e.g. Cantona, Haaland, Ronaldinho, Buffon")
    if qp_player and st.button("Clear and browse"):
        st.query_params.clear(); st.rerun()
    if not q:
        master = load_master()
        sh("Best in Every Position", "Highest rated player-season in the ten-year PL dataset")
        cols = st.columns(4)
        for i, pos in enumerate(["GK","DF","MF","FW"]):
            sub = master[(master["pos_s"]==pos) & (master["minutes"]>=1500)]
            if len(sub)==0: continue
            best = sub.loc[sub["rating"].idxmax()]
            with cols[i]:
                st.markdown(fifa_card(best, f"{best['team']} · {season_short(best['season'])}"),
                            unsafe_allow_html=True)
        return
    allp = load_players_all()
    matches = allp[allp["player"].str.contains(q, case=False, na=False)]
    if len(matches)==0:
        info("No players found. Try a shorter query."); return
    names = sorted(matches["player"].unique())
    idx = names.index(qp_player) if qp_player in names else 0
    pick = st.selectbox("Select player", names, index=idx)
    pr = matches[matches["player"]==pick].sort_values("season")
    master = load_master()
    mhit = master[master["player"]==pick]
    best_season = pr.loc[pr["power_rating"].idxmax()] if pr["power_rating"].max()>0 else pr.iloc[-1]
    card_row = dict(best_season)
    card_row["rating"] = int(best_season["power_rating"]) if best_season["power_rating"]>0 else 60
    card_row["player_id"] = mhit.iloc[0]["player_id"] if len(mhit)>0 else None
    card_row["tkl_int_p90"] = (best_season["tackles_interceptions"]/best_season["minutes_90s"]
                               if best_season["minutes_90s"]>0 else 0)
    card_row["prog_p90"] = ((best_season["progressive_passes"]+best_season["progressive_carries"])
                            / best_season["minutes_90s"] if best_season["minutes_90s"]>0 else 0)
    col1, col2 = st.columns([1, 2])
    with col1:
        st.markdown(fifa_card(card_row, f"{best_season['team']} · {season_short(best_season['season'])}"),
                    unsafe_allow_html=True)
        info(f"<strong>Career in dataset:</strong> {pr['season'].nunique()} seasons · "
             f"{int(pr['games'].sum())} apps · {int(pr['goals'].sum())}G {int(pr['assists'].sum())}A · "
             f"{pr['league'].nunique()} leagues")
        pid = card_row.get("player_id")
        if pid:
            lv = load_latest_values().get(str(pid), 0)
            nat = load_national()
            caps = nat.loc[str(pid)] if len(nat)>0 and str(pid) in nat.index else None
            v1, v2 = st.columns(2)
            mcard(v1, "Market Value", f"€{lv/1e6:.1f}M" if lv>0 else "n/a")
            mcard(v2, "International", f"{int(caps['matches'])} caps" if caps is not None else "n/a",
                  f"{int(caps['goals'])} goals" if caps is not None else "")
    with col2:
        sh("Goals vs Expected Goals by Season", "Overperformance means finishing above chance quality")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=pr["season"], y=pr["goals"], name="Goals", marker_color=UTD_RED))
        fig.add_trace(go.Scatter(x=pr["season"], y=pr["xg"], name="xG", mode="lines+markers",
                                 line=dict(color=GOLD, width=2.2)))
        style_fig(fig, height=280, legend_h=True)
        st.plotly_chart(fig, width="stretch")
        sh("Season Focus", "Pick any season for its full stat line")
        opts = ["Overall (career)"] + [f"{r['season']} - {r['team']}" for _, r in pr.iterrows()]
        sel = st.selectbox("Season", opts)
        if sel == "Overall (career)":
            m90 = max(pr["minutes_90s"].sum(), 0.1)
            grid = [("Apps", f"{int(pr['games'].sum())}"), ("Minutes", f"{int(pr['minutes'].sum()):,}"),
                    ("Goals", f"{int(pr['goals'].sum())}"), ("Assists", f"{int(pr['assists'].sum())}"),
                    ("xG", f"{pr['xg'].sum():.1f}"), ("xA", f"{pr['xg_assist'].sum():.1f}"),
                    ("G/90", f"{pr['goals'].sum()/m90:.2f}"), ("Leagues", f"{pr['league'].nunique()}")]
        else:
            r = pr.iloc[opts.index(sel)-1]
            if r["pos_s"] == "GK":
                grid = [("Apps", f"{int(r['games'])}"), ("Minutes", f"{int(r['minutes']):,}"),
                        ("Clean Sheets", f"{int(r['gk_clean_sheets'])}"), ("Save Pct", f"{r['gk_save_pct']:.1f}"),
                        ("PSxG Net", f"{r['gk_psxg_net']:+.1f}"), ("Power", f"{int(r['power_rating'])}")]
            else:
                grid = [("Apps", f"{int(r['games'])}"), ("Minutes", f"{int(r['minutes']):,}"),
                        ("Goals", f"{int(r['goals'])}"), ("Assists", f"{int(r['assists'])}"),
                        ("xG", f"{r['xg']:.1f}"), ("xA", f"{r['xg_assist']:.1f}"),
                        ("npxG/90", f"{r['npxg_per90']:.2f}"), ("SCA/90", f"{r['sca_per90']:.2f}")]
        gcols = st.columns(4)
        for i, (l, v) in enumerate(grid):
            mcard(gcols[i % 4], l, v)
        tbl = pr[["season","team","league","games","minutes","goals","assists","xg","xg_assist",
                  "sca_per90","power_rating"]].rename(columns={
                  "season":"Season","team":"Team","league":"League","games":"Apps",
                  "minutes":"Min","goals":"G","assists":"A","xg":"xG","xg_assist":"xA",
                  "sca_per90":"SCA/90","power_rating":"Power"})
        st.dataframe(tbl, width="stretch", height=300)

def _pitch_figure(formation, squad, _unused=None):
    t = T()
    fig = go.Figure()
    fig.add_shape(type="rect", x0=0, y0=0, x1=100, y1=100, fillcolor=t["pitch"],
                  line=dict(color=t["pitchline"], width=2), layer="below")
    for y in [50]:
        fig.add_shape(type="line", x0=0, y0=y, x1=100, y1=y,
                      line=dict(color=t["pitchline"], width=1.5), layer="below")
    fig.add_shape(type="circle", x0=38, y0=41, x1=62, y1=59,
                  line=dict(color=t["pitchline"], width=1.5), layer="below")
    for y0, y1 in [(0,14),(86,100)]:
        fig.add_shape(type="rect", x0=26, y0=y0, x1=74, y1=y1,
                      line=dict(color=t["pitchline"], width=1.5), layer="below")
        fig.add_shape(type="rect", x0=38, y0=y0 if y0==0 else 94, x1=62,
                      y1=6 if y0==0 else 100,
                      line=dict(color=t["pitchline"], width=1.5), layer="below")
    xs, ys, texts, colors = [], [], [], []
    for i, (pos, x, y) in enumerate(FORMATIONS[formation]):
        xs.append(x); ys.append(y)
        r = squad.get(i)
        if r is not None:
            texts.append(f"<b>{r['player'].split()[-1]}</b><br>{int(r['rating'])} · €{r['value_eur']/1e6:.0f}M")
            colors.append(UTD_RED)
        else:
            texts.append(f"<b>+ {pos}</b><br>tap to fill")
            colors.append("rgba(255,255,255,0.25)")
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="markers+text", text=texts,
        textposition="bottom center", textfont=dict(size=10, color="#ffffff"),
        marker=dict(size=34, color=colors, line=dict(color="#ffffff", width=2)),
        hovertext=[f"Slot {i+1} ({p[0]})" for i, p in enumerate(FORMATIONS[formation])],
        hoverinfo="text"))
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        height=560, margin=dict(l=10,r=10,t=10,b=10), showlegend=False, clickmode="event+select")
    fig.update_xaxes(visible=False, range=[-3,103], fixedrange=True)
    fig.update_yaxes(visible=False, range=[-4,104], fixedrange=True)
    return fig

def render_fantasy_pitch():
    hero("Play Zone", 'Rebuild <span class="r">Manchester United</span>',
         "Same season, same budget, your decisions - could you have done better?")
    master = load_master()
    model = load_model()
    if model is None:
        info("Model not found. Run 03_pipeline.py then 04_analysis.py."); return
    seasons = sorted(master[master["team_c"]=="Manchester United"]["season"].unique())
    c1, c2 = st.columns(2)
    with c1: season = st.selectbox("Season", seasons, index=len(seasons)-1)
    with c2: formation = st.selectbox("Formation", list(FORMATIONS.keys()))
    budget = SIGNINGS[SIGNINGS["Season"]==season]["Fee_M"].sum() * 1e6
    sales_on = st.toggle("Sale proceeds add to budget (unused United starters count as sold)",
                         value=True)

    key = f"fp_{season}_{formation}"
    if st.session_state.get("fp_key") != key:
        st.session_state.fp_key = key
        st.session_state.fp_squad = {}
        st.session_state.fp_slot = 0
    squad = st.session_state.fp_squad
    utd = master[(master["team_c"]=="Manchester United") & (master["season"]==season)]
    top11 = utd.nlargest(11, "minutes")
    placed = {r["player"] for r in squad.values()}

    spent = sum(r["value_eur"] for r in squad.values() if r["team_c"] != "Manchester United")
    sold = top11[~top11["player"].isin(placed)]["value_eur"].sum() if sales_on else 0
    remaining = budget + sold - spent
    st.markdown(f"""<div class="budget-bar">
        <span style="font-weight:800;">BUDGET €{budget/1e6:.1f}M</span>
        <span style="opacity:0.6;"> (United's real {season} spend)</span><br>
        <span style="color:{'#189d55' if remaining>=0 else '#DA020E'};font-weight:800;font-size:1.15rem;">
        €{remaining/1e6:.1f}M available</span>
        <span style="opacity:0.6;"> · signings €{spent/1e6:.1f}M{f' · starter sales €{sold/1e6:.1f}M' if sales_on else ''}</span>
        </div>""", unsafe_allow_html=True)

    ev = st.plotly_chart(_pitch_figure(formation, squad, None), width="stretch",
                         on_select="rerun", selection_mode="points", key=f"pitch_{key}")
    try:
        pts = ev.selection.points
        if pts: st.session_state.fp_slot = int(pts[0]["point_index"])
    except Exception:
        pass

    slots = FORMATIONS[formation]
    labels = [f"Slot {i+1} - {p[0]}" + (f" ({squad[i]['player']})" if i in squad else " (empty)")
              for i, p in enumerate(slots)]
    slot = st.selectbox("Selected slot (or click a circle on the pitch)", range(11),
                        index=st.session_state.fp_slot, format_func=lambda i: labels[i])
    st.session_state.fp_slot = slot
    slot_pos = slots[slot][0]
    slot_budget = remaining + (squad[slot]["value_eur"] if slot in squad
                               and squad[slot]["team_c"] != "Manchester United" else 0)

    colA, colB = st.columns(2)
    with colA:
        sh(f"Keep a United {slot_pos}", f"{season} squad players are free - already owned")
        own = utd[(utd["pos_s"]==slot_pos) & (~utd["player"].isin(placed - ({squad[slot]["player"]} if slot in squad else set())))]
        own = own.sort_values("minutes", ascending=False)
        own_opts = ["-"] + [f"{r['player']} | {int(r['minutes']):,} min | R{r['rating']}"
                            for _, r in own.iterrows()]
        pick_own = st.selectbox("United players", own_opts, key=f"own_{key}_{slot}")
        if pick_own != "-":
            name = pick_own.split(" | ")[0]
            r = own[own["player"]==name].iloc[0]
            if slot not in squad or squad[slot]["player"] != name:
                st.session_state.fp_squad[slot] = r.to_dict(); st.rerun()
    with colB:
        sh(f"Sign a {slot_pos} from another club", "Priced at real market value that season")
        q = st.text_input("Search player", key=f"q_{key}_{slot}",
                          placeholder="e.g. Haaland, Van Dijk, Rice")
        pool = master[(master["season"]==season) & (master["pos_s"]==slot_pos)
                      & (master["team_c"]!="Manchester United") & (master["minutes"]>=450)].copy()
        pool = pool[~pool["player"].isin(placed - ({squad[slot]["player"]} if slot in squad else set()))]
        if q: pool = pool[pool["player"].str.contains(q, case=False, na=False)]
        pool = pool[pool["value_eur"] <= slot_budget].sort_values("rating", ascending=False).head(60)
        buy_opts = ["-"] + [f"{r['player']} | {r['team']} | R{r['rating']} | €{r['value_eur']/1e6:.1f}M"
                            for _, r in pool.iterrows()]
        pick_buy = st.selectbox("Affordable players", buy_opts, key=f"buy_{key}_{slot}")
        if pick_buy != "-":
            name = pick_buy.split(" | ")[0]
            r = pool[pool["player"]==name].iloc[0]
            if slot not in squad or squad[slot]["player"] != name:
                st.session_state.fp_squad[slot] = r.to_dict(); st.rerun()
    if slot in squad and st.button(f"Clear slot {slot+1}"):
        del st.session_state.fp_squad[slot]; st.rerun()

    if len(squad) == 11:
        df11 = pd.DataFrame(squad.values())
        pred = predict_finish(model, xi_features_from(df11))
        base_pred = predict_finish(model, xi_features_from(top11))
        if pred is not None and base_pred is not None:
            tier_txt, tier_cls = tier_from_finish(pred)
            delta = base_pred - pred
            dc = GREEN if delta > 0.05 else (UTD_RED if delta < -0.05 else T()["muted"])
            st.markdown(f"""<div class="impact">
                <div style="font-size:0.7rem;opacity:0.55;text-transform:uppercase;letter-spacing:0.12em;
                margin-bottom:8px;">If this was the Man United squad of {season}</div>
                <span class="big" style="opacity:0.5;">{ordinal(base_pred)}</span>
                <span class="arrow">&rarr;</span>
                <span class="big" style="color:{dc};">{ordinal(pred)}</span>
                <div style="margin-top:10px;font-weight:800;color:{dc};">
                {'+' if delta>0 else ''}{delta:.1f} positions vs the real squad ·
                XI rating {df11['rating'].mean():.0f}</div></div>""", unsafe_allow_html=True)
            st.markdown(f'<div class="tier {tier_cls}">{tier_txt}</div>', unsafe_allow_html=True)
        sh("Your XI")
        cols = st.columns(6)
        for i, (idx_s, r) in enumerate(sorted(squad.items())):
            with cols[i % 6]:
                own_tag = "OWN" if r["team_c"]=="Manchester United" else f"€{r['value_eur']/1e6:.0f}M"
                st.markdown(fifa_card(r, f"{r['team']} · {own_tag}"), unsafe_allow_html=True)
    else:
        info(f"<strong>{len(squad)}/11 placed.</strong> Fill every slot to unlock the prediction.")

def render_transfer_duel():
    hero("Play Zone", 'The <span class="r">Transfer Duel</span>',
         "Like-for-like: the incoming star inherits the outgoing player's minutes")
    master = load_master()
    model = load_model()
    if model is None:
        info("Model not found. Run the pipeline and analysis first."); return
    seasons = sorted(master[master["team_c"]=="Manchester United"]["season"].unique())
    s = st.selectbox("Season", seasons, index=len(seasons)-1)
    utd11 = master[(master["team_c"]=="Manchester United") & (master["season"]==s)].nlargest(11, "minutes")
    col_out, col_vs, col_in = st.columns([2,1,2])
    with col_out:
        out_name = st.selectbox("United starter OUT", sorted(utd11["player"]))
        out_row = utd11[utd11["player"]==out_name].iloc[0]
    with col_in:
        pool = master[(master["team_c"]!="Manchester United") & (master["season"]==s)
                      & (master["pos_s"]==out_row["pos_s"]) & (master["minutes"]>=900)].copy()
        pool["label"] = pool["player"] + " | " + pool["team"] + " | R" + pool["rating"].astype(str)
        in_label = st.selectbox(f"Alternative {out_row['pos_s']} IN", sorted(pool["label"]))
        in_row = pool[pool["label"]==in_label].iloc[0]
    club_ids = load_club_ids()
    utd_logo = team_logo(club_ids["manchester united"]) if "manchester united" in club_ids else None
    in_cid = club_ids.get(str(in_row["team_c"]).lower())
    c1, c2, c3 = st.columns([2,1,2])
    with c1: st.markdown(fifa_card(out_row, f"Manchester United · {season_short(s)}", logo=utd_logo),
                         unsafe_allow_html=True)
    with c2: st.markdown('<div style="padding-top:85px;"><div class="vs-circle">VS</div></div>',
                         unsafe_allow_html=True)
    with c3: st.markdown(fifa_card(in_row, f"{in_row['team']} · {season_short(s)}",
                         logo=team_logo(in_cid) if in_cid else None), unsafe_allow_html=True)
    win_in = in_row["rating"] > out_row["rating"]
    b1, _, b3 = st.columns([2,1,2])
    b1.markdown(f'<div class="{"lose-banner" if win_in else "win-banner"}">'
                f'{"OUTPERFORMED" if win_in else "WINNER"}</div>', unsafe_allow_html=True)
    b3.markdown(f'<div class="{"win-banner" if win_in else "lose-banner"}">'
                f'{"WINNER" if win_in else "OUTPERFORMED"}</div>', unsafe_allow_html=True)

    sh("Attribute Radar", f"Percentile among all PL {out_row['pos_s']}s, 2016-2026")
    metrics = RADAR[out_row["pos_s"]]
    pos_pool = master[master["pos_s"]==out_row["pos_s"]]
    def pct(row, c, inv):
        v = float((pos_pool[c] <= row[c]).mean() * 100)
        return 100 - v if inv else v
    theta = [l for _, l, _ in metrics]
    r_out = [pct(out_row, c, i) for c, _, i in metrics]
    r_in  = [pct(in_row, c, i) for c, _, i in metrics]
    t = T()
    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(r=r_out+[r_out[0]], theta=theta+[theta[0]], fill="toself",
            name=out_row["player"], line=dict(color=UTD_RED, width=2),
            fillcolor="rgba(218,2,14,0.15)"))
    fig.add_trace(go.Scatterpolar(r=r_in+[r_in[0]], theta=theta+[theta[0]], fill="toself",
            name=in_row["player"], line=dict(color=GOLD, width=2),
            fillcolor="rgba(224,168,0,0.13)"))
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", height=410,
            font=dict(family="Inter", color=t["muted"], size=12),
            legend=dict(orientation="h", y=1.12, font=dict(color=t["muted"])),
            polar=dict(bgcolor=t["plotbg"],
                       radialaxis=dict(range=[0,100], gridcolor=t["grid"], color=t["faint"]),
                       angularaxis=dict(gridcolor=t["grid"])))
    st.plotly_chart(fig, width="stretch")

    sh("Season Impact", "Incoming player's per-90 rates projected onto the outgoing player's minutes")
    base_pred = predict_finish(model, xi_features_from(utd11))
    proj = in_row.copy()
    m90 = out_row["minutes_90s"]
    for tot, p90 in [("xg","xg_per90"),("npxg","npxg_per90"),("xg_assist","xg_assist_per90"),
                     ("goals","goals_per90"),("assists","assists_per90")]:
        proj[tot] = in_row[p90] * m90
    scale = m90 / max(in_row["minutes_90s"], 0.1)
    for tot in ["progressive_passes","progressive_carries","tackles_interceptions","blocks"]:
        proj[tot] = in_row[tot] * scale
    proj["minutes"], proj["minutes_90s"] = out_row["minutes"], m90
    swapped = pd.concat([utd11[utd11["player"]!=out_name], pd.DataFrame([proj])], ignore_index=True)
    new_pred = predict_finish(model, xi_features_from(swapped))
    if base_pred is not None and new_pred is not None:
        delta = base_pred - new_pred
        dc = GREEN if delta > 0.05 else (UTD_RED if delta < -0.05 else T()["muted"])
        verdict = ("This swap improves United" if delta > 0.05 else
                   "This swap makes United worse" if delta < -0.05 else "Roughly neutral")
        st.markdown(f"""<div class="impact">
            <span class="big" style="opacity:0.5;">{ordinal(base_pred)}</span>
            <span class="arrow">&rarr;</span>
            <span class="big" style="color:{dc};">{ordinal(new_pred)}</span>
            <div style="margin-top:10px;font-weight:900;color:{dc};">{verdict}
            ({'+' if delta>0 else ''}{delta:.2f} positions)</div>
            <div style="margin-top:6px;font-size:0.76rem;opacity:0.55;">
            {in_row['player']} projected over {out_row['player']}'s {int(out_row['minutes']):,} minutes</div>
            </div>""", unsafe_allow_html=True)
