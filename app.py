import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# --- Internationalization (i18n) ---
LANGS = {
    'fr': {
        'page_title': "SNCF DelayFlow Pro | Vue Expert",
        'main_title': "SNCF DelayFlow",
        'expert': "Expert",
        'subtitle': "Diagnostics de performance avancés & analyse des causes racines.",
        'controls': "Contrôles",
        'network_axes': "Axes du Réseau",
        'origin_stations': "Gares de Départ",
        'terminal_info': "Terminal Expert connecté au Miroir SNCF OpenData.",
        'kpi_avg_delay': "Retard Moyen",
        'kpi_regularity': "Régularité",
        'kpi_scheduled': "Prévus",
        'kpi_severe': "Sévère (>60m)",
        'kpi_active_routes': "Liaisons Actives",
        'section_dynamic': "Dynamique Opérationnelle",
        'section_root_cause': "Diagnostic des Causes Racines",
        'section_severity': "Sévérité & Profil de Risque",
        'chart_avg_delay_min': "Retard moyen (min)",
        'chart_traffic_volume': "Volume de Trafic",
        'chart_impact': "% d'impact",
        'cause_external': 'Externes',
        'cause_infra': 'Infrastructure',
        'cause_traffic': 'Gestion Trafic',
        'cause_rolling_stock': 'Matériel Roulant',
        'cause_station_ops': 'Opérations en Gare',
        'cause_passengers': 'Flux Voyageurs',
        'sev_light': 'Léger (>15m)',
        'sev_moderate': 'Modéré (>30m)',
        'sev_severe': 'Sévère (>60m)',
        'error_analysis': "Erreur d'analyse",
        'info_check_db': "Vérifiez la structure de la base de données ou relancez le pipeline.",
        'terminal_version': "Terminal Expert v2.1",
        'liaison': "Liaison",
        'lang_label': "Langue",
        'desc_dynamic': "Analyse de l'évolution temporelle des retards. Les pics indiquent des périodes de forte congestion ou des incidents majeurs.",
        'desc_root_cause': "Répartition des retards par responsabilité. Permet d'identifier si les problèmes sont structurels (infra) ou opérationnels.",
        'desc_severity': "Analyse de la distribution de l'impact. Un taux élevé de retards >60m indique une faible résilience du réseau.",
        'section_insights': "Insights Actionnables",
        'insight_top_delay': "Liaison la plus critique",
        'insight_primary_cause': "Cause principale",
        'insight_reliability': "Indice de fiabilité",
    },
    'en': {
        'page_title': "SNCF DelayFlow Pro | Expert View",
        'main_title': "SNCF DelayFlow",
        'expert': "Expert",
        'subtitle': "Advanced performance diagnostics & root cause analysis.",
        'controls': "Controls",
        'network_axes': "Network Axes",
        'origin_stations': "Origin Stations",
        'terminal_info': "Expert Terminal connected to SNCF OpenData Mirror.",
        'kpi_avg_delay': "Avg Delay",
        'kpi_regularity': "Regularity",
        'kpi_scheduled': "Scheduled",
        'kpi_severe': "Severe (>60m)",
        'kpi_active_routes': "Active Routes",
        'section_dynamic': "Operational Dynamics",
        'section_root_cause': "Root Cause Diagnosis",
        'section_severity': "Severity & Risk Profile",
        'chart_avg_delay_min': "Avg Delay (min)",
        'chart_traffic_volume': "Traffic Volume",
        'chart_impact': "% impact",
        'cause_external': 'External',
        'cause_infra': 'Infrastructure',
        'cause_traffic': 'Traffic Management',
        'cause_rolling_stock': 'Rolling Stock',
        'cause_station_ops': 'Station Operations',
        'cause_passengers': 'Passenger Flow',
        'sev_light': 'Light (>15m)',
        'sev_moderate': 'Moderate (>30m)',
        'sev_severe': 'Severe (>60m)',
        'error_analysis': "Analysis Error",
        'info_check_db': "Check database structure or restart pipeline.",
        'terminal_version': "Expert Terminal v2.1",
        'liaison': "Route",
        'lang_label': "Language",
        'desc_dynamic': "Time-series analysis of delays. Peaks indicate periods of high congestion or major incidents.",
        'desc_root_cause': "Breakdown of delays by responsibility. Helps identify if issues are structural (infra) or operational.",
        'desc_severity': "Impact distribution analysis. A high rate of delays >60m indicates low network resilience.",
        'section_insights': "Actionable Insights",
        'insight_top_delay': "Most Critical Route",
        'insight_primary_cause': "Primary Cause",
        'insight_reliability': "Reliability Index",
    }
}

