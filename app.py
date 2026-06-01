import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# Configuration de la page
st.set_page_config(
    page_title="SNCF DelayFlow Pro | Vue Expert",
    page_icon="🚄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Style Custom (Modern Dark Theme & Font Awesome) ---
st.markdown("""
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.2/css/all.min.css">
    <style>
    /* Global Styles */
    .stApp {
        background: radial-gradient(circle at top right, #1a1f2c, #0d1117);
        color: #e6edf3;
    }
    [data-testid="stSidebar"] {
        background-color: #0d1117;
        border-right: 1px solid #30363d;
    }
    
    /* KPI Cards - Modern Glassmorphism look */
    .kpi-card {
        background: rgba(22, 27, 34, 0.7);
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 24px;
        text-align: center;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.5);
    }
    .kpi-icon i {
        font-size: 1.8rem;
        color: #58a6ff;
        margin-bottom: 12px;
        display: block;
    }
    .kpi-value {
        font-size: 2.2rem;
        font-weight: 800;
        color: #f0f6fc;
        letter-spacing: -1px;
    }
    .kpi-label {
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #8b949e;
        margin-top: 8px;
    }
    
    /* Section Headers */
    .section-header {
        border-left: 4px solid #58a6ff;
        padding-left: 15px;
        margin: 40px 0 25px 0;
        font-size: 1.1rem;
        text-transform: uppercase;
        letter-spacing: 2px;
        font-weight: 700;
        color: #f0f6fc;
    }
    
    h1, h2, h3 { color: #f0f6fc; font-weight: 700; }
    .main-title {
        font-size: 2.8rem;
        background: linear-gradient(90deg, #f0f6fc, #58a6ff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0;
    }
    </style>
""", unsafe_allow_html=True)

# --- Fonctions de chargement des données (Cache) ---

@st.cache_data
def load_data_from_db(db_path: Path):
    """Charge les tables principales depuis SQLite."""
    conn = sqlite3.connect(db_path)
    df_liaisons = pd.read_sql("SELECT * FROM liaisons", conn)
    df_axes = pd.read_sql("SELECT * FROM axes", conn)
    conn.close()
    df_liaisons['Date'] = pd.to_datetime(df_liaisons['Date'])
    
    # --- ENRICHISSEMENT : Mapping Axe pour les liaisons ---
    def map_gare_to_axe(gare):
        gare = gare.upper()
        if any(x in gare for x in ["LYON", "MARSEILLE", "MONTPELLIER", "NICE"]): return "Sud-Est"
        if any(x in gare for x in ["MONTPARNASSE", "BORDEAUX", "NANTES", "RENNES"]): return "Atlantique"
        if any(x in gare for x in ["NORD", "LILLE"]): return "Nord"
        if any(x in gare for x in ["EST", "STRASBOURG", "NANCY", "METZ"]): return "Est"
        return "National"

    df_liaisons['Axe_Computed'] = df_liaisons['Gare de départ'].apply(map_gare_to_axe)
    return df_liaisons, df_axes

def render_kpi(label, value, fa_icon=""):
    """Rendu d'une carte KPI avec icônes Font Awesome."""
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-icon"><i class="{fa_icon}"></i></div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-label">{label}</div>
        </div>
    """, unsafe_allow_html=True)

# --- Chemins ---
base_path = Path(__file__).resolve().parent
db_path = base_path / "data" / "sncf_data.db"

# --- Interface Principale ---

st.markdown('<h1 class="main-title">SNCF DelayFlow <span style="font-weight: 200;">Expert</span></h1>', unsafe_allow_html=True)
st.markdown("Diagnostics de performance avancés & analyse des causes racines.")

try:
    # Chargement
    df_liaisons, df_axes = load_data_from_db(db_path)
    
    # --- SIDEBAR FILTERS ---
    st.sidebar.image("https://upload.wikimedia.org/wikipedia/commons/thumb/d/d2/SNCF_logo.svg/2560px-SNCF_logo.svg.png", width=80)
    st.sidebar.markdown("### <i class='fa-solid fa-sliders'></i> Contrôles", unsafe_allow_html=True)
    
    # Global Axe Filter
    all_axes = sorted(df_axes['Axe'].unique())
    selected_axes = st.sidebar.multiselect("Axes du Réseau", all_axes, default=all_axes)
    
    # Synchronized Filtering
    df_axes_filtered = df_axes[df_axes['Axe'].isin(selected_axes)]
    df_filtered_by_axe = df_liaisons[df_liaisons['Axe_Computed'].isin(selected_axes)]
    
    # Secondary Filter: Origin Stations
    all_gares = sorted(df_filtered_by_axe['Gare de départ'].unique())
    selected_gares = st.sidebar.multiselect("Gares de Départ", all_gares, default=[])
    
    if selected_gares:
        df_filtered = df_filtered_by_axe[df_filtered_by_axe['Gare de départ'].isin(selected_gares)]
    else:
        df_filtered = df_filtered_by_axe

    st.sidebar.markdown("---")
    st.sidebar.info("Terminal Expert connecté au Miroir SNCF OpenData.")

    # --- ROW 1: KPIs ---
    col1, col2, col3, col4, col5 = st.columns(5)
    
    avg_delay = df_filtered["Retard moyen de tous les trains à l'arrivée"].mean()
    total_trains = df_filtered["Nombre de circulations prévues"].sum()
    avg_punctuality = df_axes_filtered["Régularité composite"].mean() if not df_axes_filtered.empty else 0
    severe_rate = (df_filtered["Nombre trains en retard > 60min"].sum() / total_trains) * 100 if total_trains > 0 else 0
    
    with col1: render_kpi("Retard Moyen", f"{avg_delay:.1f}m", "fa-solid fa-clock")
    with col2: render_kpi("Régularité", f"{avg_punctuality:.1f}%", "fa-solid fa-circle-check")
    with col3: render_kpi("Prévus", f"{int(total_trains/1000):,}k", "fa-solid fa-train-subway")
    with col4: render_kpi("Sévère (>60m)", f"{severe_rate:.2f}%", "fa-solid fa-triangle-exclamation")
    with col5: render_kpi("Liaisons Actives", f"{len(df_filtered['Gare de départ'].unique())}", "fa-solid fa-route")

    # --- ROW 2: TEMPORAL & DISTRIBUTION ---
    st.markdown('<div class="section-header"><i class="fa-solid fa-chart-line"></i> Dynamique Opérationnelle</div>', unsafe_allow_html=True)
    c1, c2 = st.columns([2, 1])
    
    with c1:
        df_time = df_filtered.groupby('Date')["Retard moyen de tous les trains à l'arrivée"].mean().reset_index()
        fig_time = px.area(df_time, x='Date', y="Retard moyen de tous les trains à l'arrivée", 
                          color_discrete_sequence=['#58a6ff'], template="plotly_dark")
        fig_time.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=0, r=0, t=40, b=0), height=350,
            xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor='#30363d'),
            yaxis_title="Retard moyen (min)")
        st.plotly_chart(fig_time, use_container_width=True)
        
    with c2:
        df_axe_perf = df_axes_filtered.groupby('Axe')["Régularité composite"].mean().reset_index()
        fig_pie = px.pie(df_axe_perf, values="Régularité composite", names='Axe', hole=0.6,
                        template="plotly_dark", color_discrete_sequence=px.colors.sequential.Blues_r)
        fig_pie.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=0, r=0, t=40, b=0), height=350, showlegend=False
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # --- ROW 3: ROOT CAUSE ANALYSIS ---
    st.markdown('<div class="section-header"><i class="fa-solid fa-magnifying-glass-chart"></i> Diagnostic des Causes Racines</div>', unsafe_allow_html=True)
    c3, c4 = st.columns([3, 2])
    
    with c3:
        cause_cols = {
            'Externes': 'Prct retard pour causes externes',
            'Infrastructure': 'Prct retard pour cause infrastructure',
            'Gestion Trafic': 'Prct retard pour cause gestion trafic',
            'Matériel Roulant': 'Prct retard pour cause matériel roulant',
            'Opérations en Gare': 'Prct retard pour cause gestion en gare et réutilisation de matériel',
            'Flux Voyageurs': 'Prct retard pour cause prise en compte voyageurs (affluence, gestions PSH, correspondances)'
        }
        causes_summary = {label: df_filtered[col].mean() for label, col in cause_cols.items()}
        df_causes = pd.DataFrame(list(causes_summary.items()), columns=['Cause', 'Pourcentage'])
        
        fig_causes = px.bar(df_causes, x='Pourcentage', y='Cause', orientation='h', 
                           color='Pourcentage', color_continuous_scale='Blues', template="plotly_dark")
        fig_causes.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=0, r=0, t=20, b=0), height=400, xaxis_title="% d'impact")
        st.plotly_chart(fig_causes, use_container_width=True)

    with c4:
        fig_corr = px.scatter(df_filtered, x="Nombre de circulations prévues", y="Retard moyen de tous les trains à l'arrivée",
                             opacity=0.4, template="plotly_dark", color_discrete_sequence=['#58a6ff'])
        fig_corr.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=0, r=0, t=20, b=0), height=400,
            xaxis_title="Volume de Trafic", yaxis_title="Retard (min)")
        st.plotly_chart(fig_corr, use_container_width=True)

    # --- ROW 4: SEVERITY & CRITICAL ROUTES ---
    st.markdown('<div class="section-header"><i class="fa-solid fa-biohazard"></i> Sévérité & Profil de Risque</div>', unsafe_allow_html=True)
    c5, c6 = st.columns([1, 2])
    
    with c5:
        sev_data = {
            'Léger (>15m)': df_filtered["Nombre trains en retard > 15min"].sum(),
            'Modéré (>30m)': df_filtered["Nombre trains en retard > 30min"].sum(),
            'Sévère (>60m)': df_filtered["Nombre trains en retard > 60min"].sum()
        }
        df_sev = pd.DataFrame(list(sev_data.items()), columns=['Tranche', 'Nombre'])
        fig_sev = px.bar(df_sev, x='Tranche', y='Nombre', color='Nombre', color_continuous_scale='Reds', template="plotly_dark")
        fig_sev.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=0, r=0, t=20, b=0), height=400, showlegend=False)
        st.plotly_chart(fig_sev, use_container_width=True)

    with c6:
        top_delays = df_filtered.groupby(['Gare de départ', 'Gare d\'arrivée'])["Retard moyen de tous les trains à l'arrivée"].mean().sort_values(ascending=False).head(10).reset_index()
        top_delays['Liaison'] = top_delays['Gare de départ'] + " → " + top_delays['Gare d\'arrivée']
        fig_bar = px.bar(top_delays, x="Retard moyen de tous les trains à l'arrivée", y='Liaison', 
                        orientation='h', color="Retard moyen de tous les trains à l'arrivée",
                        color_continuous_scale='Reds', template="plotly_dark")
        fig_bar.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            xaxis_title="Retard Moyen (min)", yaxis_title="", margin=dict(l=0, r=0, t=20, b=0), height=400)
        st.plotly_chart(fig_bar, use_container_width=True)

except Exception as e:
    st.error(f"Erreur d'analyse : {e}")
    st.info("Vérifiez la structure de la base de données ou relancez le pipeline.")

st.sidebar.markdown("---")
st.sidebar.markdown("<div style='font-size: 0.8rem; color: #8b949e;'><i class='fa-solid fa-terminal'></i> Terminal Expert v2.1</div>", unsafe_allow_html=True)
