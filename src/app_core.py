"""app_core.py - shared theme, data loaders, cards and helpers."""
import streamlit as st
import pandas as pd
import numpy as np
import os, re, base64, unicodedata, joblib, warnings
warnings.filterwarnings("ignore")
import plotly.graph_objects as go

SRC_DIR   = os.path.dirname(os.path.abspath(__file__))
BASE_DIR  = os.path.dirname(SRC_DIR)
PROC_DIR  = os.path.join(BASE_DIR, "data", "processed")
MODEL_DIR = os.path.join(BASE_DIR, "models")
KAGGLE    = os.path.join(BASE_DIR, "data", "raw", "kaggle")
RAW_DIR   = os.path.join(BASE_DIR, "data", "raw")
ASSETS    = os.path.join(BASE_DIR, "assets", "players")

UTD_RED="#DA020E"; GOLD="#e0a800"; GREEN="#22b566"; BLUE="#3b82f6"; AMBER="#f59e0b"; VIOLET="#8b5cf6"

XI_FEATURES = ["XI_xG","XI_xA","XI_Goals","XI_Assists",
               "XI_ProgActions","XI_DefActions","XI_SavePct","XI_PSxGNet"]

if "light" not in st.session_state: st.session_state.light = False

DARKT = dict(bg="#0a0a0d", side="#0d0d12", card="#111116", card2="#15151c",
             border="#232330", text="#eaeaef", muted="#8a8a99", faint="#5a5a68",
             grid="#1c1c28", plotbg="#111116", heroA="#1c0002", heroB="#38000a",
             heroC="#160010", heroBorder="#5a0008", eyebrow="#a05a5e", tagline="#b08a8d",
             pitch="#0d3d1e", pitchline="#1f6b3a")
LIGHTT = dict(bg="#faf6f0", side="#f2ece2", card="#ffffff", card2="#fdf9f3",
             border="#e3d9c8", text="#241f28", muted="#6d6458", faint="#9a9082",
             grid="#ece4d6", plotbg="#ffffff", heroA="#ffe8e6", heroB="#ffd6d2",
             heroC="#ffeadd", heroBorder="#f0b0ac", eyebrow="#c04a48", tagline="#96625f",
             pitch="#3e9e5c", pitchline="#66c584")

