"""
Dashboard de inversión de largo plazo - 5 años de datos
Visualización de tendencias, scoring y señales técnicas
Con categorías por sector, filtros por recomendación y selector de período
VERSIÓN CON NOMBRES COMPLETOS DE STOCKS Y OPORTUNIDADES DE COMPRA
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import DATA_DIR
from config.all_tickers import TICKERS_BY_CATEGORY
from src.analytics.long_term_scoring import LongTermScorer
from src.analytics.correction_detector import QualityStockAnalyzer

# Configuración de página
st.set_page_config(
    page_title="Long Term Investment Dashboard",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Título
st.title("📈 Long Term Investment Dashboard - 5 Years Analysis")
st.markdown("Análisis de inversión a largo plazo basado en 5 años de datos históricos")
st.markdown("---")

# Mapeo de categorías a nombres en español
CATEGORY_NAMES = {
    "financial_services": "🏦 Servicios Financieros",
    "healthcare": "🏥 Salud",
    "infrastructure_energy": "🏗️ Infraestructura y Energía",
    "consumer_discretionary": "🛒 Consumo Discrecional",
    "software_ai_data": "💻 Software, Datos e IA",
    "tech_semiconductors": "🚀 Tecnología y Semiconductores"
}

# Colores por categoría
CATEGORY_COLORS = {
    "financial_services": "#2E86C1",
    "healthcare": "#28B463",
    "infrastructure_energy": "#F39C12",
    "consumer_discretionary": "#E74C3C",
    "software_ai_data": "#9B59B6",
    "tech_semiconductors": "#E67E22"
}

# Mapeo de períodos
PERIODS = {
    "5 años": 1825,
    "1 año": 365,
    "6 meses": 180,
    "3 meses": 90,
    "1 mes": 30,
    "1 semana": 7,
    "1 día": 1
}

# Cargar datos enriquecidos de 5 años
@st.cache_data(ttl=3600)
def load_5years_data():
    """Carga los datos enriquecidos de 5 años"""
    data_path = DATA_DIR / "bronze" / "5years" / "all_5years_enriched.parquet"
    
    if not data_path.exists():
        st.error("❌ No se encontraron datos enriquecidos de 5 años")
        st.info("Ejecuta primero: python scripts/enrich_stock_names.py")
        return None
    
    df = pd.read_parquet(data_path)
    
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
    elif 'Date' in df.columns:
        df['date'] = pd.to_datetime(df['Date'])
    
    return df

# Cargar nombres de stocks
@st.cache_data(ttl=3600)
def load_stock_names():
    """Carga los nombres de los stocks"""
    names_path = DATA_DIR / "bronze" / "5years" / "stock_names.parquet"
    
    if not names_path.exists():
        return None
    
    return pd.read_parquet(names_path)

# Construir diccionario para mostrar nombres
def get_stock_display_dict(df_names):
    if df_names is None:
        return {}
    return dict(zip(df_names['ticker'], df_names['name']))

# Obtener stocks por categoría con nombres
def get_stocks_by_category(df, df_names):
    stock_category = {}
    
    for category, stocks in TICKERS_BY_CATEGORY.items():
        for stock in stocks:
            stock_category[stock] = category
    
    categories = {
        "financial_services": [],
        "healthcare": [],
        "infrastructure_energy": [],
        "consumer_discretionary": [],
        "software_ai_data": [],
        "tech_semiconductors": []
    }
    
    if df is not None:
        available_stocks = df['ticker'].unique()
        
        for stock in available_stocks:
            category = stock_category.get(stock)
            if category and category in categories:
                name = df_names[df_names['ticker'] == stock]['name'].iloc[0] if df_names is not None else stock
                categories[category].append({'ticker': stock, 'name': name})
    
    return categories

# Calcular scoring para múltiples stocks
@st.cache_data(ttl=3600)
def calculate_scores_for_stocks(stocks_list, df):
    scorer = LongTermScorer()
    scores = {}
    
    for stock in stocks_list:
        ticker = stock if isinstance(stock, str) else stock['ticker']
        stock_data = df[df['ticker'] == ticker].sort_values('date')
        if not stock_data.empty and len(stock_data) >= 200:
            try:
                result = scorer.calculate(ticker, stock_data)
                scores[ticker] = {
                    'score': result.get('long_term_score', 0),
                    'trend_score': result.get('trend_score', 0),
                    'cycle_score': result.get('cycle_score', 0),
                    'consistency_score': result.get('consistency_score', 0),
                    'current_price': result.get('current_price', 0)
                }
            except:
                scores[ticker] = {'score': 0, 'current_price': 0}
        else:
            scores[ticker] = {'score': 0, 'current_price': 0}
    
    return scores

# Calcular indicadores para un stock
def calculate_indicators(stock_data):
    if stock_data.empty or len(stock_data) < 50:
        return None
    
    close = stock_data['close']
    
    sma_50 = close.rolling(window=50).mean()
    sma_200 = close.rolling(window=200).mean() if len(close) >= 200 else None
    
    golden_cross = None
    death_cross = None
    if sma_200 is not None:
        golden_cross = (sma_50 > sma_200) & (sma_50.shift(1) <= sma_200.shift(1))
        death_cross = (sma_50 < sma_200) & (sma_50.shift(1) >= sma_200.shift(1))
    
    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    
    return {
        'sma_50': sma_50,
        'sma_200': sma_200,
        'golden_cross': golden_cross,
        'death_cross': death_cross,
        'rsi': rsi
    }

# Calcular scoring de largo plazo para un stock individual
def calculate_long_term_score(stock, stock_data):
    scorer = LongTermScorer()
    try:
        result = scorer.calculate(stock, stock_data)
        return result
    except Exception as e:
        return {'long_term_score': 0, 'error': str(e)}

# Obtener recomendación basada en score
def get_recommendation(score):
    if score >= 60:
        return "🟢 COMPRAR", "green"
    elif score >= 40:
        return "🟡 MANTENER", "yellow"
    else:
        return "🔴 EVITAR", "red"

# Sidebar
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/investment-portfolio.png", width=80)
    st.title("📊 Long Term Dashboard")
    st.markdown("---")
    
    view_mode = st.radio(
        "Vista",
        ["📈 Análisis Individual", "🔥 Oportunidades de Compra", "📊 Scoring General"]
    )
    
    df = load_5years_data()
    df_names = load_stock_names()
    stock_display = get_stock_display_dict(df_names)
    
    if df is not None:
        stocks_by_category = get_stocks_by_category(df, df_names)
        
        st.subheader("📂 Categoría")
        selected_category = st.selectbox(
            "Selecciona una categoría",
            list(CATEGORY_NAMES.keys()),
            format_func=lambda x: CATEGORY_NAMES[x]
        )
        
        stocks_in_category = stocks_by_category.get(selected_category, [])
        
        if stocks_in_category:
            with st.spinner("Calculando scores..."):
                scores_dict = calculate_scores_for_stocks(stocks_in_category, df)
            
            stocks_with_rec = []
            for stock_info in stocks_in_category:
                ticker = stock_info['ticker']
                name = stock_info['name']
                score_info = scores_dict.get(ticker, {'score': 0})
                rec, color = get_recommendation(score_info['score'])
                stocks_with_rec.append({
                    'ticker': ticker,
                    'name': name,
                    'score': score_info['score'],
                    'recommendation': rec,
                    'color': color,
                    'price': score_info.get('current_price', 0)
                })
            
            stocks_with_rec.sort(key=lambda x: x['score'], reverse=True)
            
            st.subheader("🔍 Filtrar por Recomendación")
            filter_options = ["Todos", "🟢 COMPRAR", "🟡 MANTENER", "🔴 EVITAR"]
            selected_filter = st.selectbox("Mostrar solo:", filter_options)
            
            if selected_filter != "Todos":
                stocks_with_rec = [s for s in stocks_with_rec if s['recommendation'] == selected_filter]
            
            st.subheader(f"📋 Stocks ({len(stocks_with_rec)})")
            
            for s in stocks_with_rec:
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    st.markdown(f"**{s['ticker']}**")
                    st.caption(f"{s['name'][:40]}..." if len(s['name']) > 40 else s['name'])
                with col2:
                    st.markdown(f"Score: {s['score']:.0f}")
                with col3:
                    st.markdown(f"{s['recommendation']}")
                
                st.progress(min(s['score'] / 100, 1.0))
                st.caption(f"💰 ${s['price']:.2f}")
                st.markdown("---")
            
            st.subheader("📊 Seleccionar Stock")
            selected_stock_info = st.selectbox(
                "Elige un stock para análisis detallado",
                stocks_with_rec,
                format_func=lambda x: f"{x['ticker']} - {x['name'][:50]}"
            )
            selected_stock = selected_stock_info['ticker'] if selected_stock_info else None
        else:
            st.warning(f"No hay stocks disponibles en {CATEGORY_NAMES[selected_category]}")
            selected_stock = None
        
        st.markdown("---")
        
        st.subheader("📅 Período del Gráfico")
        selected_period = st.selectbox(
            "Selecciona el período",
            list(PERIODS.keys()),
            index=0
        )
        days_to_show = PERIODS[selected_period]
        
        st.markdown("---")
        
        st.subheader("📊 Estadísticas por Categoría")
        for cat, name in CATEGORY_NAMES.items():
            count = len(stocks_by_category.get(cat, []))
            st.caption(f"{name}: {count} stocks")
        
        st.markdown("---")
        
        st.subheader("ℹ️ Sistema")
        st.caption(f"Datos: {len(df):,} registros")
        st.caption(f"Stocks: {df['ticker'].nunique()}")
        st.caption(f"Período: {df['date'].min().date()} → {df['date'].max().date()}")
        
        st.markdown("---")
        st.caption("💡 Golden Cross = 🟢 | Death Cross = 🔴")
        st.caption("📊 Score ≥ 60 = COMPRAR | Score ≥ 40 = MANTENER | Score < 40 = EVITAR")

# ============================================
# VISTA 1: ANÁLISIS INDIVIDUAL
# ============================================
if view_mode == "📈 Análisis Individual" and df is not None and selected_stock:
    
    stock_name = stock_display.get(selected_stock, selected_stock)
    
    stock_category = None
    for cat, stocks in TICKERS_BY_CATEGORY.items():
        if selected_stock in stocks:
            stock_category = cat
            break
    
    category_color = CATEGORY_COLORS.get(stock_category, "#888888") if stock_category else "#888888"
    category_name = CATEGORY_NAMES.get(stock_category, "Otros") if stock_category else "Otros"
    
    scores_dict = calculate_scores_for_stocks([{'ticker': selected_stock, 'name': stock_name}], df)
    stock_score = scores_dict.get(selected_stock, {'score': 0})['score']
    rec, rec_color = get_recommendation(stock_score)
    
    end_date = df['date'].max()
    start_date = end_date - timedelta(days=days_to_show)
    
    stock_data = df[df['ticker'] == selected_stock].sort_values('date')
    stock_data = stock_data[stock_data['date'] >= start_date]
    
    if stock_data.empty:
        st.warning(f"No hay datos para {selected_stock} en el período seleccionado")
        st.stop()
    
    indicators = calculate_indicators(stock_data)
    
    col_title, col_rec = st.columns([3, 1])
    with col_title:
        st.markdown(f"## {selected_stock} - {stock_name}")
        st.markdown(f"<span style='color:{category_color}'>●</span> Categoría: {category_name}", unsafe_allow_html=True)
    with col_rec:
        st.markdown(f"## {rec}")
        st.markdown(f"Score: {stock_score:.0f}/100")
    
    st.markdown("---")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    current_price = stock_data['close'].iloc[-1]
    
    if len(stock_data) > 1:
        price_start = stock_data['close'].iloc[0]
        price_end = stock_data['close'].iloc[-1]
        period_return = ((price_end - price_start) / price_start) * 100
    else:
        period_return = 0
    
    with col1:
        st.metric("💰 Precio Actual", f"${current_price:.2f}", f"{period_return:+.1f}%")
    with col2:
        st.metric("📊 Score Largo Plazo", f"{stock_score:.0f}/100")
    with col3:
        if indicators and indicators['sma_200'] is not None and not indicators['sma_200'].isna().all():
            sma_200_val = indicators['sma_200'].iloc[-1] if not indicators['sma_200'].empty else 0
            if sma_200_val > 0:
                vs_sma200 = ((current_price - sma_200_val) / sma_200_val) * 100
                st.metric("SMA 200", f"${sma_200_val:.2f}", f"{vs_sma200:+.1f}%")
            else:
                st.metric("SMA 200", "N/A")
        else:
            st.metric("SMA 200", "N/A")
    with col4:
        if indicators and not indicators['rsi'].isna().all():
            rsi_val = indicators['rsi'].iloc[-1] if not indicators['rsi'].empty else 50
            if rsi_val > 70:
                rsi_status = "🔴 Sobrecompra"
            elif rsi_val < 30:
                rsi_status = "🟢 Sobreventa"
            else:
                rsi_status = "⚪ Neutral"
            st.metric("RSI (14)", f"{rsi_val:.1f}", rsi_status)
        else:
            st.metric("RSI (14)", "N/A")
    with col5:
        if indicators:
            if indicators['golden_cross'] is not None and not indicators['golden_cross'].empty:
                last_gc = indicators['golden_cross'].iloc[-1] if not indicators['golden_cross'].empty else False
                last_dc = indicators['death_cross'].iloc[-1] if indicators['death_cross'] is not None and not indicators['death_cross'].empty else False
                if last_gc:
                    st.metric("📈 Señal", "GOLDEN CROSS", "ALCISTA", delta_color="normal")
                elif last_dc:
                    st.metric("📉 Señal", "DEATH CROSS", "BAJISTA", delta_color="inverse")
                else:
                    st.metric("📊 Señal", "NEUTRAL", "")
            else:
                st.metric("📊 Señal", "NEUTRAL", "")
    
    st.markdown("---")
    st.caption(f"📅 Período mostrado: {selected_period} ({start_date.date()} → {end_date.date()})")
    st.markdown("---")
    
    st.subheader(f"📈 {selected_stock} - {stock_name[:50]} - Análisis de Precio y Tendencia ({selected_period})")
    
    if indicators and indicators['sma_200'] is not None and len(stock_data) >= 50:
        n_rows = 3
        row_heights = [0.5, 0.25, 0.25]
        subplot_titles = ("Precio y Medias Móviles", "RSI (Relative Strength Index)", "Volumen")
    else:
        n_rows = 2
        row_heights = [0.6, 0.4]
        subplot_titles = ("Precio", "Volumen")
    
    fig = make_subplots(rows=n_rows, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=row_heights, subplot_titles=subplot_titles)
    
    fig.add_trace(go.Scatter(x=stock_data['date'], y=stock_data['close'], mode='lines', name='Precio', line=dict(color=category_color, width=2)), row=1, col=1)
    
    if indicators and indicators['sma_50'] is not None and not indicators['sma_50'].isna().all():
        fig.add_trace(go.Scatter(x=stock_data['date'], y=indicators['sma_50'], mode='lines', name='SMA 50', line=dict(color='#ffaa00', width=1.5, dash='dash')), row=1, col=1)
    
    if indicators and indicators['sma_200'] is not None and not indicators['sma_200'].isna().all():
        fig.add_trace(go.Scatter(x=stock_data['date'], y=indicators['sma_200'], mode='lines', name='SMA 200', line=dict(color='#ff4444', width=1.5, dash='dash')), row=1, col=1)
    
    if indicators and indicators['golden_cross'] is not None and not indicators['golden_cross'].empty:
        gc_dates = stock_data['date'][indicators['golden_cross']]
        gc_prices = stock_data['close'][indicators['golden_cross']]
        if not gc_dates.empty:
            fig.add_trace(go.Scatter(x=gc_dates, y=gc_prices, mode='markers', name='Golden Cross 🟢', marker=dict(color='#00ff00', size=12, symbol='triangle-up')), row=1, col=1)
    
    if indicators and indicators['death_cross'] is not None and not indicators['death_cross'].empty:
        dc_dates = stock_data['date'][indicators['death_cross']]
        dc_prices = stock_data['close'][indicators['death_cross']]
        if not dc_dates.empty:
            fig.add_trace(go.Scatter(x=dc_dates, y=dc_prices, mode='markers', name='Death Cross 🔴', marker=dict(color='#ff0000', size=12, symbol='triangle-down')), row=1, col=1)
    
    if n_rows >= 3 and indicators and not indicators['rsi'].isna().all():
        fig.add_trace(go.Scatter(x=stock_data['date'], y=indicators['rsi'], mode='lines', name='RSI', line=dict(color='#8884d8', width=2)), row=2, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)
        fig.update_yaxes(title_text="RSI", row=2, col=1, range=[0, 100])
    
    volume_row = 2 if n_rows == 2 else 3
    fig.add_trace(go.Bar(x=stock_data['date'], y=stock_data['volume'], name='Volumen', marker_color=category_color, opacity=0.7), row=volume_row, col=1)
    
    fig.update_layout(height=800, showlegend=True, template="plotly_dark", title_text=f"{selected_stock} - {stock_name[:60]} | Análisis Técnico ({selected_period}) | Categoría: {category_name}", hovermode='x unified')
    fig.update_xaxes(title_text="Fecha", row=volume_row, col=1)
    fig.update_yaxes(title_text="Precio ($)", row=1, col=1)
    fig.update_yaxes(title_text="Volumen", row=volume_row, col=1)
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.subheader("📊 Scoring de Largo Plazo")
    full_stock_data = df[df['ticker'] == selected_stock].sort_values('date')
    score_result = calculate_long_term_score(selected_stock, full_stock_data)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("🏆 Score Total", f"{score_result.get('long_term_score', 0):.0f}/100")
        st.caption("Basado en Tendencia (40%) + Ciclo (30%) + Consistencia (30%)")
    with col2:
        st.metric("📈 Tendencia", f"{score_result.get('trend_score', 0):.0f}/100")
        if score_result.get('trend_details', {}).get('reasons'):
            for reason in score_result['trend_details']['reasons'][:2]:
                st.caption(f"• {reason}")
    with col3:
        st.metric("🔄 Consistencia", f"{score_result.get('consistency_score', 0):.0f}/100")
        if 'consistency_details' in score_result:
            cons = score_result['consistency_details']
            st.caption(f"• Años positivos: {cons.get('positive_years', 0)}/{cons.get('total_years', 0)}")
            st.caption(f"• Volatilidad anual: {cons.get('annual_volatility', 0):.1f}%")
    
    if days_to_show >= 365:
        st.subheader("📅 Rendimiento Anual")
        stock_data['year'] = stock_data['date'].dt.year
        yearly_returns = []
        for year in stock_data['year'].unique():
            year_data = stock_data[stock_data['year'] == year]
            if len(year_data) > 0:
                start_price = year_data['close'].iloc[0]
                end_price = year_data['close'].iloc[-1]
                return_pct = ((end_price - start_price) / start_price) * 100
                yearly_returns.append({'year': year, 'return': return_pct})
        
        if yearly_returns:
            df_yearly = pd.DataFrame(yearly_returns)
            fig_yearly = go.Figure(data=[go.Bar(x=df_yearly['year'], y=df_yearly['return'], marker_color=['#00ff00' if x > 0 else '#ff4444' for x in df_yearly['return']], text=[f"{x:+.1f}%" for x in df_yearly['return']], textposition='outside')])
            fig_yearly.update_layout(title=f"{selected_stock} - {stock_name[:40]} - Rendimiento por Año", xaxis_title="Año", yaxis_title="Rendimiento (%)", height=400, template="plotly_dark")
            st.plotly_chart(fig_yearly, use_container_width=True)
    
    st.subheader("🎯 Resumen de Señales")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**📈 Señales Técnicas**")
        if indicators:
            current_rsi = indicators['rsi'].iloc[-1] if not indicators['rsi'].isna().all() else 50
            if current_rsi > 70:
                st.warning(f"🔴 RSI en sobrecompra: {current_rsi:.1f}")
            elif current_rsi < 30:
                st.success(f"🟢 RSI en sobreventa: {current_rsi:.1f}")
            else:
                st.info(f"⚪ RSI neutral: {current_rsi:.1f}")
            
            if indicators['golden_cross'] is not None and not indicators['golden_cross'].empty:
                last_gc = indicators['golden_cross'].iloc[-1] if not indicators['golden_cross'].empty else False
                last_dc = indicators['death_cross'].iloc[-1] if indicators['death_cross'] is not None and not indicators['death_cross'].empty else False
                if last_gc:
                    st.success("🟢 Golden Cross detectado - Señal ALCISTA")
                elif last_dc:
                    st.error("🔴 Death Cross detectado - Señal BAJISTA")
                else:
                    st.info("⚪ Sin cruce de medias - Tendencia NEUTRAL")
            else:
                st.info("⚪ Datos insuficientes para Golden/Death Cross")
    
    with col2:
        st.markdown("**💡 Recomendación**")
        lt_score = score_result.get('long_term_score', 0)
        if lt_score >= 60:
            st.success(f"### 🟢 COMPRAR\nScore: {lt_score:.0f}/100\nFuerte oportunidad de largo plazo")
            st.markdown("**Estrategia sugerida:** Entrada gradual, considerar acumulación")
        elif lt_score >= 40:
            st.warning(f"### 🟡 MANTENER\nScore: {lt_score:.0f}/100\nEsperar mejor momento de entrada")
            st.markdown("**Estrategia sugerida:** Mantener posición existente, no abrir nueva")
        else:
            st.error(f"### 🔴 EVITAR\nScore: {lt_score:.0f}/100\nMejores oportunidades en otros stocks")
            st.markdown("**Estrategia sugerida:** Buscar alternativas, considerar salida")
    
    with st.expander("📊 Ver otros stocks de la misma categoría"):
        if stock_category:
            same_category_stocks = TICKERS_BY_CATEGORY.get(stock_category, [])
            same_category_stocks = [s for s in same_category_stocks if s != selected_stock]
            if same_category_stocks:
                stock_objects = [{'ticker': s, 'name': stock_display.get(s, s)} for s in same_category_stocks[:10]]
                related_scores = calculate_scores_for_stocks(stock_objects, df)
                related_data = []
                for stock in same_category_stocks[:10]:
                    score_info = related_scores.get(stock, {'score': 0, 'current_price': 0})
                    rec, _ = get_recommendation(score_info['score'])
                    related_data.append({'Stock': stock, 'Nombre': stock_display.get(stock, stock)[:35], 'Score': f"{score_info['score']:.0f}", 'Recomendación': rec, 'Precio': f"${score_info['current_price']:.2f}"})
                st.table(pd.DataFrame(related_data))
    
    st.markdown("---")
    st.caption(f"📊 Última actualización: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    st.caption("⚠️ **Disclaimer:** Esta información es solo para fines educativos. No constituye asesoramiento financiero.")

# ============================================
# VISTA 2: OPORTUNIDADES DE COMPRA
# ============================================
elif view_mode == "🔥 Oportunidades de Compra" and df is not None:
    st.header("🔥 Acciones de Calidad en Zona de Corrección")
    st.markdown("""
    Estas son **acciones ganadoras** (empresas líderes globales) que actualmente están en **corrección**.
    Comprar durante correcciones históricamente ha generado retornos superiores.
    """)
    
    analyzer = QualityStockAnalyzer()
    
    all_data = {}
    for ticker in list(analyzer.QUALITY_STOCKS.keys()):
        ticker_data = df[df['ticker'] == ticker].sort_values('date')
        if not ticker_data.empty and len(ticker_data) >= 200:
            all_data[ticker] = (None, ticker_data)
    
    opportunities_df = analyzer.get_buy_opportunities(all_data)
    
    if not opportunities_df.empty:
        # Estadísticas rápidas
        stats = analyzer.get_summary_stats(opportunities_df)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📊 Total Acciones Calidad", stats['total'])
        with col2:
            st.metric("🔥 Oportunidades Fuertes", stats['strong_buys'])
        with col3:
            st.metric("🟢 Oportunidades Parciales", stats['partial_buys'])
        
        st.markdown("---")
        
        # Mostrar oportunidades por categoría
        for category in opportunities_df['category'].unique():
            category_df = opportunities_df[opportunities_df['category'] == category]
            buy_df = category_df[category_df['recommendation'].apply(lambda x: x['action'] in ['🔥 COMPRA FUERTE', '🟢 COMPRA PARCIAL'])]
            
            if not buy_df.empty:
                st.subheader(f"{category}")
                
                for _, row in buy_df.iterrows():
                    with st.container():
                        col1, col2, col3, col4, col5 = st.columns([2, 1.5, 1, 1.5, 1.5])
                        
                        with col1:
                            st.markdown(f"**{row['ticker']}**")
                            st.caption(row['name'][:35])
                        with col2:
                            st.markdown(f"💰 ${row['current_price']:.2f}")
                            st.caption(f"Objetivo: ${row['fair_value']:.2f}")
                        with col3:
                            drawdown = row['correction']['drawdown_all_time'] * 100
                            st.markdown(f"📉 **{drawdown:.0f}%**")
                            st.caption("desde máximos")
                        with col4:
                            discount = row['discount_percent']
                            if discount > 15:
                                st.markdown(f"🔥 **{discount:.0f}%** descuento")
                            else:
                                st.markdown(f"**{discount:.0f}%** descuento")
                        with col5:
                            rec = row['recommendation']
                            if rec['action'] == "🔥 COMPRA FUERTE":
                                st.success(rec['action'])
                            elif rec['action'] == "🟢 COMPRA PARCIAL":
                                st.info(rec['action'])
                            else:
                                st.warning(rec['action'])
                        
                        with st.expander(f"📊 Estrategia para {row['ticker']}"):
                            st.markdown(f"**{rec['strategy']}**")
                            st.markdown(f"Urgencia: {rec['urgency']}")
                            buy_zones = row['correction']['buy_zones']
                            st.markdown("**Zonas de compra escalonada:**")
                            for zone in buy_zones['zones']:
                                st.markdown(f"- {zone['level']}: **${zone['price']:.2f}** (asignar {zone['allocation']})")
                            st.caption(row['correction']['message'])
                        
                        st.markdown("---")
    else:
        st.info("No hay oportunidades significativas en este momento. Las acciones de calidad están cerca de máximos históricos.")
    
    st.markdown("---")
    st.caption(f"📊 Última actualización: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    st.caption("⚠️ **Disclaimer:** Esta información es solo para fines educativos. No constituye asesoramiento financiero.")


# ============================================
# VISTA 3: SCORING GENERAL
# ============================================
elif view_mode == "📊 Scoring General" and df is not None:
    st.header("📊 Scoring General de Stocks")
    st.markdown("Ranking completo de todos los stocks basado en análisis de largo plazo")
    
    # Calcular scores para todos los stocks
    all_tickers = df['ticker'].unique()
    all_stocks = [{'ticker': t, 'name': stock_display.get(t, t)} for t in all_tickers]
    
    with st.spinner("Calculando scores para todos los stocks..."):
        all_scores = calculate_scores_for_stocks(all_stocks, df)
    
    # Crear DataFrame con resultados
    results = []
    for ticker in all_tickers:
        score_info = all_scores.get(ticker, {'score': 0, 'current_price': 0})
        name = stock_display.get(ticker, ticker)
        
        # Determinar categoría
        category = "Otros"
        for cat, stocks in TICKERS_BY_CATEGORY.items():
            if ticker in stocks:
                category = CATEGORY_NAMES.get(cat, cat)
                break
        
        rec, _ = get_recommendation(score_info['score'])
        
        results.append({
            'Ticker': ticker,
            'Nombre': name[:40],
            'Categoría': category,
            'Score': score_info['score'],
            'Recomendación': rec,
            'Precio': score_info['current_price']
        })
    
    df_results = pd.DataFrame(results)
    df_results = df_results.sort_values('Score', ascending=False)
    
    # Filtros
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        category_filter = st.multiselect(
            "Filtrar por Categoría",
            options=df_results['Categoría'].unique(),
            default=[]
        )
    with col_f2:
        min_score = st.slider(
            "Score mínimo",
            min_value=0,
            max_value=100,
            value=40,
            step=5
        )
    
    # Aplicar filtros
    df_filtered = df_results.copy()
    if category_filter:
        df_filtered = df_filtered[df_filtered['Categoría'].isin(category_filter)]
    df_filtered = df_filtered[df_filtered['Score'] >= min_score]
    
    # Mostrar top 20
    st.subheader(f"🏆 Top {min(len(df_filtered), 20)} Stocks por Score")
    
    # Formatear para mostrar
    display_df = df_filtered.head(20).copy()
    display_df['Precio'] = display_df['Precio'].apply(lambda x: f"${x:.2f}")
    display_df['Score'] = display_df['Score'].apply(lambda x: f"{x:.0f}")
    
    st.dataframe(
        display_df[['Ticker', 'Nombre', 'Categoría', 'Score', 'Recomendación', 'Precio']],
        use_container_width=True,
        hide_index=True
    )
    
    # Gráfico de barras de los top scores
    if not df_filtered.empty:
        st.subheader("📊 Distribución de Scores")
        
        top_plot = df_filtered.head(15).copy()
        
        fig_scores = go.Figure(data=[
            go.Bar(
                x=top_plot['Score'],
                y=top_plot['Ticker'],
                orientation='h',
                marker_color=[
                    '#00ff00' if s >= 60 else '#ffaa00' if s >= 40 else '#ff4444'
                    for s in top_plot['Score']
                ],
                text=top_plot['Score'],
                textposition='outside'
            )
        ])
        
        fig_scores.update_layout(
            title="Top 15 Stocks por Score",
            xaxis_title="Score",
            yaxis_title="Ticker",
            height=500,
            template="plotly_dark"
        )
        
        st.plotly_chart(fig_scores, use_container_width=True)
    
    # Exportar opción
    csv = df_results.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Descargar ranking completo (CSV)",
        data=csv,
        file_name=f"stock_ranking_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )
    
    st.markdown("---")
    st.caption(f"📊 Total stocks analizados: {len(df_results)}")
    st.caption("✅ Score ≥ 60 = COMPRAR | Score ≥ 40 = MANTENER | Score < 40 = EVITAR")