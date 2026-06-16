"""
Conector para datos macroeconómicos
Fuentes: FRED, Trading Economics, World Bank, Yahoo Finance
"""
import pandas as pd
import numpy as np
import yfinance as yf
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import json
import time
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

class MacroConnector:
    """Conector para múltiples fuentes de datos macroeconómicos"""
    
    def __init__(self, cache_dir: Path = None):
        self.cache_dir = cache_dir or Path(__file__).parent.parent.parent / "data" / "macro"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Configuración de APIs (puedes obtener keys gratuitas)
        self.fred_api_key = None  # Registrarse en FRED para API key gratuita
        self.trading_economics_api_key = None
        
        # Mapeo de indicadores FRED (códigos)
        self.FRED_INDICATORS = {
            'gdp': 'GDP',                    # PIB
            'gdp_growth': 'GDPC1',           # Crecimiento PIB real
            'inflation': 'CPIAUCSL',         # IPC (inflación)
            'core_inflation': 'CPILFESL',    # Inflación subyacente
            'unemployment': 'UNRATE',        # Tasa desempleo
            'fed_funds': 'FEDFUNDS',         # Tasa de fondos federales
            '10y_yield': 'DGS10',            # Rendimiento bono 10 años
            '2y_yield': 'DGS2',              # Rendimiento bono 2 años
            'pmi': 'NAPM',                   # PMI manufacturero
            'consumer_confidence': 'UMCSENT', # Confianza consumidor
            'retail_sales': 'RETAILSM',      # Ventas minoristas
            'industrial_production': 'INDPRO' # Producción industrial
        }
    
    def _get_etf_for_asset_class(self, asset_class: str) -> str:
        """Obtiene el ETF representativo de cada clase de activo"""
        etf_map = {
            'stocks': 'SPY',       # S&P 500
            'bonds': 'TLT',        # Bonos larga duración
            'bonds_short': 'SHY',  # Bonos corta duración
            'commodities': 'DBC',  # Commodities diversificadas
            'gold': 'GLD',         # Oro
            'oil': 'USO',          # Petróleo
            'real_estate': 'VNQ',  # REITs
            'cash': 'BIL',         # Letras del tesoro
            'emerging': 'EEM',     # Mercados emergentes
            'tech': 'QQQ'          # Tecnología
        }
        return etf_map.get(asset_class, 'SPY')
    
    def get_fred_data(self, indicator_code: str, years: int = 10) -> pd.DataFrame:
        """
        Obtiene datos de FRED (Federal Reserve Economic Data)
        """
        # Simulación con Yahoo Finance (en producción usar API de FRED)
        # FRED API: https://fred.stlouisfed.org/docs/api/fred/
        
        logger.info(f"Obteniendo dato FRED: {indicator_code}")
        
        # Mapeo de indicadores a tickers de Yahoo (solución temporal)
        yahoo_mapping = {
            'GDP': 'SPY',  # Proxy
            'GDPC1': 'SPY',
            'CPIAUCSL': 'TIP',  # ETF de bonos ligados a inflación
            'UNRATE': 'SPY',
            'FEDFUNDS': 'SHY',
            'DGS10': 'TLT',
            'DGS2': 'SHY'
        }
        
        ticker = yahoo_mapping.get(indicator_code, 'SPY')
        stock = yf.Ticker(ticker)
        hist = stock.history(period=f"{years}y")
        
        return hist
    
    def get_fred_indicators(self, indicators: List[str], years: int = 10) -> Dict:
        """Obtiene múltiples indicadores de FRED"""
        results = {}
        for indicator in indicators:
            results[indicator] = self.get_fred_data(indicator, years)
        return results
    
    def get_market_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """
        Obtiene datos de mercado para clases de activos
        """
        asset_classes = ['stocks', 'bonds', 'commodities', 'gold', 'oil', 'real_estate', 'emerging']
        results = {}
        
        for asset in asset_classes:
            ticker = self._get_etf_for_asset_class(asset)
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(start=start_date, end=end_date)
                results[asset] = {
                    'ticker': ticker,
                    'data': hist,
                    'current_price': hist['Close'].iloc[-1] if not hist.empty else None,
                    'return_1y': ((hist['Close'].iloc[-1] / hist['Close'].iloc[-252]) - 1) * 100 if len(hist) >= 252 else 0
                }
            except Exception as e:
                logger.error(f"Error obteniendo {asset}: {e}")
        
        return results
    
    def get_yield_curve(self) -> Dict:
        """
        Obtiene la curva de rendimientos (US Treasury)
        """
        try:
            # ETF de bonos como proxy
            tlt = yf.Ticker('TLT')  # 20+ años
            shy = yf.Ticker('SHY')  # 1-3 años
            ief = yf.Ticker('IEF')  # 7-10 años
            
            yields = {
                '1y': 0.042,  # Ejemplo, en producción obtener de FRED
                '2y': 0.045,
                '5y': 0.048,
                '10y': 0.052,
                '30y': 0.058
            }
            
            # Calcular si la curva está invertida
            inverted = yields['2y'] > yields['10y']
            
            return {
                'yields': yields,
                'inverted': inverted,
                'spread_2_10': yields['10y'] - yields['2y'],
                'spread_2_10_bps': (yields['10y'] - yields['2y']) * 100
            }
        except Exception as e:
            logger.error(f"Error obteniendo curva de rendimientos: {e}")
            return {'yields': {}, 'inverted': False, 'spread_2_10': 0}
    
    def get_inflation_data(self) -> Dict:
        """Obtiene datos de inflación actuales"""
        try:
            # Proxy con TIP (ETF de bonos ligados a inflación)
            tip = yf.Ticker('TIP')
            hist = tip.history(period='1y')
            
            # Estimación simple de inflación
            # En producción usar datos de FRED: CPIAUCSL
            current_inflation = 3.2  # Valor de ejemplo
            
            return {
                'current_inflation': current_inflation,
                'inflation_trend': 'desacelerando' if current_inflation < 3.5 else 'acelerando',
                'real_rates': 0.052 - current_inflation / 100  # 10y yield - inflación
            }
        except Exception as e:
            logger.error(f"Error obteniendo inflación: {e}")
            return {'current_inflation': 3.0, 'inflation_trend': 'estable'}
    
    def get_gdp_data(self) -> Dict:
        """Obtiene datos de GDP"""
        try:
            # Simulación con SPY como proxy de crecimiento
            spy = yf.Ticker('SPY')
            hist = spy.history(period='5y')
            
            if not hist.empty:
                # Crecimiento anual estimado (proxy)
                growth_5y = ((hist['Close'].iloc[-1] / hist['Close'].iloc[0]) ** (1/5) - 1) * 100
            
            return {
                'current_gdp_growth': 2.8,  # Valor de ejemplo
                'trend': 'estable',
                'next_forecast': 2.5
            }
        except Exception as e:
            logger.error(f"Error obteniendo GDP: {e}")
            return {'current_gdp_growth': 2.5, 'trend': 'estable'}
    
    def get_all_macro_data(self) -> Dict:
        """Obtiene todos los datos macro de forma consolidada"""
        
        # Obtener datos de diferentes fuentes
        yield_curve = self.get_yield_curve()
        inflation = self.get_inflation_data()
        gdp = self.get_gdp_data()
        
        # Calcular régimen macro
        regime = self._determine_regime(yield_curve, inflation, gdp)
        
        return {
            'timestamp': datetime.now().isoformat(),
            'yield_curve': yield_curve,
            'inflation': inflation,
            'gdp': gdp,
            'regime': regime,
            'summary': self._generate_summary(regime, yield_curve, inflation, gdp)
        }
    
    def _determine_regime(self, yield_curve: Dict, inflation: Dict, gdp: Dict) -> Dict:
        """Determina el régimen económico actual"""
        # Factores clave
        inverted = yield_curve.get('inverted', False)
        inflation_rate = inflation.get('current_inflation', 3.0)
        gdp_growth = gdp.get('current_gdp_growth', 2.5)
        
        # Matriz de régimen
        if gdp_growth > 3.0 and inflation_rate < 3.0 and not inverted:
            regime = 'growth'          # Crecimiento fuerte
            phase = 'expansion'
            risk_appetite = 'aggressive'
        elif gdp_growth > 2.0 and inflation_rate < 3.0 and not inverted:
            regime = 'stable'          # Estable
            phase = 'late_expansion'
            risk_appetite = 'moderate'
        elif gdp_growth > 1.0 and inflation_rate > 3.0 and not inverted:
            regime = 'inflation'       # Inflación alta
            phase = 'stagflation_risk'
            risk_appetite = 'defensive'
        elif gdp_growth < 1.0 and not inverted:
            regime = 'slowdown'        # Desaceleración
            phase = 'contraction'
            risk_appetite = 'conservative'
        elif inverted and gdp_growth > 1.0:
            regime = 'warning'         # Señal de advertencia
            phase = 'pre_recession'
            risk_appetite = 'defensive'
        elif inverted and gdp_growth < 1.0:
            regime = 'recession'       # Recesión
            phase = 'recession'
            risk_appetite = 'very_conservative'
        else:
            regime = 'neutral'
            phase = 'uncertain'
            risk_appetite = 'moderate'
        
        return {
            'regime': regime,
            'phase': phase,
            'risk_appetite': risk_appetite,
            'inverted_curve': inverted,
            'inflation_rate': inflation_rate,
            'gdp_growth': gdp_growth
        }
    
    def _generate_summary(self, regime: Dict, yield_curve: Dict, inflation: Dict, gdp: Dict) -> str:
        """Genera un resumen en lenguaje natural del entorno macro"""
        summary = f"""
        📊 RESÚMEN MACROECONÓMICO
        
        Régimen: {regime['regime'].upper()}
        Fase del ciclo: {regime['phase']}
        Apoyo al riesgo: {regime['risk_appetite']}
        
        Indicadores clave:
        • Curva de rendimientos: {'Invertida' if yield_curve.get('inverted') else 'Normal'}
        • Spread 2-10 años: {yield_curve.get('spread_2_10_bps', 0):.0f} puntos base
        • Inflación anual: {inflation.get('current_inflation', 0):.1f}%
        • Crecimiento GDP: {gdp.get('current_gdp_growth', 0):.1f}%
        
        Estrategia sugerida: {self._get_strategy_recommendation(regime)}
        """
        return summary
    
    def _get_strategy_recommendation(self, regime: Dict) -> str:
        """Recomendación de estrategia basada en régimen"""
        mapping = {
            'growth': '📈 Rotar a >70% acciones, sobreponderar tecnología y crecimiento',
            'stable': '📊 Mantener 60-70% acciones, balancear con bonos y defensivos',
            'inflation': '🛡️ Protegerse con commodities, bonos ligados a inflación',
            'slowdown': '⚖️ Reducir riesgo, aumentar bonos y dividendos',
            'warning': '⚠️ Preparar defensa, aumentar efectivo y bonos cortos',
            'recession': '🔒 Modo defensivo, bonos largos, efectivo, oro'
        }
        return mapping.get(regime['regime'], '📊 Mantener asignación neutral')