def T(): return LIGHTT if st.session_state.light else DARKT

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800;900&family=JetBrains+Mono:wght@400;700;800&display=swap');
html, body, [class*="css"] { font-family:'Inter',sans-serif; color:__TEXT__; }
.stApp { background:__BG__; }
[data-testid="stSidebar"] { background:__SIDE__; border-right:1px solid __BORDER__; }
[data-testid="stSidebar"] *, [data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label,
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
.stRadio label p, .stRadio [role="radiogroup"] label div p, .stCheckbox label p,
.stSelectbox label p, .stMultiSelect label p, .stSlider label p, .stTextInput label p,
[data-testid="stMetricLabel"], label, h1,h2,h3,h4,p,span,li { color:__TEXT__ !important; }
[data-testid="stHeader"] { background:rgba(0,0,0,0); }
#MainMenu, footer { visibility:hidden; }
.stTextInput input, [data-baseweb="select"] > div, .stNumberInput input,
[data-baseweb="base-input"], [data-baseweb="input"] {
    background:__CARD__ !important; border-color:__BORDER__ !important; color:__TEXT__ !important; }
[data-testid="stMarkdownContainer"] div { color:__TEXT__; }
a.plink { color:inherit; text-decoration:none; border-bottom:1px dotted rgba(218,2,14,0.5); }
a.plink:hover { color:#DA020E !important; }
[data-baseweb="select"] div, [data-baseweb="select"] span { color:__TEXT__ !important; }
[data-baseweb="popover"] [data-baseweb="menu"], [data-baseweb="popover"] ul[role="listbox"] {
    background:__CARD__ !important; }
[data-baseweb="popover"] li, [data-baseweb="popover"] li div { color:__TEXT__ !important; }
[data-baseweb="tag"] { background:rgba(218,2,14,0.14) !important; }
[data-baseweb="tag"] span { color:__TEXT__ !important; }
.stRadio input, .stCheckbox input { accent-color:#DA020E; }
.stSlider [data-baseweb="slider"] [role="slider"] { background:#DA020E !important; border-color:#DA020E !important; }
::selection { background:rgba(218,2,14,0.3); }

.hero { background:linear-gradient(120deg,__HEROA__ 0%,__HEROB__ 50%,__HEROC__ 100%);
    border:1px solid __HEROBORDER__; border-radius:18px; padding:28px 34px;
    margin-bottom:22px; position:relative; overflow:hidden; }
.hero::before { content:''; position:absolute; top:-60%; right:-4%; width:400px; height:400px;
    background:radial-gradient(circle, rgba(218,2,14,0.12) 0%, transparent 65%);
    animation:heroGlow 5s ease-in-out infinite; }
.hero h1 { font-size:2.1rem; font-weight:900; letter-spacing:-0.03em; margin:0; line-height:1.1; color:__TEXT__ !important; }
.hero .eyebrow { font-size:0.72rem; color:__EYEBROW__ !important; letter-spacing:0.15em;
    text-transform:uppercase; font-weight:700; margin-bottom:8px; }
.hero .tagline { font-size:0.86rem; color:__TAGLINE__ !important; margin-top:8px; }
.r { color:#DA020E !important; }

.mcard { background:__CARD__; border:1px solid __BORDER__; border-radius:13px;
    padding:16px 18px; position:relative; overflow:hidden; height:100%;
    box-shadow:0 1px 8px rgba(0,0,0,0.05); transition:transform .18s, border-color .18s; }
.mcard:hover { transform:translateY(-3px); border-color:rgba(218,2,14,0.5); }
.mcard::after { content:''; position:absolute; bottom:0; left:0; height:3px; width:100%;
    background:linear-gradient(90deg,#DA020E,transparent); }
.mcard .lbl { font-size:0.64rem; color:__FAINT__ !important; text-transform:uppercase;
    letter-spacing:0.13em; font-weight:700; margin-bottom:6px; }
.mcard .val { font-size:1.7rem; font-weight:800; color:__TEXT__ !important; line-height:1;
    font-family:'JetBrains Mono',monospace; }
.mcard .sub { font-size:0.72rem; margin-top:6px; color:__FAINT__ !important; }
.pos { color:#22b566 !important; } .neg { color:#e33 !important; }

.fifa-card { background:linear-gradient(165deg,__CARD2__ 0%,__CARD__ 60%);
    border:1.5px solid __BORDER__; border-radius:17px; padding:18px; text-align:center;
    position:relative; overflow:hidden; transition:transform .18s, border-color .18s, box-shadow .18s;
    box-shadow:0 2px 12px rgba(0,0,0,0.06); animation:fadeUp .4s ease both; }
.fifa-card:hover { transform:translateY(-4px); border-color:#DA020E;
    box-shadow:0 8px 24px rgba(218,2,14,0.18); }
.fifa-card::before { content:''; position:absolute; top:0; left:-80%; width:45%; height:100%;
    background:linear-gradient(105deg, transparent, rgba(255,255,255,0.07), transparent);
    transform:skewX(-18deg); pointer-events:none; }
.fifa-card:hover::before { animation:shine .8s ease; }
.fifa-card.gold { border-color:rgba(224,168,0,0.65); }
.fifa-card .rating { font-size:2.3rem; font-weight:900; font-family:'JetBrains Mono',monospace;
    line-height:1; color:__TEXT__ !important; }
.fifa-card .rating.gold-t { color:#e0a800 !important; }
.fifa-card .rating.red-t { color:#DA020E !important; }
.fifa-card .pos-tag { font-size:0.7rem; font-weight:800; letter-spacing:0.12em; color:__MUTED__ !important; }
.fifa-card .face-wrap { position:relative; width:84px; height:84px; margin:9px auto; }
.fifa-card .face-init { position:absolute; inset:0; border-radius:50%;
    border:3px solid __BORDER__; display:flex; align-items:center; justify-content:center;
    font-weight:900; font-size:1.4rem; opacity:0.5; color:__TEXT__ !important; }
.fifa-card img.face { position:absolute; inset:0; width:84px; height:84px; border-radius:50%;
    object-fit:cover; border:3px solid __BORDER__; background:__CARD2__; }
.fifa-card img.badge { width:26px; height:26px; object-fit:contain; }
.fifa-card .pname { font-size:0.98rem; font-weight:800; color:__TEXT__ !important; margin-top:2px; }
.fifa-card .pclub { font-size:0.68rem; color:__MUTED__ !important; margin-top:2px;
    text-transform:uppercase; letter-spacing:0.08em; }
.fifa-card .statrow { display:flex; justify-content:space-around; margin-top:12px;
    padding-top:11px; border-top:1px solid __BORDER__; }
.fifa-card .statrow .n { font-size:0.98rem; font-weight:800; color:__TEXT__ !important;
    font-family:'JetBrains Mono',monospace; }
.fifa-card .statrow .l { font-size:0.56rem; color:__FAINT__ !important; text-transform:uppercase;
    letter-spacing:0.1em; }

.chip { display:inline-block; font-size:0.66rem; font-weight:800; letter-spacing:0.07em;
    text-transform:uppercase; padding:4px 11px; border-radius:20px; }
.chip-fail { background:rgba(218,2,14,0.12); color:#DA020E !important; border:1px solid rgba(218,2,14,0.4); }
.chip-ok   { background:rgba(34,181,102,0.12); color:#189d55 !important; border:1px solid rgba(34,181,102,0.4); }
.chip-neu  { background:rgba(110,110,190,0.12); color:#7a7ac8 !important; border:1px solid rgba(110,110,190,0.35); }
.chip-warn { background:rgba(245,158,11,0.12); color:#d9880a !important; border:1px solid rgba(245,158,11,0.4); }

.tier { text-align:center; padding:16px; border-radius:14px; margin:13px 0;
    font-weight:900; font-size:1.28rem; letter-spacing:0.03em; animation:fadeUp .4s ease both; }
.tier-title { background:linear-gradient(90deg,rgba(245,197,24,0.15),rgba(245,197,24,0.25));
    border:2px solid #e0a800; color:#b8860b !important; animation:fadeUp .4s ease both, pulseGold 2.4s ease-in-out infinite; }
.tier-top4  { background:rgba(34,181,102,0.15); border:2px solid #22b566; color:#189d55 !important; }
.tier-euro  { background:rgba(59,130,246,0.13); border:2px solid #3b82f6; color:#2968d8 !important; }
.tier-mid   { background:rgba(136,136,136,0.14); border:2px solid __MUTED__; color:__MUTED__ !important; }
.tier-rel   { background:rgba(218,2,14,0.12); border:2px solid #DA020E; color:#DA020E !important; }

.sh { font-size:1.06rem; font-weight:800; color:__TEXT__ !important; margin:22px 0 3px 0;
    padding-left:12px; border-left:4px solid #DA020E; }
.sh-sub { font-size:0.74rem; color:__FAINT__ !important; margin:0 0 11px 16px; }
.vs-circle { width:60px; height:60px; border-radius:50%;
    background:radial-gradient(circle,rgba(218,2,14,0.13),__CARD__); border:2.5px solid #DA020E;
    display:flex; align-items:center; justify-content:center; font-weight:900;
    font-size:1.15rem; color:#DA020E !important; margin:auto; box-shadow:0 0 26px rgba(218,2,14,0.35); }
.win-banner { text-align:center; padding:10px; border-radius:11px; margin-top:9px;
    background:rgba(34,181,102,0.1); border:1.5px solid rgba(34,181,102,0.5);
    color:#189d55 !important; font-weight:900; font-size:0.95rem; letter-spacing:0.05em; }
.lose-banner { text-align:center; padding:10px; border-radius:11px; margin-top:9px;
    background:rgba(218,2,14,0.07); border:1.5px solid rgba(218,2,14,0.3);
    color:#c44 !important; font-weight:800; font-size:0.88rem; }
.impact { background:__CARD__; border:1.5px solid __BORDER__; border-radius:16px;
    padding:22px; text-align:center; margin-top:13px; box-shadow:0 2px 12px rgba(0,0,0,0.05);
    animation:fadeUp .4s ease both; }
.impact .big { font-size:2.7rem; font-weight:900; font-family:'JetBrains Mono',monospace;
    line-height:1; color:__TEXT__; }
.impact .arrow { font-size:1.4rem; margin:0 13px; color:__FAINT__ !important; }
.info-strip { background:__CARD2__; border:1px solid __BORDER__; border-radius:11px;
    padding:11px 15px; font-size:0.8rem; color:__MUTED__ !important; margin-bottom:13px; }
.info-strip strong { color:__TEXT__ !important; }
.budget-bar { background:__CARD__; border:1.5px solid __BORDER__; border-radius:13px;
    padding:14px 18px; margin:10px 0; font-family:'JetBrains Mono',monospace; }
.navsec { font-size:0.62rem; color:__FAINT__ !important; text-transform:uppercase;
    letter-spacing:0.16em; font-weight:800; margin:13px 0 4px 4px; }
div[data-testid="stExpander"] { background:__CARD__; border:1px solid __BORDER__; border-radius:12px; }
div[data-testid="stDataFrame"] { border-radius:12px; overflow:hidden; border:1px solid __BORDER__; }
.js-plotly-plot .plotly .modebar { display:none !important; }
@keyframes fadeUp { from { opacity:0; transform:translateY(12px); } to { opacity:1; transform:none; } }
@keyframes heroGlow { 0%,100% { opacity:0.55; } 50% { opacity:1; } }
@keyframes shine { from { left:-80%; } to { left:130%; } }
@keyframes pulseGold { 0%,100% { box-shadow:0 0 0 rgba(245,197,24,0); } 50% { box-shadow:0 0 24px rgba(245,197,24,0.35); } }
</style>
"""

def inject_css():
    css, t = CSS, T()
    for k, v in [("__BG__",t["bg"]),("__SIDE__",t["side"]),("__CARD__",t["card"]),
                 ("__CARD2__",t["card2"]),("__BORDER__",t["border"]),("__TEXT__",t["text"]),
                 ("__MUTED__",t["muted"]),("__FAINT__",t["faint"]),("__HEROA__",t["heroA"]),
                 ("__HEROB__",t["heroB"]),("__HEROC__",t["heroC"]),("__HEROBORDER__",t["heroBorder"]),
                 ("__EYEBROW__",t["eyebrow"]),("__TAGLINE__",t["tagline"])]:
        css = css.replace(k, v)
    st.markdown(css, unsafe_allow_html=True)

def style_fig(fig, height=360, legend_h=False, showlegend=None):
    t = T()
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=t["plotbg"],
                      font=dict(family="Inter", color=t["muted"], size=12),
                      margin=dict(l=45, r=25, t=40, b=45), height=height)
    fig.update_xaxes(gridcolor=t["grid"], linecolor=t["border"], zeroline=False)
    fig.update_yaxes(gridcolor=t["grid"], linecolor=t["border"], zeroline=False)
    if legend_h:
        fig.update_layout(legend=dict(orientation="h", y=1.09,
                          font=dict(size=11, color=t["muted"]), bgcolor="rgba(0,0,0,0)"))
    if showlegend is not None: fig.update_layout(showlegend=showlegend)
    return fig

def hero(eyebrow, title_html, tagline=""):
    st.markdown(f"""<div class="hero"><div class="eyebrow">{eyebrow}</div>
        <h1>{title_html}</h1>{f'<div class="tagline">{tagline}</div>' if tagline else ''}</div>""",
        unsafe_allow_html=True)

def sh(title, sub=""):
    st.markdown(f'<div class="sh">{title}</div>', unsafe_allow_html=True)
    if sub: st.markdown(f'<div class="sh-sub">{sub}</div>', unsafe_allow_html=True)

def mcard(col, label, value, sub="", vclass=""):
    col.markdown(f"""<div class="mcard"><div class="lbl">{label}</div>
        <div class="val {vclass}">{value}</div><div class="sub">{sub}</div></div>""",
        unsafe_allow_html=True)

def info(msg):
    st.markdown(f'<div class="info-strip">{msg}</div>', unsafe_allow_html=True)

def clean_name(n): return re.sub(r"\s*\(\d+\)\s*$", "", str(n)).strip()

def slug(n):
    n = unicodedata.normalize("NFKD", str(n)).encode("ascii","ignore").decode()
    return re.sub(r"[^a-z]", "", n.lower())

def ordinal(n):
    n = int(round(n))
    if 11 <= n % 100 <= 13: return f"{n}th"
    return f"{n}{ {1:'st',2:'nd',3:'rd'}.get(n%10,'th') }"

def season_year(s):
    try: return int(str(s)[:4])
    except: return 0

def season_short(s):
    p = str(s).split("-")
    return f"{p[0][2:]}/{p[1][2:]}" if len(p)==2 else s

def tier_from_finish(f):
    if f <= 2:  return ("TITLE CONTENDER", "tier-title")
    if f <= 4:  return ("CHAMPIONS LEAGUE", "tier-top4")
    if f <= 7:  return ("EUROPEAN FOOTBALL", "tier-euro")
    if f <= 13: return ("MID-TABLE", "tier-mid")
    return ("RELEGATION BATTLE", "tier-rel")

@st.cache_data(show_spinner=False)
def _local_photo_uri(path):
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    ext = "png" if path.lower().endswith("png") else "jpeg"
    return f"data:image/{ext};base64,{b64}"

def photo_html(name, pid=None, size=84):
    initials = "".join(w[0] for w in str(name).split()[:2]).upper()
    fs = max(int(size*0.34), 10)
    margin = "9px auto" if size >= 60 else "0"
    wrap = (f'width:{size}px;height:{size}px;position:relative;margin:{margin};'
            f'flex-shrink:0;')
    ring = "rgba(128,128,140,0.35)"
    init_s = (f'position:absolute;inset:0;border-radius:50%;border:2px solid {ring};'
              f'display:flex;align-items:center;justify-content:center;font-weight:900;'
              f'font-size:{fs}px;opacity:0.55;')
    img_s = (f'position:absolute;inset:0;width:{size}px;height:{size}px;border-radius:50%;'
             f'object-fit:cover;border:2px solid {ring};')
    local = None
    for ext in (".png", ".jpg", ".jpeg"):
        p = os.path.join(ASSETS, slug(name) + ext)
        if os.path.exists(p): local = p; break
    if local:
        img = f'<img style="{img_s}" src="{_local_photo_uri(local)}">'
    elif pid:
        src_url = f"https://img.a.transfermarkt.technology/portrait/header/{pid}.jpg"
        img = (f'<img style="{img_s}" src="{src_url}" referrerpolicy="no-referrer" '
               f'onerror="this.style.display=\'none\'">')
    else:
        img = ""
    return f'<div style="{wrap}"><div style="{init_s}">{initials}</div>{img}</div>'

def team_logo(cid): return f"https://tmssl.akamaized.net/images/wappen/head/{cid}.png"

CARD_STATS = {
    "GK": [("gk_clean_sheets","CS",0),("gk_save_pct","SV%",1),("gk_psxg_net","PSXG+",1)],
    "DF": [("tkl_int_p90","TKL+INT/90",2),("aerials_won_pct","AIR%",0),("prog_p90","PROG/90",1)],
    "MF": [("prog_p90","PROG/90",1),("xg_assist_per90","xA/90",2),("sca_per90","SCA/90",2)],
    "FW": [("npxg_per90","npxG/90",2),("goals","GOALS",0),("sca_per90","SCA/90",2)]}

def qlink(n):
    import urllib.parse
    return urllib.parse.quote(str(n))

def fifa_card(row, club_line, logo=None):
    rating = int(row.get("rating", row.get("power_rating", 60)) or 60)
    pos = row.get("pos_s", "FW")
    stats = CARD_STATS.get(pos, CARD_STATS["FW"])
    stat_html = "".join(
        f'<div><div class="n">{float(row.get(c,0) or 0):.{d}f}</div><div class="l">{l}</div></div>'
        for c, l, d in stats)
    rt = "gold-t" if rating >= 88 else ("red-t" if rating >= 80 else "")
    tier = "gold" if rating >= 88 else ""
    badge = (f'<img class="badge" src="{logo}" referrerpolicy="no-referrer" onerror="this.style.display=\'none\'">'
             if logo else '<div style="font-weight:900;color:#DA020E;font-size:0.76rem;letter-spacing:0.1em;">MUFC DB</div>')
    return f"""<div class="fifa-card {tier}">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;">
            <div style="text-align:left;"><div class="rating {rt}">{rating}</div>
            <div class="pos-tag">{pos}</div></div>{badge}</div>
        {photo_html(row.get("player",""), row.get("player_id"))}
        <div class="pname"><a class="plink" href="?player={qlink(row.get("player",""))}"
        target="_self">{row.get("player","")}</a></div><div class="pclub">{club_line}</div>
        <div class="statrow">{stat_html}</div></div>"""

@st.cache_data(show_spinner=False)
def load_master():
    p = pd.read_csv(os.path.join(PROC_DIR, "pl_master.csv"), low_memory=False)
    prices = load_prices()
    p = p.merge(prices, on=["player","season"], how="left")
    p["value_eur"] = p["value_eur"].fillna(0)
    p["player_id"] = p["player_id"].fillna("")
    p["rating"] = 0
    for pos in ["GK","DF","MF","FW"]:
        m = p["pos_s"] == pos
        if not m.any(): continue
        s = p.loc[m]
        mins = s.groupby("season")["minutes"].rank(pct=True)
        if pos == "GK":
            base = (s["gk_save_pct"].rank(pct=True)*0.30 + s["gk_psxg_net_per90"].rank(pct=True)*0.35
                    + s["gk_clean_sheets_pct"].rank(pct=True)*0.20 + mins*0.15)
        elif pos == "DF":
            base = (s["tkl_int_p90"].rank(pct=True)*0.30 + s["aerials_won_pct"].rank(pct=True)*0.18
                    + s["def_p90"].rank(pct=True)*0.15 + (1-s["errors"].rank(pct=True))*0.10
                    + s["prog_p90"].rank(pct=True)*0.12 + mins*0.15)
        elif pos == "MF":
            base = (s["prog_p90"].rank(pct=True)*0.25 + s["xg_assist_per90"].rank(pct=True)*0.22
                    + s["sca_per90"].rank(pct=True)*0.20 + s["tkl_int_p90"].rank(pct=True)*0.15
                    + mins*0.18)
        else:
            base = (s["npxg_per90"].rank(pct=True)*0.35 + s["sca_per90"].rank(pct=True)*0.20
                    + s["goals_per90"].rank(pct=True)*0.20 + s["xg_assist_per90"].rank(pct=True)*0.10
                    + mins*0.15)
        p.loc[m, "rating"] = (45 + base*54).round().astype(int).clip(40, 99)
    return p

@st.cache_data(show_spinner=False)
def load_prices():
    path = os.path.join(PROC_DIR, "player_prices.csv")
    if not os.path.exists(path):
        return pd.DataFrame(columns=["player","season","player_id","value_eur"])
    pr = pd.read_csv(path)
    pr["value_eur"] = pd.to_numeric(pr["value_eur"], errors="coerce").fillna(0)
    pr["player_id"] = pr["player_id"].fillna("").astype(str)
    return pr

@st.cache_data(show_spinner=False)
def load_proc(name):
    try: return pd.read_csv(os.path.join(PROC_DIR, name))
    except: return pd.DataFrame()

@st.cache_resource(show_spinner=False)
def load_model():
    for n in ["xgboost_finish_xi.pkl","gbm_finish_xi.pkl"]:
        p = os.path.join(MODEL_DIR, n)
        if os.path.exists(p): return joblib.load(p)
    return None

@st.cache_data(show_spinner=False)
def load_players_all():
    cols = ["player","team","season","league","power_rating","position","age","games",
            "minutes","minutes_90s","goals","assists","xg","npxg","xg_assist","goals_per90",
            "npxg_per90","xg_assist_per90","sca_per90","tackles_interceptions","aerials_won_pct",
            "progressive_passes","progressive_carries","gk_save_pct","gk_clean_sheets",
            "gk_psxg_net","cards_yellow","cards_red"]
    p = pd.read_csv(os.path.join(RAW_DIR, "players.csv"), usecols=cols, low_memory=False)
    for c in cols:
        if c in ("player","team","season","league","position"): continue
        p[c] = pd.to_numeric(p[c].astype(str).str.replace(",",""), errors="coerce").fillna(0)
    p["pos_s"] = p["position"].astype(str).str.split(",").str[0].str.strip()
    return p

@st.cache_data(show_spinner=False)
def load_transfers():
    path = os.path.join(KAGGLE, "transfer_history.csv")
    if not os.path.exists(path): return pd.DataFrame()
    t = pd.read_csv(path, usecols=["player_id","season_name","from_team_name",
                                   "to_team_id","to_team_name","transfer_type","transfer_fee"])
    t["transfer_fee"] = pd.to_numeric(t["transfer_fee"], errors="coerce").fillna(0)
    return t

@st.cache_data(show_spinner=False)
def load_profiles():
    path = os.path.join(KAGGLE, "player_profiles.csv")
    if not os.path.exists(path): return {}
    pr = pd.read_csv(path, usecols=["player_id","player_name"])
    return dict(zip(pr["player_id"].astype(str), pr["player_name"].apply(clean_name)))

@st.cache_data(show_spinner=False)
def load_club_ids():
    path = os.path.join(KAGGLE, "team_details.csv")
    if not os.path.exists(path): return {}
    td = pd.read_csv(path, usecols=["club_id","club_name"]).dropna()
    td = td[~td["club_name"].str.contains(r"U1[5-9]|U2[13]|Youth|Yth| II ", na=False, regex=True)]
    td["key"] = td["club_name"].apply(clean_name).str.lower()
    return dict(zip(td.drop_duplicates("key")["key"], td.drop_duplicates("key")["club_id"].astype(str)))

@st.cache_data(show_spinner=False)
def load_injuries():
    path = os.path.join(KAGGLE, "player_injuries.csv")
    if not os.path.exists(path): return pd.DataFrame()
    inj = pd.read_csv(path)
    inj["player_id"] = inj["player_id"].astype(str)
    for c in ["days_missed","games_missed"]:
        if c in inj.columns: inj[c] = pd.to_numeric(inj[c], errors="coerce").fillna(0)
    return inj

@st.cache_data(show_spinner=False)
def load_national():
    path = os.path.join(KAGGLE, "player_national_performances.csv")
    if not os.path.exists(path): return pd.DataFrame()
    pn = pd.read_csv(path, usecols=["player_id","matches","goals"])
    for c in ["matches","goals"]: pn[c] = pd.to_numeric(pn[c], errors="coerce").fillna(0)
    agg = pn.groupby("player_id")[["matches","goals"]].sum().reset_index()
    agg["player_id"] = agg["player_id"].astype(str)
    return agg.set_index("player_id")

@st.cache_data(show_spinner=False)
def load_latest_values():
    path = os.path.join(KAGGLE, "player_latest_market_value.csv")
    if not os.path.exists(path): return {}
    lv = pd.read_csv(path)
    lv["value"] = pd.to_numeric(lv["value"], errors="coerce").fillna(0)
    return dict(zip(lv["player_id"].astype(str), lv["value"]))

UTD_SIGNINGS = [
    ("2016-2017","Paul Pogba","MF","Juventus",105.0),("2016-2017","Henrikh Mkhitaryan","MF","B. Dortmund",42.0),
    ("2016-2017","Eric Bailly","DF","Villarreal",30.0),("2016-2017","Marcos Rojo","DF","Sporting CP",16.0),
    ("2016-2017","Zlatan Ibrahimovic","FW","Paris SG",0.0),
    ("2017-2018","Romelu Lukaku","FW","Everton",84.7),("2017-2018","Nemanja Matic","MF","Chelsea",44.0),
    ("2017-2018","Victor Lindelof","DF","Benfica",35.0),
    ("2018-2019","Fred","MF","Shakhtar",59.0),("2018-2019","Diogo Dalot","DF","Porto",22.0),
    ("2019-2020","Harry Maguire","DF","Leicester City",87.0),("2019-2020","Aaron Wan-Bissaka","DF","Crystal Palace",55.0),
    ("2019-2020","Daniel James","MF","Swansea City",17.0),
    ("2020-2021","Donny van de Beek","MF","Ajax",39.0),("2020-2021","Alex Telles","DF","Porto",15.4),
    ("2020-2021","Edinson Cavani","FW","Paris SG",0.0),
    ("2021-2022","Jadon Sancho","MF","B. Dortmund",85.0),("2021-2022","Raphael Varane","DF","Real Madrid",40.0),
    ("2021-2022","Cristiano Ronaldo","FW","Juventus",15.0),
    ("2022-2023","Antony","MF","Ajax",95.0),("2022-2023","Casemiro","MF","Real Madrid",70.6),
    ("2022-2023","Lisandro Martinez","DF","Ajax",57.4),("2022-2023","Tyrell Malacia","DF","Feyenoord",15.0),
    ("2022-2023","Christian Eriksen","MF","Brentford",0.0),
    ("2023-2024","Rasmus Hojlund","FW","Atalanta",72.0),("2023-2024","Mason Mount","MF","Chelsea",64.0),
    ("2023-2024","Andre Onana","GK","Inter Milan",50.2),
    ("2024-2025","Leny Yoro","DF","Lille",62.0),("2024-2025","Manuel Ugarte","MF","PSG",51.0),
    ("2024-2025","Matthijs de Ligt","DF","Bayern Munich",45.0),("2024-2025","Joshua Zirkzee","FW","Bologna",36.0),
    ("2024-2025","Noussair Mazraoui","DF","Bayern Munich",15.0),
    ("2025-2026","Benjamin Sesko","FW","RB Leipzig",76.5),("2025-2026","Bryan Mbeumo","FW","Brentford",75.0),
    ("2025-2026","Matheus Cunha","FW","Wolverhampton",74.0),("2025-2026","Senne Lammens","GK","Royal Antwerp",21.0)]
SIGNINGS = pd.DataFrame(UTD_SIGNINGS, columns=["Season","Player","Pos","From","Fee_M"])

FORMATIONS = {
    "4-3-3":      [("GK",50,6),("DF",15,24),("DF",38,22),("DF",62,22),("DF",85,24),
                   ("MF",30,48),("MF",50,44),("MF",70,48),("FW",18,74),("FW",50,80),("FW",82,74)],
    "4-2-3-1":    [("GK",50,6),("DF",15,24),("DF",38,22),("DF",62,22),("DF",85,24),
                   ("MF",38,42),("MF",62,42),("MF",20,60),("MF",50,62),("MF",80,60),("FW",50,80)],
    "4-4-2":      [("GK",50,6),("DF",15,24),("DF",38,22),("DF",62,22),("DF",85,24),
                   ("MF",15,50),("MF",38,46),("MF",62,46),("MF",85,50),("FW",38,76),("FW",62,76)],
    "4-4-1-1":    [("GK",50,6),("DF",15,24),("DF",38,22),("DF",62,22),("DF",85,24),
                   ("MF",15,48),("MF",38,44),("MF",62,44),("MF",85,48),("FW",50,64),("FW",50,80)],
    "4-1-4-1":    [("GK",50,6),("DF",15,24),("DF",38,22),("DF",62,22),("DF",85,24),
                   ("MF",50,38),("MF",18,56),("MF",40,54),("MF",60,54),("MF",82,56),("FW",50,80)],
    "4-3-2-1":    [("GK",50,6),("DF",15,24),("DF",38,22),("DF",62,22),("DF",85,24),
                   ("MF",30,44),("MF",50,42),("MF",70,44),("FW",35,62),("FW",65,62),("FW",50,80)],
    "4-1-2-1-2":  [("GK",50,6),("DF",15,24),("DF",38,22),("DF",62,22),("DF",85,24),
                   ("MF",50,38),("MF",28,52),("MF",72,52),("MF",50,62),("FW",38,78),("FW",62,78)],
    "4-2-2-2":    [("GK",50,6),("DF",15,24),("DF",38,22),("DF",62,22),("DF",85,24),
                   ("MF",38,42),("MF",62,42),("MF",22,60),("MF",78,60),("FW",38,78),("FW",62,78)],
    "4-5-1":      [("GK",50,6),("DF",15,24),("DF",38,22),("DF",62,22),("DF",85,24),
                   ("MF",12,52),("MF",31,48),("MF",50,46),("MF",69,48),("MF",88,52),("FW",50,78)],
    "3-5-2":      [("GK",50,6),("DF",26,22),("DF",50,20),("DF",74,22),
                   ("MF",10,48),("MF",32,46),("MF",50,42),("MF",68,46),("MF",90,48),("FW",38,76),("FW",62,76)],
    "3-4-3":      [("GK",50,6),("DF",26,22),("DF",50,20),("DF",74,22),
                   ("MF",15,48),("MF",38,44),("MF",62,44),("MF",85,48),("FW",22,74),("FW",50,80),("FW",78,74)],
    "3-4-2-1":    [("GK",50,6),("DF",26,22),("DF",50,20),("DF",74,22),
                   ("MF",15,46),("MF",38,42),("MF",62,42),("MF",85,46),("FW",35,64),("FW",65,64),("FW",50,80)],
    "5-3-2":      [("GK",50,6),("DF",8,28),("DF",29,22),("DF",50,20),("DF",71,22),("DF",92,28),
                   ("MF",30,48),("MF",50,44),("MF",70,48),("FW",38,74),("FW",62,74)],
    "5-4-1":      [("GK",50,6),("DF",8,28),("DF",29,22),("DF",50,20),("DF",71,22),("DF",92,28),
                   ("MF",18,50),("MF",40,46),("MF",60,46),("MF",82,50),("FW",50,76)]}

def xi_features_from(df11):
    gk = df11[df11["pos_s"]=="GK"]
    gk = gk.iloc[0] if len(gk)>0 else df11.iloc[0]
    return np.array([[df11["xg"].sum(), df11["xg_assist"].sum(), df11["goals"].sum(),
                      df11["assists"].sum(),
                      df11["progressive_passes"].sum()+df11["progressive_carries"].sum(),
                      df11["tackles_interceptions"].sum()+df11["blocks"].sum(),
                      float(gk["gk_save_pct"]), float(gk["gk_psxg_net"])]])

def predict_finish(model, feats):
    if model is None: return None
    try: return float(np.clip(model.predict(feats)[0], 1, 20))
    except: return None
