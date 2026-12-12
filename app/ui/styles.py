"""Tema visual del Centro Medico Salud Vital.

Una sola hoja de estilos para todas las pantallas: paleta clinica (verde
azulado + celeste), tarjetas suaves, "pills" de estado y tipografia limpia.
"""

BRAND = "Salud Vital"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

/* ---------- Variables ---------- */
:root{
  --primary:#0E7C86; --primary-dark:#0A5C64; --primary-soft:#E1F2F3;
  --accent:#2F9BD6; --accent-soft:#E4F1FA;
  --ink:#152A33; --muted:#5F7480; --line:#E3EAEE;
  --surface:#FFFFFF; --bg:#F4F7F9;
  --ok:#12805C; --ok-soft:#E0F4EC;
  --warn:#B4690E; --warn-soft:#FDF0DC;
  --danger:#C0392B; --danger-soft:#FBE5E2;
  --info:#2F5FD6; --info-soft:#E5ECFB;
}

html, body, [class*="css"], .stApp{
  font-family:'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
  color:var(--ink);
}
.stApp{ background:var(--bg); }

/* ---------- Chrome ---------- */
header[data-testid="stHeader"]{ background:transparent; }
/* Se ocultan el menu de Streamlit, el boton Deploy y la barra de herramientas, pero
   NUNCA los botones de plegar/desplegar el menu lateral: sin ellos no se puede
   volver a abrir el menu. */
#MainMenu, footer,
header[data-testid="stHeader"] [data-testid="stToolbarActions"],
header[data-testid="stHeader"] [data-testid="stAppDeployButton"],
header[data-testid="stHeader"] [data-testid="stMainMenu"]{ visibility:hidden; }
header[data-testid="stHeader"] [data-testid="stToolbar"]{ height:auto; }
.block-container{ padding-top:2.2rem; padding-bottom:3rem; max-width:1220px; }

/* ---------- Barra lateral (sidebar = menu de navegacion) ---------- */
section[data-testid="stSidebar"]{
  background:linear-gradient(180deg,#0A4A52 0%,#0E5F68 55%,#0E7C86 100%);
  border-right:none;
}
section[data-testid="stSidebar"] *{ color:#EAF6F7; }
section[data-testid="stSidebar"] .sv-brand{ padding:.2rem .4rem .6rem; }
section[data-testid="stSidebar"] .sv-user{
  background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.18);
  border-radius:14px; padding:.7rem .8rem; margin:.2rem 0 .4rem;
}
section[data-testid="stSidebar"] [data-testid="stPageLink"]{ margin:.05rem 0; }
section[data-testid="stSidebar"] [data-testid="stPageLink"] a{
  border-radius:11px; padding:.42rem .7rem; color:#DDEFF1; font-weight:600; font-size:.94rem;
  min-height:0; transition:background .15s ease, color .15s ease;
}
/* Streamlit reserva altura para textos largos: la recortamos en el menu. */
section[data-testid="stSidebar"] [data-testid="stPageLink"] a > span{ padding:0; min-height:0; }
section[data-testid="stSidebar"] [data-testid="stPageLink"] p{ margin:0; line-height:1.3; }
section[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover{ background:rgba(255,255,255,.14); }
/* Pantalla activa: Streamlit deja el href vacio en el enlace de la pagina actual. */
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[href=""],
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"]{
  background:#FFFFFF; box-shadow:0 6px 16px rgba(0,0,0,.18);
}
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[href=""] *,
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] *{
  color:var(--primary-dark) !important;
}
/* Iconos que no son material (texto de la clase) no deben heredar el color oscuro */
section[data-testid="stSidebar"] [data-testid="stPageLink"] a[href=""] [data-testid="stIconMaterial"]{
  color:var(--primary) !important;
}
/* Boton "Cerrar sesion": transparente sobre el degradado (no blanco sobre blanco). */
section[data-testid="stSidebar"] .stButton > button,
section[data-testid="stSidebar"] [data-testid="stButton"] > button{
  background:rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.35); color:#EAF6F7;
}
section[data-testid="stSidebar"] .stButton > button:hover,
section[data-testid="stSidebar"] [data-testid="stButton"] > button:hover{
  background:rgba(255,255,255,.20); border-color:rgba(255,255,255,.55); color:#FFFFFF;
}
section[data-testid="stSidebar"] .stButton > button p{ color:inherit; }
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button{ color:#EAF6F7; }

/* Botones de plegar (dentro del menu) y desplegar (en el encabezado) el menu lateral.
   Streamlit los deja en visibility:hidden hasta que el mouse entra al encabezado; aqui
   se dejan siempre visibles y con contraste para que el usuario nunca se quede sin
   forma de volver a abrir el menu. */
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"],
header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"]{ visibility:visible !important; }
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button{
  background:rgba(255,255,255,.16); border-radius:10px; border:1px solid rgba(255,255,255,.28);
}
section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button:hover{
  background:rgba(255,255,255,.28);
}
header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"]{
  background:#0E7C86; border-radius:10px; color:#FFFFFF;
}
header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"]:hover{ background:#0A4A52; }
header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"] svg{ color:#FFFFFF; fill:#FFFFFF; }

