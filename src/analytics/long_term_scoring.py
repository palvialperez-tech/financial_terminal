"""
Motor de scoring especializado para inversión de largo plazo (5 años)
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)


class LongTermScorer:
    """Evaluación para inversión de largo plazo (5 años)"""
    
    def __init__(self):
        # Pesos ajustados para largo plazo
        self.weights = {
            'macro': 0.15,      # Menor peso en macro
            'fundamental': 0.55, # Mayor peso en fundamentales
            'technical': 0.30    # Técnico con foco en tendencias
        }
    
    def calculate_long_term_trend(self, prices: pd.Series) -> Dict:
        """Analiza tendencia de largo plazo (1-5 años)"""
        
        if len(prices) < 200:
            return {'score': 0, 'trend': 'insufficient_data'}
        
        # SMA 50, 200
        sma_50 = prices.rolling(window=50).mean()
        sma_200 = prices.rolling(window=200).mean()
        
        current_price = prices.iloc[-1]
        current_sma_50 = sma_50.iloc[-1]
        current_sma_200 = sma_200.iloc[-1]
        
        # Calcular pendiente de tendencia (regresión lineal últimos 200 días)
        x = np.arange(200)
        y = prices.iloc[-200:].values
        slope = np.polyfit(x, y, 1)[0]
        normalized_slope = (slope / prices.iloc[-200]) * 100
        
        # Evaluación
        score = 0
        reasons = []
        
        # Posición respecto a SMAs
        if current_price > current_sma_200:
            score += 30
            reasons.append("Precio sobre SMA 200 (tendencia larga alcista)")
        elif current_price > current_sma_50:
            score += 15
            reasons.append("Precio sobre SMA 50 (tendencia media alcista)")
        
        # Pendiente de tendencia
        if normalized_slope > 0.05:
            score += 25
            reasons.append(f"Pendiente alcista fuerte ({normalized_slope:.2f}% en 200 días)")
        elif normalized_slope > 0:
            score += 15
            reasons.append(f"Pendiente alcista moderada ({normalized_slope:.2f}%)")
        elif normalized_slope > -0.05:
            score += 5
            reasons.append("Tendencia lateral")
        
        # Golden Cross / Death Cross
        if current_sma_50 > current_sma_200:
            score += 20
            reasons.append("Golden Cross (SMA 50 > SMA 200)")
        else:
            score -= 10
            reasons.append("Death Cross (SMA 50 < SMA 200)")
        
        return {
            'score': min(max(score, 0), 100),
            'trend': 'bullish' if score > 60 else 'bearish' if score < 40 else 'neutral',
            'reasons': reasons,
            'sma_50': current_sma_50,
            'sma_200': current_sma_200,
            'current_price': current_price,
            'slope_pct': normalized_slope
        }
    
    def calculate_cycle_position(self, prices: pd.Series) -> Dict:
        """Determina posición en el ciclo de mercado"""
        
        if len(prices) < 1260:  # 5 años
            return {'score': 0, 'position': 'unknown'}
        
        # Calcular máximo y mínimo de 5 años
        price_5y_high = prices.max()
        price_5y_low = prices.min()
        current_price = prices.iloc[-1]
        
        # Posición en el rango (0-100%)
        position_pct = ((current_price - price_5y_low) / (price_5y_high - price_5y_low)) * 100
        
        # Determinar fase del ciclo
        if position_pct < 20:
            phase = "bottom"  # Fondo
            score = 100  # Mejor momento para comprar
        elif position_pct < 40:
            phase = "early_recovery"
            score = 80
        elif position_pct < 60:
            phase = "mid_cycle"
            score = 50
        elif position_pct < 80:
            phase = "late_cycle"
            score = 20
        else:
            phase = "top"
            score = 0  # Peor momento para comprar
        
        return {
            'score': score,
            'position': phase,
            'position_pct': position_pct,
            'high_5y': price_5y_high,
            'low_5y': price_5y_low,
            'current_price': current_price
        }
    
    def calculate_consistency(self, prices: pd.Series, returns: pd.Series) -> Dict:
        """Mide consistencia del rendimiento a lo largo del tiempo"""
        
        if len(returns) < 252:
            return {'score': 0}
        
        # Rendimiento anual por año
        annual_returns = []
        for year in range(5):
            start_idx = year * 252
            end_idx = min((year + 1) * 252, len(returns))
            if start_idx < len(returns):
                year_return = (prices.iloc[min(end_idx, len(prices)-1)] / prices.iloc[start_idx] - 1) * 100
                annual_returns.append(year_return)
        
        # Porcentaje de años positivos
        positive_years = sum(1 for r in annual_returns if r > 0)
        consistency_pct = (positive_years / len(annual_returns)) * 100
        
        # Desviación estándar de retornos anuales
        if len(annual_returns) > 1:
            annual_volatility = np.std(annual_returns)
        else:
            annual_volatility = 0
        
        score = consistency_pct  # Score base = % años positivos
        
        # Penalizar por alta volatilidad
        if annual_volatility > 30:
            score -= 20
        elif annual_volatility > 20:
            score -= 10
        
        return {
            'score': min(max(score, 0), 100),
            'positive_years': positive_years,
            'total_years': len(annual_returns),
            'consistency_pct': consistency_pct,
            'annual_volatility': annual_volatility,
            'annual_returns': annual_returns
        }
    
    def calculate(self, ticker: str, df_prices: pd.DataFrame) -> Dict:
        """Calcula puntaje completo para largo plazo"""
        
        if df_prices is None or df_prices.empty or len(df_prices) < 500:
            return {
                'long_term_score': 0,
                'trend_score': 0,
                'cycle_score': 0,
                'consistency_score': 0,
                'final_technical_score': 0
            }
        
        close_prices = df_prices['close']
        returns = close_prices.pct_change().dropna()
        
        # 1. Tendencia de largo plazo (40% del técnico)
        trend = self.calculate_long_term_trend(close_prices)
        
        # 2. Posición en el ciclo (30% del técnico)
        cycle = self.calculate_cycle_position(close_prices)
        
        # 3. Consistencia (30% del técnico)
        consistency = self.calculate_consistency(close_prices, returns)
        
        # Score técnico ponderado (escala 0-100)
        technical_score = (
            trend['score'] * 0.40 +
            cycle['score'] * 0.30 +
            consistency['score'] * 0.30
        )
        
        return {
            'long_term_score': technical_score,
            'trend_score': trend['score'],
            'trend_details': trend,
            'cycle_score': cycle['score'],
            'cycle_details': cycle,
            'consistency_score': consistency['score'],
            'consistency_details': consistency,
            'final_technical_score': technical_score,
            'current_price': close_prices.iloc[-1]
        }