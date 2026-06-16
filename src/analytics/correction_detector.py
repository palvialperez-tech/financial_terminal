"""
Detector de correcciones para acciones de alta calidad
Identifica momentos de compra en acciones ganadoras cuando están baratas
Versión ampliada con más acciones de calidad
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional

class CorrectionDetector:
    """Detecta correcciones en acciones de alta calidad"""
    
    def __init__(self):
        self.CORRECTION_THRESHOLDS = {
            "minor": 0.10,
            "moderate": 0.20,
            "major": 0.30,
            "crash": 0.40
        }
    
    def calculate_drawdown(self, prices: pd.Series) -> pd.Series:
        rolling_max = prices.expanding().max()
        drawdown = (prices - rolling_max) / rolling_max
        return drawdown
    
    def get_current_correction(self, ticker: str, prices: pd.Series, dates: pd.Series) -> Dict:
        if len(prices) < 50:
            return {'in_correction': False, 'message': 'Datos insuficientes'}
        
        prices_1y = prices.tail(252)
        high_1y = prices_1y.max()
        current_price = prices.iloc[-1]
        
        drawdown_1y = (current_price - high_1y) / high_1y
        all_time_high = prices.max()
        drawdown_all_time = (current_price - all_time_high) / all_time_high
        
        correction_type = None
        opportunity_level = None
        
        if drawdown_all_time <= -0.40:
            correction_type = "crash"
            opportunity_level = "🔥 EXTREMA - Gran oportunidad"
        elif drawdown_all_time <= -0.30:
            correction_type = "major"
            opportunity_level = "🟢 FUERTE - Excelente oportunidad"
        elif drawdown_all_time <= -0.20:
            correction_type = "moderate"
            opportunity_level = "🟡 MODERADA - Buena oportunidad"
        elif drawdown_all_time <= -0.10:
            correction_type = "minor"
            opportunity_level = "⚪ MENOR - Observar"
        else:
            opportunity_level = "❌ SIN CORRECCIÓN"
        
        buy_zones = self._calculate_buy_zones(current_price, all_time_high, drawdown_all_time)
        
        return {
            'in_correction': drawdown_all_time <= -0.10,
            'drawdown_1y': drawdown_1y,
            'drawdown_all_time': drawdown_all_time,
            'high_1y': high_1y,
            'all_time_high': all_time_high,
            'current_price': current_price,
            'correction_type': correction_type,
            'opportunity_level': opportunity_level,
            'buy_zones': buy_zones,
            'message': self._generate_message(drawdown_all_time, correction_type)
        }
    
    def _calculate_buy_zones(self, current_price: float, all_time_high: float, current_drawdown: float) -> Dict:
        if current_drawdown >= 0:
            return {'strategy': 'Esperar corrección', 'zones': []}
        
        zones = []
        
        # Zona actual
        zones.append({
            'level': 'Zona 1 - Entrada Inicial',
            'price': current_price,
            'drawdown': current_drawdown,
            'allocation': '20-25%'
        })
        
        # Próximas zonas si sigue cayendo
        for i, extra_dd in enumerate([0.10, 0.20, 0.30], start=2):
            target_dd = current_drawdown - extra_dd
            target_price = all_time_high * (1 + target_dd)
            if target_price > 0:
                levels = ["Acumulación", "Compra Fuerte", "Compra Agresiva"]
                zones.append({
                    'level': f'Zona {i} - {levels[i-2]}',
                    'price': target_price,
                    'drawdown': target_dd,
                    'allocation': '20-25%'
                })
        
        return {
            'strategy': 'Compras escalonadas (DCA)',
            'current_drawdown': current_drawdown,
            'zones': zones
        }
    
    def _generate_message(self, drawdown: float, correction_type: str) -> str:
        if drawdown <= -0.40:
            return f"🔥 ¡OPORTUNIDAD EXCEPCIONAL! Corrección severa ({drawdown*100:.0f}%). Momento ideal para entrada agresiva."
        elif drawdown <= -0.30:
            return f"🟢 ¡GRAN OPORTUNIDAD! Corrección mayor del {drawdown*100:.0f}%. Excelente momento para comprar."
        elif drawdown <= -0.20:
            return f"🟡 Corrección moderada del {drawdown*100:.0f}%. Buen momento para entrada parcial."
        elif drawdown <= -0.10:
            return f"⚪ Corrección menor del {drawdown*100:.0f}%. Comenzar a observar."
        else:
            return f"❌ Sin corrección. Esperar mejor momento."


class QualityStockAnalyzer:
    """Analiza acciones de alta calidad y sus oportunidades de compra"""
    
    # Lista ampliada de acciones de alta calidad por categoría
    QUALITY_STOCKS = {
        # 7 Magníficas
        "AAPL": {"name": "Apple Inc.", "category": "🏆 7 Magníficas", "priority": 1},
        "MSFT": {"name": "Microsoft Corporation", "category": "🏆 7 Magníficas", "priority": 1},
        "NVDA": {"name": "NVIDIA Corporation", "category": "🏆 7 Magníficas", "priority": 1},
        "GOOGL": {"name": "Alphabet Inc.", "category": "🏆 7 Magníficas", "priority": 1},
        "AMZN": {"name": "Amazon.com Inc.", "category": "🏆 7 Magníficas", "priority": 1},
        "META": {"name": "Meta Platforms Inc.", "category": "🏆 7 Magníficas", "priority": 1},
        "TSLA": {"name": "Tesla Inc.", "category": "🏆 7 Magníficas", "priority": 1},
        
        # Semiconductores
        "TSM": {"name": "Taiwan Semiconductor", "category": "🚀 Semiconductores", "priority": 2},
        "AVGO": {"name": "Broadcom Inc.", "category": "🚀 Semiconductores", "priority": 2},
        "AMD": {"name": "Advanced Micro Devices", "category": "🚀 Semiconductores", "priority": 2},
        "QCOM": {"name": "Qualcomm Inc.", "category": "🚀 Semiconductores", "priority": 2},
        "INTC": {"name": "Intel Corporation", "category": "🚀 Semiconductores", "priority": 2},
        "MU": {"name": "Micron Technology", "category": "🚀 Semiconductores", "priority": 2},
        "ASML": {"name": "ASML Holding", "category": "🚀 Semiconductores", "priority": 2},
        "LRCX": {"name": "Lam Research", "category": "🚀 Semiconductores", "priority": 2},
        "AMAT": {"name": "Applied Materials", "category": "🚀 Semiconductores", "priority": 2},
        
        # Software
        "CRM": {"name": "Salesforce Inc.", "category": "💻 Software", "priority": 2},
        "ADBE": {"name": "Adobe Inc.", "category": "💻 Software", "priority": 2},
        "ORCL": {"name": "Oracle Corporation", "category": "💻 Software", "priority": 2},
        "SAP": {"name": "SAP SE", "category": "💻 Software", "priority": 2},
        "NOW": {"name": "ServiceNow Inc.", "category": "💻 Software", "priority": 2},
        "PANW": {"name": "Palo Alto Networks", "category": "💻 Software", "priority": 2},
        "CRWD": {"name": "CrowdStrike", "category": "💻 Software", "priority": 2},
        "PLTR": {"name": "Palantir Technologies", "category": "💻 Software", "priority": 3},
        
        # Finanzas
        "JPM": {"name": "JPMorgan Chase", "category": "🏦 Finanzas", "priority": 2},
        "V": {"name": "Visa Inc.", "category": "🏦 Finanzas", "priority": 2},
        "MA": {"name": "Mastercard Inc.", "category": "🏦 Finanzas", "priority": 2},
        "BAC": {"name": "Bank of America", "category": "🏦 Finanzas", "priority": 2},
        "GS": {"name": "Goldman Sachs", "category": "🏦 Finanzas", "priority": 2},
        "MS": {"name": "Morgan Stanley", "category": "🏦 Finanzas", "priority": 2},
        "BLK": {"name": "BlackRock Inc.", "category": "🏦 Finanzas", "priority": 2},
        "AXP": {"name": "American Express", "category": "🏦 Finanzas", "priority": 2},
        
        # Salud
        "LLY": {"name": "Eli Lilly", "category": "🏥 Salud", "priority": 2},
        "UNH": {"name": "UnitedHealth Group", "category": "🏥 Salud", "priority": 2},
        "JNJ": {"name": "Johnson & Johnson", "category": "🏥 Salud", "priority": 2},
        "PFE": {"name": "Pfizer Inc.", "category": "🏥 Salud", "priority": 2},
        "MRK": {"name": "Merck & Co.", "category": "🏥 Salud", "priority": 2},
        "ABBV": {"name": "AbbVie Inc.", "category": "🏥 Salud", "priority": 2},
        "TMO": {"name": "Thermo Fisher", "category": "🏥 Salud", "priority": 2},
        "DHR": {"name": "Danaher Corp.", "category": "🏥 Salud", "priority": 2},
        "ISRG": {"name": "Intuitive Surgical", "category": "🏥 Salud", "priority": 2},
        
        # Consumo
        "WMT": {"name": "Walmart Inc.", "category": "🛒 Consumo", "priority": 2},
        "COST": {"name": "Costco Wholesale", "category": "🛒 Consumo", "priority": 2},
        "HD": {"name": "Home Depot", "category": "🛒 Consumo", "priority": 2},
        "NKE": {"name": "Nike Inc.", "category": "🛒 Consumo", "priority": 2},
        "SBUX": {"name": "Starbucks Corp", "category": "🛒 Consumo", "priority": 2},
        "MCD": {"name": "McDonald's Corp", "category": "🛒 Consumo", "priority": 2},
        "BKNG": {"name": "Booking Holdings", "category": "🛒 Consumo", "priority": 2},
        "MAR": {"name": "Marriott Intl", "category": "🛒 Consumo", "priority": 2},
        
        # Energía e Industrial
        "XOM": {"name": "Exxon Mobil", "category": "🔋 Energía", "priority": 2},
        "CVX": {"name": "Chevron Corp", "category": "🔋 Energía", "priority": 2},
        "GE": {"name": "GE Aerospace", "category": "🔋 Industrial", "priority": 2},
        "CAT": {"name": "Caterpillar Inc.", "category": "🔋 Industrial", "priority": 2},
        "HON": {"name": "Honeywell Intl", "category": "🔋 Industrial", "priority": 2},
        "UNP": {"name": "Union Pacific", "category": "🔋 Industrial", "priority": 2},
        "UPS": {"name": "United Parcel", "category": "🔋 Industrial", "priority": 2},
        "RTX": {"name": "RTX Corp", "category": "🔋 Industrial", "priority": 2},
        "LMT": {"name": "Lockheed Martin", "category": "🔋 Industrial", "priority": 2},
    }
    
    def __init__(self):
        self.correction_detector = CorrectionDetector()
    
    def analyze_quality_stock(self, ticker: str, prices: pd.Series, dates: pd.Series) -> Dict:
        if ticker not in self.QUALITY_STOCKS:
            return {'is_quality': False, 'message': f'{ticker} no está en la lista de calidad'}
        
        stock_info = self.QUALITY_STOCKS[ticker]
        correction = self.correction_detector.get_current_correction(ticker, prices, dates)
        
        current_price = prices.iloc[-1]
        
        # Estimar valor justo basado en tendencia
        fair_value = self._estimate_fair_value(prices)
        discount = ((fair_value - current_price) / fair_value) * 100 if fair_value > 0 else 0
        
        # Generar recomendación
        recommendation = self._generate_recommendation(correction, discount, stock_info['priority'])
        
        return {
            'is_quality': True,
            'ticker': ticker,
            'name': stock_info['name'],
            'category': stock_info['category'],
            'priority': stock_info['priority'],
            'current_price': current_price,
            'fair_value': fair_value,
            'discount_percent': discount,
            'correction': correction,
            'recommendation': recommendation
        }
    
    def _estimate_fair_value(self, prices: pd.Series) -> float:
        if len(prices) < 200:
            return 0
        
        sma_200 = prices.rolling(window=200).mean().iloc[-1]
        current_price = prices.iloc[-1]
        
        if current_price > sma_200 * 1.5:
            return sma_200 * 1.3
        elif current_price < sma_200 * 0.7:
            return sma_200
        return sma_200 * 1.1
    
    def _generate_recommendation(self, correction: Dict, discount: float, priority: int) -> Dict:
        drawdown = correction.get('drawdown_all_time', 0)
        
        # Factor de prioridad (acciones prioritarias tienen mejor puntuación)
        priority_factor = {1: 1.2, 2: 1.0, 3: 0.8}[priority]
        adjusted_drawdown = drawdown * priority_factor
        
        if adjusted_drawdown <= -0.35:
            action = "🔥 COMPRA FUERTE"
            strategy = "Comenzar posición con 30-40% del capital asignado"
            urgency = "ALTA"
            color = "red"
        elif adjusted_drawdown <= -0.25:
            action = "🟢 COMPRA PARCIAL"
            strategy = "Iniciar posición con 15-20% del capital"
            urgency = "MEDIA-ALTA"
            color = "green"
        elif adjusted_drawdown <= -0.15:
            action = "🟡 OBSERVAR"
            strategy = "Esperar mayor corrección para entrada"
            urgency = "MEDIA"
            color = "yellow"
        elif adjusted_drawdown <= -0.08:
            action = "⚪ MONITOREO"
            strategy = "Seguir de cerca, preparar entrada"
            urgency = "BAJA"
            color = "blue"
        else:
            action = "🔴 ESPERAR"
            strategy = "No comprar en máximos históricos"
            urgency = "NINGUNA"
            color = "gray"
        
        return {
            'action': action,
            'strategy': strategy,
            'urgency': urgency,
            'color': color,
            'drawdown': drawdown,
            'discount': discount
        }
    
    def get_buy_opportunities(self, all_data: Dict) -> pd.DataFrame:
        opportunities = []
        
        for ticker, info in self.QUALITY_STOCKS.items():
            if ticker in all_data:
                ticker_data = all_data[ticker][1]
                if len(ticker_data) >= 200:
                    analysis = self.analyze_quality_stock(
                        ticker, 
                        ticker_data['close'], 
                        ticker_data['date']
                    )
                    # Incluir todas las oportunidades, no solo las urgentes
                    opportunities.append(analysis)
        
        # Ordenar por drawdown (mayor corrección primero) y luego por prioridad
        opportunities.sort(key=lambda x: (x['correction']['drawdown_all_time'], -x['priority']))
        
        return pd.DataFrame(opportunities)
    
    def get_summary_stats(self, opportunities_df: pd.DataFrame) -> Dict:
        """Obtiene estadísticas resumidas de las oportunidades"""
        if opportunities_df.empty:
            return {'total': 0, 'by_category': {}, 'strong_buys': 0}
        
        stats = {
            'total': len(opportunities_df),
            'strong_buys': len(opportunities_df[opportunities_df['recommendation'].apply(lambda x: x['action'] == '🔥 COMPRA FUERTE')]),
            'partial_buys': len(opportunities_df[opportunities_df['recommendation'].apply(lambda x: x['action'] == '🟢 COMPRA PARCIAL')]),
            'by_category': opportunities_df['category'].value_counts().to_dict()
        }
        
        return stats