/* ---------- Titulos ---------- */
h1,h2,h3{ color:var(--ink); letter-spacing:-.02em; font-weight:800; }
h1{ font-size:1.75rem !important; }
.sv-eyebrow{
  text-transform:uppercase; letter-spacing:.12em; font-size:.72rem;
  font-weight:700; color:var(--primary); margin-bottom:.2rem;
}
.sv-hint{ color:var(--muted); font-size:.9rem; margin-top:-.4rem; }

/* ---------- Tarjetas ---------- */
.sv-card{
  background:var(--surface); border:1px solid var(--line); border-radius:18px;
  padding:1.15rem 1.25rem; box-shadow:0 1px 2px rgba(16,42,51,.04), 0 10px 24px -18px rgba(16,42,51,.35);
}
.sv-kpi{ position:relative; overflow:hidden; }
.sv-kpi .sv-kpi-top{ display:flex; align-items:center; gap:.6rem; }
.sv-kpi-label{ color:var(--muted); font-size:.82rem; font-weight:700; text-transform:uppercase; letter-spacing:.07em; }
.sv-kpi-value{ font-size:1.85rem; font-weight:800; letter-spacing:-.02em; margin-top:.35rem; }
.sv-kpi-sub{ color:var(--muted); font-size:.84rem; margin-top:.15rem; }
.sv-kpi-icon{
  width:40px; height:40px; border-radius:12px; display:grid; place-items:center;
  background:var(--primary-soft); color:var(--primary); flex:0 0 auto;
}
.sv-kpi-icon.is-accent{ background:var(--accent-soft); color:var(--accent); }
.sv-kpi-icon.is-warn{ background:var(--warn-soft); color:var(--warn); }
.sv-kpi-icon.is-danger{ background:var(--danger-soft); color:var(--danger); }
.sv-kpi-icon.is-ok{ background:var(--ok-soft); color:var(--ok); }

