import streamlit as st

CSS = """
<style>
:root {color-scheme: light;}
#MainMenu, footer, .stDeployButton {visibility: hidden;}
header[data-testid="stHeader"] {background: transparent;}
html, body, .stApp, [data-testid="stAppViewContainer"] {background: #F4F7F6 !important; color: #16241F;}
.block-container {padding-top: 1.4rem; max-width: 1180px;}
html, body, [class*="css"] {font-family: "Segoe UI", system-ui, -apple-system, sans-serif;}
.stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
[data-testid="stMarkdownContainer"] {color: #16241F;}
[data-testid="stSidebar"] {background: #FFFFFF !important; border-right: 1px solid #DBE4E0;}
[data-testid="stSidebar"] *, [data-testid="stSidebarNav"] * {color: #16241F !important;}
textarea, [data-baseweb="textarea"], [data-baseweb="select"] > div, input {
  background: #FFFFFF !important; color: #16241F !important;}
[data-baseweb="textarea"] {border: 1px solid #C9D6D1 !important; border-radius: 10px;}
textarea {font-size: 1.05rem !important;}
.stButton > button {border-radius: 9px; font-weight: 500; background: #FFFFFF; border: 1px solid #C9D6D1;}
.stButton > button p {color: #16241F !important;}
.stButton > button:hover {border-color: #0F5C57;}
.stButton > button[kind="primary"] {background: #0F5C57; border-color: #0F5C57;}
.stButton > button[kind="primary"] p, .stButton > button[kind="primary"] * {color: #FFFFFF !important;}
.stButton > button[kind="primary"]:hover {background: #0B4743;}
[data-testid="stExpander"] {background: #FFFFFF; border-radius: 10px; border: 1px solid #DBE4E0;}

.hero {background: #0F3D3A; border-bottom: 4px solid #B8893B; border-radius: 14px;
       padding: 1.5rem 2rem 1.3rem 2rem; margin-bottom: 1.1rem;}
.hero h1 {font-family: Georgia, serif; color: #FFFFFF !important; margin: 0; font-size: 1.9rem; font-weight: 600;}
.hero p {color: #C9DAD6 !important; margin: .4rem 0 0 0; font-size: 1rem;}
.badge {display: inline-block; border: 1px solid rgba(255,255,255,.3); color: #E4EEEB !important;
        padding: .15rem .7rem; border-radius: 99px; font-size: .8rem; margin: .8rem .45rem 0 0;}

.hero2 {display: grid; grid-template-columns: 1.15fr 1fr; gap: 2.2rem; align-items: center;
        background: #0F3D3A; border-bottom: 4px solid #B8893B; border-radius: 16px;
        padding: 2.2rem 2.3rem 1.9rem 2.3rem; margin-bottom: 1.3rem;}
.h-titre {font-family: Georgia, serif; font-size: 2.55rem; line-height: 1.12; color: #FFFFFF !important; font-weight: 600;}
.hero2 p.h-texte {color: #CFE0DC !important; font-size: 1.05rem; margin: 1rem 0 0 0; max-width: 34rem; line-height: 1.55;}
.stats {display: flex; flex-wrap: wrap; gap: 1.6rem; margin-top: 1.5rem;}
.stat b {display: block; font-family: Georgia, serif; font-size: 1.5rem; color: #FFFFFF !important; font-weight: 600;}
.stat span {color: #A9C4BE !important; font-size: .82rem;}
.mock {background: #FFFFFF; border-radius: 12px; padding: 1.1rem 1.2rem; box-shadow: 0 10px 30px rgba(0,0,0,.28);}
.mock-tag {color: #5B6B66 !important; font-size: .78rem; margin-bottom: .55rem;}
.mock-q {border-left: 4px solid #B8893B; padding: .45rem .8rem; color: #16241F !important; font-weight: 600;
         margin-bottom: .75rem; background: #F4F7F6; border-radius: 0 8px 8px 0;}
.mock-a {color: #16241F !important; line-height: 1.65; font-size: .95rem;}
.mock-v {margin-top: .8rem; color: #0B4A44 !important; background: #D9EEE9; border-radius: 6px;
         padding: .3rem .6rem; font-size: .82rem; display: inline-block;}
@media (max-width: 860px) {.hero2 {grid-template-columns: 1fr;} .etapes {grid-template-columns: 1fr !important;}}

.etapes {display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; margin: 1.2rem 0 .6rem 0;}
.etape {background: #FFFFFF; border: 1px solid #DBE4E0; border-radius: 12px; padding: 1.1rem 1.2rem;}
.etape .n {width: 30px; height: 30px; border-radius: 50%; background: #0F3D3A; color: #FFFFFF !important;
           display: flex; align-items: center; justify-content: center; font-family: Georgia, serif; margin-bottom: .6rem;}
.etape h4 {margin: .1rem 0 .35rem 0; font-family: Georgia, serif; color: #0F3D3A !important; font-size: 1.08rem;}
.etape p {margin: 0; color: #4A5B56 !important; font-size: .93rem; line-height: 1.5;}

.kpi {background: #FFFFFF; border: 1px solid #DBE4E0; border-radius: 10px; padding: .75rem 1rem;}
.kpi .v {font-family: Georgia, serif; font-size: 1.6rem; color: #0F3D3A !important; line-height: 1.1;}
.kpi .l {color: #5B6B66 !important; font-size: .82rem; margin-top: .15rem;}
.chip {display: inline-block; background: #F3E8CF; color: #6B4A12 !important; border-radius: 6px;
       padding: 0 .45rem; font-weight: 600; font-size: .86em; white-space: nowrap;}
.tag {display: inline-block; border-radius: 6px; padding: 0 .5rem; font-size: .78rem; font-weight: 600;}
.tag.cite {background: #D9EEE9; color: #0B4A44 !important;}
.tag.fourni {background: #ECEFEE; color: #55625E !important;}
.question {border-left: 4px solid #B8893B; background: #FFFFFF; padding: .7rem 1rem;
           border-radius: 0 10px 10px 0; margin-bottom: .9rem;}
.question small {color: #5B6B66 !important;}
.marque {font-family: Georgia, serif; font-size: 1.35rem; margin: .2rem 0 0 0;}
.marque-sous {font-size: .85rem; margin-bottom: .6rem;}
</style>
"""


