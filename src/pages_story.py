"""pages_story.py - The Decade overview."""
from app_core import *
import plotly.graph_objects as go

def render_the_decade():
    hero("Manchester United 2016-2026, A Research Project",
         'Ten Years of Transfers, <span class="r">Decoded by Machine Learning</span>',
         "Squad quality, transfer decisions and league outcomes measured with xG-era analytics")

    season = load_proc("season_summary.csv")
    dep = load_proc("departed_analysis.csv")
    total_spend = SIGNINGS["Fee_M"].sum()
    n_failed = len(dep[dep["Verdict"].str.contains("CLUB FAILED", na=False)]) if len(dep)>0 else 0

    c1,c2,c3,c4 = st.columns(4)
    mcard(c1, "Total Transfer Spend", f"€{total_spend:,.0f}M", "36 verified signings")
    mcard(c2, "Best / Worst Finish", "2nd / 15th", "2017-18 and 2024-25")
    mcard(c3, "Departed Tracked", "40", "career paths followed")
    mcard(c4, "Club Failed Players", str(n_failed), "improved after leaving", "neg")

    if len(season) > 0:
        sh("Squad Quality vs League Performance",
           "Average PQS (position-weighted score) against points per season")
        fig = go.Figure()
        fig.add_trace(go.Bar(x=season["Season"], y=season["pts"], name="Points",
                marker_color=[UTD_RED if p<62 else "rgba(138,138,153,0.33)" for p in season["pts"]],
                opacity=0.9))
        fig.add_trace(go.Scatter(x=season["Season"], y=season["Avg_PQS"], name="Avg PQS",
                mode="lines+markers", line=dict(color=GOLD, width=2.5),
                marker=dict(size=8), yaxis="y2"))
        fig.update_layout(yaxis=dict(title="Points", range=[0,95]),
                          yaxis2=dict(title="Avg PQS", overlaying="y", side="right", showgrid=False))
        style_fig(fig, height=380, legend_h=True)
        st.plotly_chart(fig, width="stretch")

        col1, col2 = st.columns(2)
        with col1:
            sh("Transfer Spend per Season")
            spend = SIGNINGS.groupby("Season")["Fee_M"].sum().reset_index()
            fig2 = go.Figure(go.Bar(x=spend["Season"], y=spend["Fee_M"],
                    marker=dict(color=spend["Fee_M"], colorscale=[[0,"rgba(245,197,24,0.27)"],[1,UTD_RED]],
                                showscale=False),
                    text=spend["Fee_M"].apply(lambda x: f"€{x:.0f}M"), textposition="outside",
                    textfont=dict(size=10, color=T()["muted"])))
            style_fig(fig2, height=300, showlegend=False)
            fig2.update_yaxes(title="EUR millions")
            st.plotly_chart(fig2, width="stretch")
        with col2:
            sh("League Finish Trend")
            fig3 = go.Figure(go.Scatter(x=season["Season"], y=season["pos"], fill="tozeroy",
                    fillcolor="rgba(218,2,14,0.08)", line=dict(color=UTD_RED, width=2.5),
                    mode="lines+markers+text", text=season["pos"].astype(int),
                    textposition="top center", textfont=dict(size=11, color=T()["text"]),
                    marker=dict(size=9, color=UTD_RED)))
            style_fig(fig3, height=300, showlegend=False)
            fig3.update_yaxes(autorange="reversed", title="Position")
            st.plotly_chart(fig3, width="stretch")

    with st.expander("Research Methodology"):
        st.markdown("""
**Player Quality Score (PQS).** Per-90 output z-scored within position groups and combined with
position-specific weights, computed from FBref United squad data with real minutes.

**Position-aware ratings.** The 40-99 ratings use xG-era metrics per role: keepers on save
percentage, post-shot xG prevented and clean-sheet rate; defenders on tackles plus interceptions,
aerial duels, defensive actions and errors; midfielders on progressive actions, expected assists
and shot creation; forwards on non-penalty xG, shot creation and finishing.

**Finish prediction.** An XGBoost regressor maps eight top-XI aggregates (xG, xA, goals, assists,
progressive actions, defensive actions, keeper save percentage and PSxG net) to final league
position, trained on 200 Premier League club-seasons with leave-one-out validation.

**League quality adjustment.** Departed player output is scaled by destination-league
coefficients derived from UEFA rankings before any before-after comparison.""")