/* ---------- Pills ---------- */
.sv-pill{
  display:inline-flex; align-items:center; gap:.38rem; padding:.2rem .62rem;
  border-radius:999px; font-size:.76rem; font-weight:700; white-space:nowrap;
  background:var(--primary-soft); color:var(--primary-dark); border:1px solid transparent;
}
.sv-pill:before{ content:''; width:6px; height:6px; border-radius:50%; background:currentColor; }
.sv-pill.is-ok{ background:var(--ok-soft); color:var(--ok); }
.sv-pill.is-warn{ background:var(--warn-soft); color:var(--warn); }
.sv-pill.is-danger{ background:var(--danger-soft); color:var(--danger); }
.sv-pill.is-info{ background:var(--info-soft); color:var(--info); }
.sv-pill.is-muted{ background:#EEF2F4; color:var(--muted); }

/* ---------- Listas y filas ---------- */
.sv-rows{ display:flex; flex-direction:column; }
.sv-row{
  display:flex; align-items:center; gap:.85rem; padding:.7rem 0;
  border-bottom:1px solid var(--line);
}
.sv-row:last-child{ border-bottom:none; }
.sv-row .sv-avatar{
  width:38px; height:38px; border-radius:50%; flex:0 0 auto;
  display:grid; place-items:center; font-weight:800; font-size:.82rem;
  background:var(--primary-soft); color:var(--primary-dark);
}
.sv-row .sv-grow{ flex:1 1 auto; min-width:0; }
.sv-row .sv-strong{
  font-weight:700; font-size:.94rem;
  flex:1 1 auto; min-width:0;
  overflow:hidden; text-overflow:ellipsis; white-space:nowrap;
}
.sv-row .sv-soft{
  color:var(--muted); font-size:.82rem;
  flex:0 1 auto; min-width:0;
  overflow:hidden; text-overflow:ellipsis; white-space:nowrap;
}
.sv-row .sv-end{ text-align:right; flex:0 0 auto; white-space:nowrap; }
.sv-row > .sv-avatar + .sv-strong + .sv-soft:last-child{ flex:1 1 auto; }

/* ---------- Agenda diaria ---------- */
.sv-slot{
  display:flex; gap:.8rem; padding:.62rem .2rem; border-bottom:1px dashed var(--line);
}
.sv-slot:last-child{ border-bottom:none; }
.sv-slot-time{ font-weight:800; color:var(--primary-dark); width:64px; flex:0 0 auto; font-size:.92rem; }
.sv-slot-body{ flex:1 1 auto; min-width:0; }
.sv-slot-free{ color:var(--muted); font-size:.88rem; font-style:italic; }

/* ---------- Marca ---------- */
.sv-logo{ display:flex; align-items:center; gap:.7rem; }
.sv-logo-mark{
  width:42px; height:42px; border-radius:12px;
  background:#fff; display:grid; place-items:center; box-shadow:0 6px 14px rgba(0,0,0,.18);
}
.sv-logo-text{ line-height:1.05; }
.sv-logo-text b{ font-size:1.06rem; letter-spacing:-.01em; }
.sv-logo-text span{ display:block; font-size:.72rem; opacity:.8; letter-spacing:.04em; }

/* ---------- Login ---------- */
.sv-login-hero{
  border-radius:24px; padding:2.4rem 2.2rem; color:#fff; height:100%;
  background:
    radial-gradient(120% 120% at 0% 0%, rgba(255,255,255,.18) 0%, rgba(255,255,255,0) 45%),
    linear-gradient(150deg,#0A4A52 0%,#0E7C86 55%,#2F9BD6 115%);
  box-shadow:0 20px 50px -24px rgba(10,74,82,.6);
}
.sv-login-hero h2{ color:#fff; font-size:1.7rem; margin:.9rem 0 .5rem; }
.sv-login-hero p{ color:#DBEFF2; font-size:.95rem; line-height:1.55; }
.sv-login-hero ul{ margin:1.1rem 0 0; padding-left:1.1rem; color:#EAF7F8; font-size:.92rem; }
.sv-login-hero li{ margin:.35rem 0; }

/* ---------- Formularios ---------- */
div[data-testid="stTextInput"] input,
div[data-testid="stNumberInput"] input,
div[data-testid="stDateInput"] input{
  border-radius:11px !important;
}
div[data-testid="stForm"]{
  border:none; background:transparent; padding:0;
}
.stTabs [data-baseweb="tab-list"]{ gap:.3rem; border-bottom:1px solid var(--line); }
.stTabs [data-baseweb="tab"]{
  font-weight:700; color:var(--muted); padding:.5rem .9rem;
}
.stTabs [aria-selected="true"]{ color:var(--primary-dark) !important; }
.stTabs [data-baseweb="tab-highlight"]{ background:var(--primary); }

/* ---------- Botones ---------- */
.stButton>button, .stFormSubmitButton>button, .stDownloadButton>button{
  border-radius:11px; font-weight:700; border:1px solid var(--line);
  transition:transform .05s ease, box-shadow .15s ease;
}
.stButton>button:active{ transform:translateY(1px); }
.stButton>button[kind="primary"], .stFormSubmitButton>button[kind="primary"]{
  background:var(--primary); border-color:var(--primary);
  box-shadow:0 8px 18px -10px rgba(14,124,134,.9);
}
.stButton>button[kind="primary"]:hover, .stFormSubmitButton>button[kind="primary"]:hover{
  background:var(--primary-dark); border-color:var(--primary-dark);
}

/* ---------- Tablas ---------- */
[data-testid="stDataFrame"]{ border-radius:14px; overflow:hidden; border:1px solid var(--line); }

/* ---------- Divisor de seccion ---------- */
.sv-bar-wrap-wide .sv-bar-name{ width:210px; }
.sv-section{ font-size:1.05rem; font-weight:800; margin:.3rem 0 .1rem; display:flex; align-items:center; gap:.5rem; }
.sv-section .sv-dot{ width:8px; height:8px; border-radius:50%; background:var(--primary); }

/* ---------- Barras de metrica (informes) ---------- */
.sv-bar-wrap{ display:flex; align-items:center; gap:.7rem; padding:.42rem 0; }
.sv-bar-name{ width:150px; flex:0 0 auto; font-size:.9rem; font-weight:600; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.sv-bar-track{ flex:1 1 auto; min-width:40px; height:10px; background:#EDF2F4; border-radius:999px; overflow:hidden; }
.sv-bar-fill{ height:100%; border-radius:999px; background:linear-gradient(90deg,#0E7C86,#2F9BD6); }
.sv-bar-value{ width:104px; flex:0 0 auto; text-align:right; font-weight:800; font-size:.86rem; color:var(--primary-dark); white-space:nowrap; }

/* ---------- Nota / aviso ---------- */
.sv-note{
  background:var(--accent-soft); border-left:4px solid var(--accent);
  border-radius:10px; padding:.7rem .9rem; font-size:.88rem; color:#234A60;
}
</style>
"""
