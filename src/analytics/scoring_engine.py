"""
Sistema automático de scoring para selección de cartera
Macro (20%) + Fundamental (50%) + Técnico (30%) = Score Total
VERSIÓN CON INTEGRACIÓN MACRO DINÁMICA
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import yfinance as yf
from typing import Dict, List, Tuple, Any, Optional
import logging

logger = logging.getLogger(__name__)


class MacroScorer:
    """Evaluación MACRO (20% del peso total) - CON ROTACIÓN SECTORIAL DINÁMICA"""
    
    # Pesos sectoriales BASE (se ajustan según régimen macro)
    SECTOR_WEIGHTS_BASE = {
        "Technology": 1.0,
        "Semiconductors": 1.0,
        "Healthcare": 1.0,
        "Financial Services": 1.0,
        "Consumer Cyclical": 1.0,
        "Energy": 1.0,
        "Industrials": 1.0,
        "Utilities": 1.0,
    }
    
    # Beta ajustado por sector
    SECTOR_BETA = {
        "Technology": 1.2,
        "Semiconductors": 1.4,
        "Financial Services": 1.1,
        "Healthcare": 0.8,
        "Consumer Cyclical": 1.1,
        "Energy": 1.3,
        "Industrials": 1.0,
        "Utilities": 0.6,
    }
    
    # Factores de ajuste por régimen macro (se sobreescriben con datos externos)
    REGIME_ADJUSTMENTS = {
        'growth': {
            "Technology": 1.4,
            "Semiconductors": 1.5,
            "Consumer Cyclical": 1.3,
            "Financial Services": 1.1,
            "Healthcare": 1.0,
            "Industrials": 1.0,
            "Energy": 0.8,
            "Utilities": 0.6
        },
        'stable': {
            "Technology": 1.2,
            "Semiconductors": 1.0,
            "Healthcare": 1.3,
            "Financial Services": 1.1,
            "Consumer Cyclical": 1.0,
            "Industrials": 1.0,
            "Energy": 0.9,
            "Utilities": 0.8
        },
        'inflation': {
            "Energy": 1.5,
            "Financial Services": 1.3,
            "Semiconductors": 1.2,
            "Industrials": 1.1,
            "Healthcare": 0.9,
            "Technology": 0.8,
            "Consumer Cyclical": 0.7,
            "Utilities": 0.6
        },
        'slowdown': {
            "Healthcare": 1.4,
            "Utilities": 1.3,
            "Financial Services": 1.0,
            "Technology": 0.9,
            "Semiconductors": 0.8,
            "Industrials": 0.9,
            "Consumer Cyclical": 0.8,
            "Energy": 0.7
        },
        'warning': {
            "Healthcare": 1.5,
            "Utilities": 1.4,
            "Financial Services": 0.9,
            "Technology": 0.8,
            "Semiconductors": 0.7,
            "Consumer Cyclical": 0.7,
            "Industrials": 0.8,
            "Energy": 0.8
        },
        'recession': {
            "Healthcare": 1.6,
            "Utilities": 1.5,
            "Financial Services": 0.8,
            "Technology": 0.7,
            "Semiconductors": 0.6,
            "Consumer Cyclical": 0.6,
            "Industrials": 0.7,
            "Energy": 0.6
        },
        'neutral': {
            "Technology": 1.1,
            "Healthcare": 1.1,
            "Financial Services": 1.0,
            "Semiconductors": 1.0,
            "Consumer Cyclical": 1.0,
            "Industrials": 1.0,
            "Energy": 1.0,
            "Utilities": 1.0
        }
    }
    
    def __init__(self, macro_regime: Optional[str] = None):
        """
        Inicializa el MacroScorer con un régimen macro opcional
        
        Args:
            macro_regime: 'growth', 'stable', 'inflation', 'slowdown', 'warning', 'recession', 'neutral'
        """
        self.market_trend = self._calculate_market_trend()
        self.macro_regime = macro_regime or self._detect_regime_from_market()
        self._apply_regime_adjustments()
    
    def _calculate_market_trend(self) -> float:
        """Calcula tendencia general del mercado (S&P 500)"""
        try:
            spy = yf.Ticker("SPY")
            hist = spy.history(period="3mo")
            if len(hist) >= 60:
                trend = ((hist['Close'].iloc[-1] - hist['Close'].iloc[-60]) / hist['Close'].iloc[-60]) * 100
                return min(max(trend / 20, -1), 1)
        except:
            pass
        return 0
    
    def _detect_regime_from_market(self) -> str:
        """Detecta régimen basado en tendencia de mercado e indicadores proxy"""
        trend = self.market_trend
        
        # Detección simple basada en tendencia (se puede mejorar con datos macro reales)
        if trend > 0.15:
            return 'growth'
        elif trend > 0.05:
            return 'stable'
        elif trend > -0.05:
            return 'slowdown'
        elif trend > -0.15:
            return 'warning'
        else:
            return 'recession'
    
    def _apply_regime_adjustments(self):
        """Aplica ajustes sectoriales según el régimen macro"""
        adjustments = self.REGIME_ADJUSTMENTS.get(self.macro_regime, self.REGIME_ADJUSTMENTS['neutral'])
        
        # Combinar pesos base con ajustes de régimen
        self.SECTOR_WEIGHTS = {}
        for sector, base_weight in self.SECTOR_WEIGHTS_BASE.items():
            adjustment = adjustments.get(sector, 1.0)
            self.SECTOR_WEIGHTS[sector] = base_weight * adjustment
        
        logger.info(f"MacroScorer: Régimen '{self.macro_regime}' aplicado. Pesos sectoriales: {self.SECTOR_WEIGHTS}")
    
    def set_macro_regime(self, regime: str):
        """Actualiza el régimen macro dinámicamente"""
        if regime in self.REGIME_ADJUSTMENTS:
            self.macro_regime = regime
            self._apply_regime_adjustments()
            logger.info(f"MacroScorer: Régimen actualizado a '{regime}'")
        else:
            logger.warning(f"Régimen '{regime}' no reconocido. Usando 'neutral'")
            self.macro_regime = 'neutral'
            self._apply_regime_adjustments()
    
    def get_sector_weight(self, sector: str) -> float:
        """Obtiene el peso de un sector específico"""
        return self.SECTOR_WEIGHTS.get(sector, 1.0)
    
    def get_all_sector_weights(self) -> Dict[str, float]:
        """Obtiene todos los pesos sectoriales"""
        return self.SECTOR_WEIGHTS.copy()
    
    def score_sector_momentum(self, sector: str) -> float:
        """Puntúa el momento del sector (0-20) CON ajuste macro"""
        weight = self.SECTOR_WEIGHTS.get(sector, 1.0)
        base_score = 10 * weight
        
        if self.market_trend > 0.05:
            base_score *= (1 + self.market_trend * 0.5)
        elif self.market_trend < -0.05:
            base_score *= (1 + self.market_trend * 0.3)
        
        return min(max(base_score, 0), 20)
    
    def score_risk_adjustment(self, beta: float) -> float:
        """Puntúa ajuste por riesgo"""
        if self.market_trend < 0:
            return max(0, 20 - (beta * 10))
        else:
            return 20 - abs(beta - 1) * 10
    
    def calculate(self, sector: str, beta: float) -> Dict:
        """Calcula puntaje macro total"""
        sector_score = self.score_sector_momentum(sector)
        risk_score = self.score_risk_adjustment(beta)
        
        macro_score = (sector_score + risk_score) / 2
        
        return {
            'macro_score': macro_score,
            'sector_momentum': sector_score,
            'risk_adjustment': risk_score,
            'market_trend': self.market_trend,
            'macro_regime': self.macro_regime,
            'sector_weight': self.SECTOR_WEIGHTS.get(sector, 1.0)
        }


class FundamentalScorer:
    """Evaluación FUNDAMENTAL (50% del peso total)"""
    
    def __init__(self):
        self.sector_averages = self._load_sector_averages()
    
    def _load_sector_averages(self) -> Dict:
        """Carga promedios sectoriales"""
        return {
            "Technology": {"pe": 28, "profit_margin": 22, "roe": 25, "debt_ebitda": 1.5},
            "Semiconductors": {"pe": 35, "profit_margin": 25, "roe": 30, "debt_ebitda": 1.2},
            "Healthcare": {"pe": 22, "profit_margin": 18, "roe": 20, "debt_ebitda": 1.8},
            "Financial Services": {"pe": 15, "profit_margin": 25, "roe": 15, "debt_ebitda": 5.0},
            "Consumer Cyclical": {"pe": 25, "profit_margin": 10, "roe": 18, "debt_ebitda": 2.0},
            "Energy": {"pe": 12, "profit_margin": 12, "roe": 20, "debt_ebitda": 2.5},
            "Industrials": {"pe": 20, "profit_margin": 12, "roe": 18, "debt_ebitda": 2.0},
            "Utilities": {"pe": 18, "profit_margin": 15, "roe": 12, "debt_ebitda": 4.0},
        }
    
    def score_pe_ratio(self, pe: float, sector: str) -> float:
        """Puntúa P/E ratio (0-25 puntos)"""
        if pe <= 0:
            return 0
        
        sector_pe = self.sector_averages.get(sector, {"pe": 20})["pe"]
        
        if pe < sector_pe:
            ratio = sector_pe / pe
            score = min(25, 15 * ratio)
        else:
            ratio = pe / sector_pe
            score = max(0, 25 * (1 - min(ratio, 3) / 3))
        
        return score
    
    def score_eps_growth(self, eps_ttm: float, eps_forward: float) -> float:
        """Puntúa crecimiento de EPS (0-25 puntos)"""
        if eps_ttm <= 0:
            return 0
        
        growth = ((eps_forward - eps_ttm) / eps_ttm) * 100 if eps_forward else 0
        
        if growth > 20:
            return 25
        elif growth > 10:
            return 20
        elif growth > 5:
            return 15
        elif growth > 0:
            return 10
        else:
            return max(0, 5 + growth / 5)
    
    def score_profit_margin(self, margin: float, sector: str) -> float:
        """Puntúa margen de beneficio (0-15 puntos)"""
        if margin <= 0:
            return 0
        
        sector_margin = self.sector_averages.get(sector, {"profit_margin": 15})["profit_margin"]
        
        if margin > sector_margin * 1.5:
            return 15
        elif margin > sector_margin:
            return 12
        elif margin > sector_margin * 0.7:
            return 8
        elif margin > sector_margin * 0.5:
            return 5
        else:
            return 2
    
    def score_roe(self, roe: float, sector: str) -> float:
        """Puntúa ROE (0-15 puntos)"""
        if roe <= 0:
            return 0
        
        sector_roe = self.sector_averages.get(sector, {"roe": 15})["roe"]
        
        if roe > sector_roe * 1.5:
            return 15
        elif roe > sector_roe:
            return 12
        elif roe > sector_roe * 0.7:
            return 8
        elif roe > sector_roe * 0.5:
            return 5
        else:
            return 2
    
    def score_debt(self, debt_to_ebitda: float, sector: str) -> float:
        """Puntúa nivel de deuda (0-10 puntos)"""
        if debt_to_ebitda <= 0:
            return 10
        
        sector_debt = self.sector_averages.get(sector, {"debt_ebitda": 2.0})["debt_ebitda"]
        
        if debt_to_ebitda < sector_debt * 0.5:
            return 10
        elif debt_to_ebitda < sector_debt:
            return 7
        elif debt_to_ebitda < sector_debt * 1.5:
            return 4
        elif debt_to_ebitda < sector_debt * 2:
            return 2
        else:
            return 0
    
    def score_dividend(self, dividend_yield: float) -> float:
        """Puntúa dividendo (0-10 puntos)"""
        if dividend_yield <= 0:
            return 0
        
        if 3 <= dividend_yield <= 6:
            return 10
        elif 2 <= dividend_yield < 3:
            return 7
        elif 1 <= dividend_yield < 2:
            return 5
        elif dividend_yield > 6:
            return 3
        else:
            return 2
    
    def calculate(self, ticker_data: Dict) -> Dict:
        """Calcula puntaje fundamental total"""
        
        pe_score = self.score_pe_ratio(
            ticker_data.get('pe_ratio', 0),
            ticker_data.get('sector', 'Technology')
        )
        
        eps_score = self.score_eps_growth(
            ticker_data.get('eps_ttm', 0),
            ticker_data.get('eps_forward', 0)
        )
        
        margin_score = self.score_profit_margin(
            ticker_data.get('profit_margin', 0),
            ticker_data.get('sector', 'Technology')
        )
        
        roe_score = self.score_roe(
            ticker_data.get('roe', 0),
            ticker_data.get('sector', 'Technology')
        )
        
        debt_score = self.score_debt(
            ticker_data.get('debt_to_ebitda', 2.0),
            ticker_data.get('sector', 'Technology')
        )
        
        dividend_score = self.score_dividend(
            ticker_data.get('dividend_yield', 0)
        )
        
        total_fundamental = pe_score + eps_score + margin_score + roe_score + debt_score + dividend_score
        
        return {
            'fundamental_score': total_fundamental,
            'pe_score': pe_score,
            'eps_growth_score': eps_score,
            'margin_score': margin_score,
            'roe_score': roe_score,
            'debt_score': debt_score,
            'dividend_score': dividend_score
        }


class TechnicalScorer:
    """Evaluación TÉCNICA para LARGO PLAZO (30% del peso total)"""
    
    def __init__(self):
        pass
    
    def calculate_long_term_trend(self, prices: pd.Series) -> float:
        """Calcula tendencia de largo plazo (200 días SMA)"""
        if len(prices) < 200:
            return 0
        
        sma_200 = prices.rolling(window=200).mean().iloc[-1]
        current_price = prices.iloc[-1]
        
        if current_price > sma_200 * 1.1:
            return 25
        elif current_price > sma_200:
            return 15
        elif current_price > sma_200 * 0.9:
            return 5
        else:
            return 0
    
    def calculate_annual_volatility(self, prices: pd.Series) -> float:
        """Calcula volatilidad anualizada"""
        if len(prices) < 252:
            return 0
        
        daily_returns = prices.pct_change().dropna()
        annual_vol = daily_returns.std() * (252 ** 0.5) * 100
        
        if annual_vol < 15:
            return 20
        elif annual_vol < 25:
            return 15
        elif annual_vol < 35:
            return 10
        else:
            return 5
    
    def calculate(self, ticker: str, df_prices: pd.DataFrame) -> Dict:
        """Calcula puntaje técnico para LARGO PLAZO"""
        
        if df_prices is None or df_prices.empty or len(df_prices) < 200:
            return {
                'technical_score': 25,
                'rsi_score': 10,
                'trend_score': 5,
                'volume_score': 5,
                'macd_score': 5,
                'bb_score': 0,
                'long_term_trend': 0,
                'annual_volatility': 0,
                'rsi_value': 50,
                'current_price': 0
            }
        
        if 'close' not in df_prices.columns:
            if 'Close' in df_prices.columns:
                df_prices['close'] = df_prices['Close']
            else:
                return {
                    'technical_score': 25,
                    'rsi_score': 10,
                    'trend_score': 5,
                    'volume_score': 5,
                    'macd_score': 5,
                    'bb_score': 0,
                    'long_term_trend': 0,
                    'annual_volatility': 0,
                    'rsi_value': 50,
                    'current_price': 0
                }
        
        close_prices = df_prices['close']
        current_price = close_prices.iloc[-1]
        
        delta = close_prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs)).iloc[-1] if not pd.isna(rs.iloc[-1]) and rs.iloc[-1] > 0 else 50
        
        long_term_trend_score = self.calculate_long_term_trend(close_prices)
        annual_vol_score = self.calculate_annual_volatility(close_prices)
        
        ema_12 = close_prices.ewm(span=12, adjust=False).mean()
        ema_26 = close_prices.ewm(span=26, adjust=False).mean()
        macd_line = ema_12 - ema_26
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        
        if 50 <= rsi <= 60:
            rsi_score = 20
        elif 40 <= rsi <= 70:
            rsi_score = 15
        else:
            rsi_score = 10
        
        macd_score = 15 if macd_line.iloc[-1] > signal_line.iloc[-1] else 5
        
        current_volume = df_prices['volume'].iloc[-1]
        avg_volume = df_prices['volume'].tail(252).mean()
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1
        
        if 0.7 <= volume_ratio <= 1.3:
            volume_score = 10
        elif 0.5 <= volume_ratio <= 1.8:
            volume_score = 7
        else:
            volume_score = 4
        
        sma_20 = close_prices.rolling(window=20).mean()
        std_20 = close_prices.rolling(window=20).std()
        bb_upper = sma_20 + (std_20 * 2)
        bb_lower = sma_20 - (std_20 * 2)
        
        if not pd.isna(bb_upper.iloc[-1]) and not pd.isna(bb_lower.iloc[-1]):
            bb_width = bb_upper.iloc[-1] - bb_lower.iloc[-1]
            if bb_width > 0:
                bb_position = (current_price - bb_lower.iloc[-1]) / bb_width
                if 0.3 <= bb_position <= 0.7:
                    bb_score = 5
                else:
                    bb_score = 3
            else:
                bb_score = 3
        else:
            bb_score = 3
        
        total_technical = rsi_score + long_term_trend_score + annual_vol_score + macd_score + volume_score + bb_score
        
        return {
            'technical_score': total_technical,
            'rsi_score': rsi_score,
            'trend_score': long_term_trend_score,
            'volume_score': volume_score,
            'macd_score': macd_score,
            'bb_score': bb_score,
            'long_term_trend': long_term_trend_score,
            'annual_volatility': annual_vol_score,
            'rsi_value': rsi,
            'current_price': current_price
        }


class PortfolioScoringEngine:
    """
    Motor principal de scoring que combina Macro + Fundamental + Técnico
    VERSIÓN CON SOPORTE PARA DATOS MACRO DINÁMICOS
    """
    
    def __init__(self, macro_regime: Optional[str] = None):
        """
        Inicializa el motor de scoring
        
        Args:
            macro_regime: 'growth', 'stable', 'inflation', 'slowdown', 'warning', 'recession', 'neutral'
                         Si es None, se detecta automáticamente
        """
        self.macro_scorer = MacroScorer(macro_regime)
        self.fundamental_scorer = FundamentalScorer()
        self.technical_scorer = TechnicalScorer()
        
        self.weights = {
            'macro': 0.20,
            'fundamental': 0.50,
            'technical': 0.30
        }
        
        self.macro_regime = macro_regime or self.macro_scorer.macro_regime
        logger.info(f"PortfolioScoringEngine inicializado con régimen macro: '{self.macro_regime}'")
    
    def update_macro_regime(self, regime: str):
        """Actualiza el régimen macro dinámicamente"""
        self.macro_scorer.set_macro_regime(regime)
        self.macro_regime = regime
        logger.info(f"PortfolioScoringEngine: régimen actualizado a '{regime}'")
    
    def get_sector_weights(self) -> Dict[str, float]:
        """Obtiene los pesos sectoriales actuales"""
        return self.macro_scorer.get_all_sector_weights()
    
    def get_sector_weight(self, sector: str) -> float:
        """Obtiene el peso de un sector específico"""
        return self.macro_scorer.get_sector_weight(sector)
    
    def score_ticker(self, ticker: str, ticker_data: Dict, df_prices: pd.DataFrame) -> Dict:
        """Calcula score completo para un ticker CON ajuste macro por sector"""
        try:
            sector = ticker_data.get('sector', 'Technology')
            
            macro_result = self.macro_scorer.calculate(
                sector=sector,
                beta=ticker_data.get('beta', 1.0)
            )
            macro_score = macro_result['macro_score']
            
            fundamental_result = self.fundamental_scorer.calculate(ticker_data)
            fundamental_score = fundamental_result['fundamental_score']
            
            technical_result = self.technical_scorer.calculate(ticker, df_prices)
            technical_score = technical_result['technical_score']
            
            normalized_fundamental = min(fundamental_score, 100)
            
            # Score base ponderado
            total_score = (
                macro_score * self.weights['macro'] +
                normalized_fundamental * self.weights['fundamental'] +
                technical_score * self.weights['technical']
            )
            
            # Ajuste por sector (bonificación o penalización según régimen macro)
            sector_weight = self.macro_scorer.get_sector_weight(sector)
            total_score = total_score * sector_weight
            
            total_score = min(max(total_score, 0), 100)
            
            return {
                'ticker': ticker,
                'name': ticker_data.get('name', ticker),
                'total_score': round(total_score, 1),
                'macro_score': round(macro_score, 1),
                'fundamental_score': round(fundamental_score, 1),
                'technical_score': round(technical_score, 1),
                'macro_details': macro_result,
                'fundamental_details': fundamental_result,
                'technical_details': technical_result,
                'sector': sector,
                'sector_weight': sector_weight,
                'current_price': technical_result.get('current_price', 0)
            }
        except Exception as e:
            logger.error(f"Error scoring {ticker}: {e}")
            return None
    
    def rank_tickers(self, all_data: Dict[str, Any]) -> pd.DataFrame:
        """Ordena todos los tickers por score y genera ranking"""
        results = []
        
        for ticker, (ticker_data, df_prices) in all_data.items():
            score_data = self.score_ticker(ticker, ticker_data, df_prices)
            if score_data is not None:
                results.append(score_data)
        
        results.sort(key=lambda x: x['total_score'], reverse=True)
        
        if not results:
            return pd.DataFrame()
        
        df_results = pd.DataFrame(results)
        df_results['rank'] = range(1, len(df_results) + 1)
        
        return df_results
    
    def generate_recommended_portfolio(self, ranked_df: pd.DataFrame, 
                                        max_tickers: int = 7,
                                        max_per_sector: int = 2) -> pd.DataFrame:
        """Genera cartera recomendada con diversificación por sector"""
        if ranked_df is None or ranked_df.empty:
            return pd.DataFrame()
        
        selected = []
        sector_count = {}
        
        for _, row in ranked_df.iterrows():
            sector = row.get('sector', 'Unknown')
            
            if sector_count.get(sector, 0) >= max_per_sector:
                continue
            
            selected.append(row)
            sector_count[sector] = sector_count.get(sector, 0) + 1
            
            if len(selected) >= max_tickers:
                break
        
        if not selected:
            return pd.DataFrame()
        
        df_portfolio = pd.DataFrame(selected)
        
        total_score = df_portfolio['total_score'].sum()
        if total_score > 0:
            df_portfolio['recommended_weight'] = (df_portfolio['total_score'] / total_score).round(3)
        else:
            df_portfolio['recommended_weight'] = 1.0 / len(df_portfolio)
        
        return df_portfolio
    
    def get_macro_summary(self) -> Dict:
        """Obtiene resumen del estado macro actual"""
        return {
            'regime': self.macro_regime,
            'sector_weights': self.macro_scorer.get_all_sector_weights(),
            'top_sectors': sorted(
                self.macro_scorer.get_all_sector_weights().items(),
                key=lambda x: x[1],
                reverse=True
            )[:3]
        }