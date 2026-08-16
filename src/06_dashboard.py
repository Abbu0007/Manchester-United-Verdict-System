"""06_dashboard.py - entry point and router.
Run: python -m streamlit run src\\06_dashboard.py"""
import streamlit as st
st.set_page_config(page_title="UTD Transfer Intelligence", layout="wide",
                   initial_sidebar_state="expanded")

import app_core as C
import pages_story, pages_stats, pages_play, pages_crystal

with st.sidebar:
    cid = C.load_club_ids().get("manchester united")
    crest = (f'<img src="{C.team_logo(cid)}" style="width:34px;height:34px;object-fit:contain;" '
             f'referrerpolicy="no-referrer" onerror="this.style.display=\'none\'">' if cid else "")
    st.markdown(f"""<div style='padding:12px 0 10px 0;display:flex;align-items:center;gap:10px;'>
        {crest}<div><div style='font-size:1.25rem;font-weight:900;'>MUFC <span style='color:#DA020E;'>ANALYTICS</span></div>
        <div style='font-size:0.6rem;opacity:0.55;text-transform:uppercase;letter-spacing:0.14em;'>
        Transfer Intelligence System</div></div></div>""", unsafe_allow_html=True)

    st.session_state.light = st.toggle("Light theme", value=st.session_state.get("light", False))

    st.markdown('<div class="navsec">Chapter</div>', unsafe_allow_html=True)
    section = st.radio("sec", ["Story Mode","Stat Lab","Play Zone","Crystal Ball"],
                       label_visibility="collapsed")
    pages = {"Story Mode":   ["The Decade"],
             "Stat Lab":     ["United Squads","Squad DNA","The Departed","Season Rewind"],
             "Play Zone":    ["Player Search","Fantasy Pitch","Transfer Duel"],
             "Crystal Ball": ["The Model","Market Explorer","Money Talks"]}
    st.markdown('<div class="navsec">Screen</div>', unsafe_allow_html=True)
    page = st.radio("pg", pages[section], label_visibility="collapsed")

    st.markdown("---")
    st.markdown("""<div style='font-size:0.66rem;opacity:0.55;line-height:1.8;'>
        <strong>RESEARCH DATA</strong><br>170,710 player-seasons<br>14 leagues, 1992-2026<br>
        xG-era advanced metrics<br><br><strong>MODEL</strong><br>XGBoost on top-XI features<br>
        Leave-one-out validated<br><br><strong>SOURCES</strong><br>FBref, Transfermarkt, Kaggle</div>""",
        unsafe_allow_html=True)

C.inject_css()

if "player" in st.query_params:
    page = "Player Search"

ROUTES = {
    "The Decade":      pages_story.render_the_decade,
    "United Squads":   pages_stats.render_united_squads,
    "Squad DNA":       pages_stats.render_squad_dna,
    "The Departed":    pages_stats.render_the_departed,
    "Season Rewind":   pages_stats.render_season_rewind,
    "Player Search":   pages_play.render_player_search,
    "Fantasy Pitch":   pages_play.render_fantasy_pitch,
    "Transfer Duel":   pages_play.render_transfer_duel,
    "The Model":       pages_crystal.render_the_model,
    "Market Explorer": pages_crystal.render_market_explorer,
    "Money Talks":     pages_crystal.render_money_talks}
ROUTES[page]()

st.markdown("""<div style="text-align:center;padding:36px 0 16px 0;opacity:0.35;font-size:0.7rem;
    letter-spacing:0.1em;text-transform:uppercase;">Manchester United Transfer Analysis System ·
    2016-2026 · FBref · Transfermarkt · Kaggle</div>""", unsafe_allow_html=True)