# Get language from query params (compat Streamlit versions)
try:
    _qp = st.query_params  # type: ignore[attr-defined]
    _lang = _qp.get("lang", "fr")
except AttributeError:
    _qp = st.experimental_get_query_params()
    _lang = _qp.get("lang", ["fr"])

# Normalize (experimental_get_query_params returns lists)
lang = _lang[0] if isinstance(_lang, (list, tuple)) else _lang
lang = lang if lang in LANGS else "fr"

t = LANGS[lang]

# Configuration de la page
st.set_page_config(
    page_title=t['page_title'],
    page_icon="🚄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Inject CSS via st.html() — bypasses Streamlit's markdown style stripping ---
st.html("""
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.2/css/all.min.css">
<style>
.stApp {
    background: #f8f9fa;
    color: #212529;
}
[data-testid="stSidebar"] {
    background-color: #ffffff;
    border-right: 1px solid #dee2e6;
}
.kpi-card {
    background: #ffffff;
    border: 1px solid #dee2e6;
    border-radius: 12px;
    padding: 24px;
    text-align: center;
    box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06);
}
.kpi-icon i {
    font-size: 1.8rem;
    color: #007bff;
    margin-bottom: 12px;
    display: block;
}
.kpi-value {
    font-size: 2.2rem;
    font-weight: 800;
    color: #212529;
    letter-spacing: -1px;
}
.kpi-label {
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #6c757d;
    margin-top: 8px;
}
.section-header {
    border-left: 4px solid #007bff;
    padding-left: 15px;
    margin: 40px 0 25px 0;
    font-size: 1.1rem;
    text-transform: uppercase;
    letter-spacing: 2px;
    font-weight: 700;
    color: #212529;
}
h1, h2, h3 { color: #212529; font-weight: 700; }
.main-title {
    font-size: 2.8rem;
    background: linear-gradient(90deg, #212529, #007bff);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0;
}
.lang-switcher {
    display: flex;
    gap: 8px;
    align-items: center;
    padding: 6px 0;
    font-family: sans-serif;
    font-size: 0.85rem;
}
.lang-switcher a {
    text-decoration: none;
    padding: 3px 8px;
    border-radius: 4px;
    font-weight: 600;
}
.lang-switcher a.active {
    background: #007bff;
    color: #fff !important;
}
.lang-switcher a.inactive {
    color: #6c757d !important;
}
.lang-switcher a.inactive:hover {
    color: #212529 !important;
}
</style>
""")

# --- Fonctions de chargement des données (Cache) ---

@st.cache_data
def load_data_from_db(db_path: Path):
    """Charge les tables principales depuis SQLite."""
    conn = sqlite3.connect(db_path)
    df_liaisons = pd.read_sql("SELECT * FROM liaisons", conn)
    df_axes = pd.read_sql("SELECT * FROM axes", conn)
    conn.close()
    df_liaisons['Date'] = pd.to_datetime(df_liaisons['Date'])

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
st.markdown(f'<h1 class="main-title">{t["main_title"]} <span style="font-weight: 200;">{t["expert"]}</span></h1>', unsafe_allow_html=True)
st.markdown(t["subtitle"])

try:
    df_liaisons, df_axes = load_data_from_db(db_path)

    # --- SIDEBAR ---
    st.sidebar.markdown(f"### <i class='fa-solid fa-sliders'></i> {t['controls']}", unsafe_allow_html=True)

    # Language switcher — rendered via st.sidebar.html() to avoid style bleed
    st.sidebar.html(f"""
        <div class="lang-switcher">
            <i class="fa-solid fa-language" style="color:#6c757d;"></i>
            <a href="?lang=en" target="_self" class="{'active' if lang == 'en' else 'inactive'}">EN</a>
            <a href="?lang=fr" target="_self" class="{'active' if lang == 'fr' else 'inactive'}">FR</a>
        </div>
    """)
    st.sidebar.markdown("---")

    # Filters
    all_axes = sorted(df_axes['Axe'].unique())
    selected_axes = st.sidebar.multiselect(t["network_axes"], all_axes, default=all_axes)

    df_axes_filtered = df_axes[df_axes['Axe'].isin(selected_axes)]
    df_filtered_by_axe = df_liaisons[df_liaisons['Axe_Computed'].isin(selected_axes)]

    all_gares = sorted(df_filtered_by_axe['Gare de départ'].unique())
    selected_gares = st.sidebar.multiselect(t["origin_stations"], all_gares, default=[])

    df_filtered = df_filtered_by_axe[df_filtered_by_axe['Gare de départ'].isin(selected_gares)] if selected_gares else df_filtered_by_axe

    st.sidebar.markdown("---")
    st.sidebar.info(t["terminal_info"])

    # --- ROW 1: KPIs ---
    col1, col2, col3, col4, col5 = st.columns(5)

    avg_delay = df_filtered["Retard moyen de tous les trains à l'arrivée"].mean()
    total_trains = df_filtered["Nombre de circulations prévues"].sum()
    avg_punctuality = df_axes_filtered["Régularité composite"].mean() if not df_axes_filtered.empty else 0
    severe_rate = (df_filtered["Nombre trains en retard > 60min"].sum() / total_trains) * 100 if total_trains > 0 else 0

    with col1: render_kpi(t["kpi_avg_delay"], f"{avg_delay:.1f}m", "fa-solid fa-clock")
    with col2: render_kpi(t["kpi_regularity"], f"{avg_punctuality:.1f}%", "fa-solid fa-circle-check")
    with col3: render_kpi(t["kpi_scheduled"], f"{int(total_trains/1000):,}k", "fa-solid fa-train-subway")
    with col4: render_kpi(t["kpi_severe"], f"{severe_rate:.2f}%", "fa-solid fa-triangle-exclamation")
    with col5: render_kpi(t["kpi_active_routes"], f"{len(df_filtered['Gare de départ'].unique())}", "fa-solid fa-route")

    # --- PRE-CALCULATIONS FOR INSIGHTS ---
    cause_cols = {
        t['cause_external']: 'Prct retard pour causes externes',
        t['cause_infra']: 'Prct retard pour cause infrastructure',
        t['cause_traffic']: 'Prct retard pour cause gestion trafic',
        t['cause_rolling_stock']: 'Prct retard pour cause matériel roulant',
        t['cause_station_ops']: 'Prct retard pour cause gestion en gare et réutilisation de matériel',
        t['cause_passengers']: 'Prct retard pour cause prise en compte voyageurs (affluence, gestions PSH, correspondances)'
    }
    causes_summary = {label: df_filtered[col].mean() for label, col in cause_cols.items()}
    df_causes = pd.DataFrame(list(causes_summary.items()), columns=['Cause', 'Pourcentage'])

    # --- ROW 1.5: ACTIONABLE INSIGHTS ---
    st.markdown(f'<div class="section-header"><i class="fa-solid fa-lightbulb"></i> {t["section_insights"]}</div>', unsafe_allow_html=True)

    ins_col1, ins_col2, ins_col3 = st.columns(3)

    # Logic for Insights
    top_route_idx = df_filtered.groupby(['Gare de départ', 'Gare d\'arrivée'])["Retard moyen de tous les trains à l'arrivée"].mean().idxmax()
    primary_cause_label = df_causes.loc[df_causes['Pourcentage'].idxmax(), 'Cause']
    reliability_idx = max(0, 100 - (avg_delay * 2) - (severe_rate * 5))

    with ins_col1:
        st.metric(t["insight_top_delay"], f"{top_route_idx[0]} → {top_route_idx[1]}")
    with ins_col2:
        st.metric(t["insight_primary_cause"], primary_cause_label)
    with ins_col3:
        st.metric(t["insight_reliability"], f"{reliability_idx:.1f}/100")

    # --- ROW 2: TEMPORAL & DISTRIBUTION ---
    st.markdown(f'<div class="section-header"><i class="fa-solid fa-chart-line"></i> {t["section_dynamic"]}</div>', unsafe_allow_html=True)
    st.info(t["desc_dynamic"])
    c1, c2 = st.columns([2, 1])

    with c1:
        df_time = df_filtered.groupby('Date')["Retard moyen de tous les trains à l'arrivée"].mean().reset_index()
        fig_time = px.area(df_time, x='Date', y="Retard moyen de tous les trains à l'arrivée", 
                          color_discrete_sequence=['#58a6ff'], template="plotly_white")
        fig_time.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=0, r=0, t=40, b=0), height=350,
            xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor='#dee2e6'),
            yaxis_title=t["chart_avg_delay_min"])
        st.plotly_chart(fig_time, use_container_width=True)

    with c2:
        df_axe_perf = df_axes_filtered.groupby('Axe')["Régularité composite"].mean().reset_index()
        fig_pie = px.pie(df_axe_perf, values="Régularité composite", names='Axe', hole=0.6,
                        template="plotly_white", color_discrete_sequence=px.colors.sequential.Blues_r)
        fig_pie.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=0, r=0, t=40, b=0), height=350, showlegend=False
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # --- ROW 3: ROOT CAUSE ANALYSIS ---
    st.markdown(f'<div class="section-header"><i class="fa-solid fa-magnifying-glass-chart"></i> {t["section_root_cause"]}</div>', unsafe_allow_html=True)
    st.info(t["desc_root_cause"])
    c3, c4 = st.columns([3, 2])

    with c3:
        fig_causes = px.bar(df_causes, x='Pourcentage', y='Cause', orientation='h', 
                           color='Pourcentage', color_continuous_scale='Blues', template="plotly_white")
        fig_causes.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=0, r=0, t=20, b=0), height=400, xaxis_title=t["chart_impact"])
        st.plotly_chart(fig_causes, use_container_width=True)

    with c4:
        fig_corr = px.scatter(df_filtered, x="Nombre de circulations prévues", y="Retard moyen de tous les trains à l'arrivée",
                             opacity=0.4, template="plotly_white", color_discrete_sequence=['#58a6ff'])
        fig_corr.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=0, r=0, t=20, b=0), height=400,
            xaxis_title=t["chart_traffic_volume"], yaxis_title=t["chart_avg_delay_min"])
        st.plotly_chart(fig_corr, use_container_width=True)

    # --- ROW 4: SEVERITY & CRITICAL ROUTES ---
    st.markdown(f'<div class="section-header"><i class="fa-solid fa-biohazard"></i> {t["section_severity"]}</div>', unsafe_allow_html=True)
    st.info(t["desc_severity"])
    c5, c6 = st.columns([1, 2])
    with c5:
        sev_data = {
            t['sev_light']: df_filtered["Nombre trains en retard > 15min"].sum(),
            t['sev_moderate']: df_filtered["Nombre trains en retard > 30min"].sum(),
            t['sev_severe']: df_filtered["Nombre trains en retard > 60min"].sum()
        }
        df_sev = pd.DataFrame(list(sev_data.items()), columns=['Tranche', 'Nombre'])
        fig_sev = px.bar(df_sev, x='Tranche', y='Nombre', color='Nombre', color_continuous_scale='Reds', template="plotly_white")
        fig_sev.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            margin=dict(l=0, r=0, t=20, b=0), height=400, showlegend=False)
        st.plotly_chart(fig_sev, use_container_width=True)

    with c6:
        top_delays = df_filtered.groupby(['Gare de départ', "Gare d'arrivée"])["Retard moyen de tous les trains à l'arrivée"].mean().sort_values(ascending=False).head(10).reset_index()
        top_delays['Liaison'] = top_delays['Gare de départ'] + " → " + top_delays["Gare d'arrivée"]
        fig_bar = px.bar(top_delays, x="Retard moyen de tous les trains à l'arrivée", y='Liaison',
                        orientation='h', color="Retard moyen de tous les trains à l'arrivée",
                        color_continuous_scale='Reds', template="plotly_white")
        fig_bar.update_layout(
            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
            xaxis_title=t["chart_avg_delay_min"], yaxis_title="", margin=dict(l=0, r=0, t=20, b=0), height=400)
        st.plotly_chart(fig_bar, use_container_width=True)

except Exception as e:
    st.error(f"{t['error_analysis']} : {e}")
    st.info(t["info_check_db"])

st.sidebar.markdown("---")
st.sidebar.markdown(f"<div style='font-size: 0.8rem; color: #8b949e;'><i class='fa-solid fa-terminal'></i> {t['terminal_version']}</div>", unsafe_allow_html=True)