def appliquer():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(titre, sous_titre, badges=()):
    b = "".join(f'<span class="badge">{x}</span>' for x in badges)
    st.markdown(f'<div class="hero"><h1>{titre}</h1><p>{sous_titre}</p>{b}</div>', unsafe_allow_html=True)


def kpi(valeur, libelle):
    return f'<div class="kpi"><div class="v">{valeur}</div><div class="l">{libelle}</div></div>'


def landing():
    h = ('<div class="hero2"><div>'
         '<div class="h-titre">Le Code de la famille, en une question.</div>'
         '<p class="h-texte">JusticeAI retrouve les articles qui s\'appliquent à votre situation et rédige une '
         'réponse qui cite ses sources. Le texte de loi s\'affiche à côté : vous vérifiez, vous ne devinez pas.</p>'
         '<div class="stats">'
         '<div class="stat"><b>400</b><span>articles du Code</span></div>'
         '<div class="stat"><b>8</b><span>thèmes reconnus</span></div>'
         '<div class="stat"><b>100 %</b><span>en local</span></div>'
         '<div class="stat"><b>Refus</b><span>si hors du Code</span></div>'
         '</div></div>'
         '<div class="mock"><div class="mock-tag">Illustration d\'une réponse sourcée</div>'
         '<div class="mock-q">La mère qui se remarie perd-elle la garde de ses enfants ?</div>'
         '<div class="mock-a">Le non-mariage de la candidate est une condition de la garde '
         '<span class="chip">Art. 173</span>, sauf exceptions : enfant n\'ayant pas dépassé sept ans, '
         'maladie ou handicap de l\'enfant, notamment <span class="chip">Art. 175</span>.</div>'
         '<div class="mock-v">✓ Articles cités présents dans les sources</div></div></div>')
    st.markdown(h, unsafe_allow_html=True)


def etapes():
    h = ('<div class="etapes">'
         '<div class="etape"><div class="n">1</div><h4>Posez votre question</h4>'
         '<p>Décrivez la situation avec vos mots. Une question hors du droit de la famille est refusée.</p></div>'
         '<div class="etape"><div class="n">2</div><h4>Le Code est interrogé</h4>'
         '<p>La recherche combine les mots et le sens dans les 400 articles, puis reclasse les meilleurs.</p></div>'
         '<div class="etape"><div class="n">3</div><h4>Lisez la réponse et ses sources</h4>'
         '<p>Chaque réponse cite ses articles, dont le texte s\'affiche à côté pour être relu.</p></div>'
         '</div>')
    st.markdown(h, unsafe_allow_html=True)
    st.caption("Limites : un seul texte (version consolidée de 2016) et un modèle de 7 milliards de paramètres "
               "qui peut mal lire un article. Vérifiez toujours les sources citées.")
