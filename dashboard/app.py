"""
Aplicación principal del dashboard financiero
"""
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import requests
from datetime import datetime, timedelta
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import DEFAULT_TICKERS
from src.storage.delta_manager import DeltaManager

# Configuración de página
st.set_page_config(
    page_title="Financial Terminal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizado
with open('dashboard/assets/style.css') as f:
    st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

class FinancialDashboard:
    """Dashboard principal"""
    
    def __init__(self):
        self.delta_manager = DeltaManager()
        self.tickers = DEFAULT_TICKERS
        
    def render_sidebar(self):
        """Renderiza la barra lateral"""
        with st.sidebar:
            st.image("dashboard/assets/logo.png", width=200)
            st.title("📊 Financial Terminal")
            st.markdown("---")
            
            # Selector de ticker
            selected_ticker = st.selectbox(
                "Select Ticker",
                self.tickers,
                index=0
            )
            
            # Rango de fechas
            col1, col2 = st.columns(2)
            with col1:
                start_date = st.date_input(
                    "Start Date",
                    datetime.now() - timedelta(days=30)
                )
            with col2:
                end_date = st.date_input(
                    "End Date",
                    datetime.now()
                )
            
            # Métricas a mostrar
            st.markdown("### Metrics Configuration")
            show_technical = st.checkbox("Technical Indicators", value=True)
            show_fundamental = st.checkbox("Fundamental Metrics", value=True)
            
            return {
                'ticker': selected_ticker,
                'start_date': start_date,
                'end_date': end_date,
                'show_technical': show_technical,
                'show_fundamental': show_fundamental
            }
    
    def render_price_chart(self, ticker, start_date, end_date, show_technical):
        """Renderiza el gráfico de precios"""
        # Cargar datos
        df = self.delta_manager.get_prices(ticker, start_date, end_date)
        
        if df.empty:
            st.warning(f"No data available for {ticker}")
            return
        
        # Crear figura con subplots
        fig = make_subplots(
            rows=3 if show_technical else 2,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            row_heights=[0.6, 0.2, 0.2] if show_technical else [0.7, 0.3],
            subplot_titles=("Price Action", "Volume", "Technical Indicators") if show_technical else ("Price Action", "Volume")
        )
        
        # Candlestick chart
        fig.add_trace(
            go.Candlestick(
                x=df['timestamp'],
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name=ticker
            ),
            row=1, col=1
        )
        
        # Volumen
        colors = ['red' if close < open else 'green' for close, open in zip(df['close'], df['open'])]
        fig.add_trace(
            go.Bar(
                x=df['timestamp'],
                y=df['volume'],
                name="Volume",
                marker_color=colors
            ),
            row=2, col=1
        )
        
        # Indicadores técnicos
        if show_technical:
            # SMA 20
            df['sma_20'] = df['close'].rolling(window=20).mean()
            fig.add_trace(
                go.Scatter(
                    x=df['timestamp'],
                    y=df['sma_20'],
                    name="SMA 20",
                    line=dict(color='orange', width=1)
                ),
                row=1, col=1
            )
            
            # RSI
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))
            
            fig.add_trace(
                go.Scatter(
                    x=df['timestamp'],
                    y=df['rsi'],
                    name="RSI",
                    line=dict(color='purple', width=1)
                ),
                row=3, col=1
            )
            
            # Líneas de referencia RSI
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=3, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green", row=3, col=1)
        
        # Actualizar layout
        fig.update_layout(
            title=f"{ticker} - Price Analysis",
            xaxis_title="Date",
            yaxis_title="Price (USD)",
            height=800,
            showlegend=True,
            xaxis_rangeslider_visible=False
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Mostrar estadísticas
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            current_price = df['close'].iloc[-1]
            prev_price = df['close'].iloc[-2] if len(df) > 1 else current_price
            change = ((current_price - prev_price) / prev_price) * 100
            st.metric("Current Price", f"${current_price:.2f}", f"{change:.2f}%")
        
        with col2:
            high_52w = df['high'].max()
            low_52w = df['low'].min()
            st.metric("52-Week Range", f"${low_52w:.2f} - ${high_52w:.2f}")
        
        with col3:
            avg_volume = df['volume'].mean()
            st.metric("Avg Volume", f"{avg_volume:,.0f}")
        
        with col4:
            volatility = df['returns'].std() * (252 ** 0.5) if 'returns' in df.columns else None
            if volatility:
                st.metric("Annual Volatility", f"{volatility:.2%}")
    
    def render_fundamentals(self, ticker):
        """Renderiza datos fundamentales"""
        st.subheader("Fundamental Analysis")
        
        df = self.delta_manager.get_fundamentals(ticker)
        
        if df.empty:
            st.info("Fundamental