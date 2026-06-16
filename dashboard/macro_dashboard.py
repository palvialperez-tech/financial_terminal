"""
Dashboard de visión macroeconómica
Muestra régimen actual y su impacto en la selección de acciones
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.macro.macro_connector import MacroConnector
from src.macro.sector_rotator import SectorRotator

st.set_page_config(
    page_title="Macro Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("🌍 Macroeconomic Dashboard")
st.markdown("Análisis del entorno macroeconómico y su impacto en la selección de acciones")
st.markdown("---")

@st.cache_data(ttl=3600)
def get_macro_data():
    connector = MacroConnector()
    return connector.get_all_macro_data()

# Obtener datos
macro_data = get_macro_data()
regime = macro_data.get('regime', {})

# Inicializar rotador sectorial
sector_rotator = SectorRotator(regime)
sector_weights = sector_rotator.get_sector_weights()
top_sectors = sector_rotator.get_top_sectors(5)

# Mostrar régimen actual
st.subheader("📊 Régimen Económico Actual")

col1, col2, col3 = st.columns(3)

regime_display = {
    'growth': '🟢 CRECIMIENTO',
    'stable': '🟡 ESTABLE',
    'inflation': '🔶 INFLACIÓN ALTA',
    'slowdown': '🟠 DESACELERACIÓN',
    'warning': '⚠️ ADVERTENCIA',
    'recession': '🔴 RECESIÓN',
    'neutral': '⚪ NEUTRAL'
}

with col1:
    st.metric("📈 Régimen", regime_display.get(regime.get('regime', 'neutral'), '⚪ NEUTRAL'))
with col2:
    st.metric("🔄 Fase", regime.get('phase', 'Desconocida').replace('_', ' ').title())
with col3:
    st.metric("🎯 Apoyo al Riesgo", regime.get('risk_appetite', 'moderate').title())

st.markdown("---")

# Sectores favorecidos
st.subheader("📈 Sectores Favorecidos por el Régimen Actual")

col1, col2 = st.columns([2, 1])

with col1:
    # Gráfico de barras de pesos sectoriales
    df_sectors = pd.DataFrame(list(sector_weights.items()), columns=['Sector', 'Peso'])
    df_sectors = df_sectors.sort_values('Peso', ascending=False)
    
    fig = go.Figure(data=[
        go.Bar(
            x=df_sectors['Peso'],
            y=df_sectors['Sector'],
            orientation='h',
            marker_color=['#00ff00' if x >= 1.2 else '#ffaa00' if x >= 0.8 else '#ff4444' for x in df_sectors['Peso']],
            text=df_sectors['Peso'],
            textposition='outside'
        )
    ])
    
    fig.update_layout(
        title="Ponderación de Sectores (1.0 = neutral)",
        xaxis_title="Factor de Ponderación",
        yaxis_title="Sector",
        height=400,
        template="plotly_dark"
    )
    
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.markdown("### 🏆 Top 5 Sectores")
    for sector, weight in top_sectors:
        st.progress(min(weight / 1.5, 1.0), text=f"{sector}: {weight:.1f}x")
    
    st.markdown("---")
    st.markdown("### 📋 Estrategia")
    st.info(sector_rotator.get_sector_recommendation()['strategy_message'])

st.markdown("---")

# Impacto en la selección de acciones
st.subheader("🎯 Impacto en la Selección de Acciones")

col1, col2 = st.columns(2)

with col1:
    st.markdown("**Cómo funciona el ajuste macro:**")
    st.markdown("""
    1. Cada acción tiene un **score base** (Macro + Fundamental + Técnico)
    2. El score se **multiplica** por el peso de su sector
    3. Las acciones en sectores favorecidos reciben un **bonificador**
    4. Las acciones en sectores desfavorecidos reciben un **penalizador**
    """)
    
    st.markdown("**Ejemplo:**")
    st.caption("Acción en sector Tecnología (peso 1.4x)")
    st.caption("Score base: 70 → Score ajustado: 70 × 1.4 = **98**")
    st.caption("✅ La acción sube en el ranking")

with col2:
    st.markdown("**Sectores con mayor bonificación:**")
    
    # Mostrar sectores con peso > 1.0
    for sector, weight in sector_weights.items():
        if weight > 1.0:
            st.success(f"✅ {sector}: +{(weight - 1.0) * 100:.0f}%")
    
    st.markdown("**Sectores con penalización:**")
    for sector, weight in sector_weights.items():
        if weight < 1.0:
            st.warning(f"⚠️ {sector}: -{(1.0 - weight) * 100:.0f}%")

st.markdown("---")

# Recomendación de acciones
st.subheader("📊 Recomendación de Acciones por Sector")

# Simular recomendaciones
recommendations = {
    'growth': {
        'Technology': ['AAPL', 'MSFT', 'NVDA'],
        'Consumer Cyclical': ['AMZN', 'TSLA', 'META'],
        'Semiconductors': ['TSM', 'AVGO', 'AMD']
    },
    'stable': {
        'Technology': ['MSFT', 'AAPL', 'GOOGL'],
        'Healthcare': ['UNH', 'JNJ', 'LLY'],
        'Financial Services': ['JPM', 'V', 'MA']
    },
    'inflation': {
        'Energy': ['XOM', 'CVX', 'BKR'],
        'Materials': ['CAT', 'DE', 'ETN'],
        'Financial Services': ['JPM', 'BAC', 'GS']
    },
    'slowdown': {
        'Healthcare': ['UNH', 'JNJ', 'PFE'],
        'Utilities': ['NEE', 'DUK', 'SO'],
        'Consumer Defensive': ['PG', 'WMT', 'KO']
    },
    'warning': {
        'Healthcare': ['UNH', 'JNJ', 'ABBV'],
        'Utilities': ['NEE', 'DUK', 'SO'],
        'Consumer Defensive': ['PG', 'WMT', 'KO']
    },
    'recession': {
        'Healthcare': ['UNH', 'JNJ', 'PFE'],
        'Utilities': ['NEE', 'DUK', 'SO'],
        'Consumer Defensive': ['PG', 'WMT', 'KO']
    },
    'neutral': {
        'Technology': ['MSFT', 'AAPL', 'NVDA'],
        'Healthcare': ['UNH', 'JNJ', 'LLY'],
        'Financial Services': ['JPM', 'V', 'MA']
    }
}

regime_key = regime.get('regime', 'neutral')
regime_recs = recommendations.get(regime_key, recommendations['neutral'])

for sector, stocks in regime_recs.items():
    weight = sector_weights.get(sector, 1.0)
    color = "🟢" if weight > 1.0 else "🟡" if weight > 0.8 else "🔴"
    st.markdown(f"**{color} {sector}** (peso: {weight:.1f}x)")
    st.caption(f"Acciones destacadas: {', '.join(stocks)}")
    st.markdown("---")

# Resumen ejecutivo
st.subheader("📝 Resumen Ejecutivo")

summary = sector_rotator.get_sector_recommendation()
st.markdown(f"""
**Régimen actual:** {regime_display.get(regime.get('regime', 'neutral'), '⚪ NEUTRAL')}

**Estrategia:** {summary['strategy_message']}

**Sectores recomendados:** {', '.join(summary['top_sectors'])}

**Impacto en acciones:** {summary['adjusted_stocks']}
""")

st.markdown("---")
st.caption(f"📊 Última actualización: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
st.caption("⚠️ **Disclaimer:** Esta información es solo para fines educativos. No constituye asesoramiento financiero.")