"""
Filtro de acciones por criterios personalizados
"""
import pandas as pd
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

class StockScreener:
    """Filtra acciones según criterios específicos"""
    
    def __init__(self, fundamentals_df: pd.DataFrame, prices_df: pd.DataFrame = None):
        self.fundamentals = fundamentals_df.copy() if fundamentals_df is not None else pd.DataFrame()
        self.prices = prices_df
        
        # Asegurar que las columnas necesarias existan
        if not self.fundamentals.empty:
            # Crear columnas por defecto si no existen
            if 'revenue_growth_1y' not in self.fundamentals.columns:
                self.fundamentals['revenue_growth_1y'] = 0.05  # Valor por defecto
            
            if 'earnings_yield' not in self.fundamentals.columns:
                if 'net_income' in self.fundamentals.columns and 'market_cap' in self.fundamentals.columns:
                    self.fundamentals['earnings_yield'] = self.fundamentals['net_income'] / self.fundamentals['market_cap']
                else:
                    self.fundamentals['earnings_yield'] = 0.03
        
    def filter_by_pe(self, min_pe: float = 0, max_pe: float = 30) -> pd.DataFrame:
        """Filtra por ratio P/E"""
        if self.fundamentals.empty:
            return pd.DataFrame()
        
        if 'pe_ratio' not in self.fundamentals.columns:
            logger.warning("Columna 'pe_ratio' no encontrada")
            return pd.DataFrame()
        
        mask = (self.fundamentals['pe_ratio'] >= min_pe) & (self.fundamentals['pe_ratio'] <= max_pe)
        return self.fundamentals[mask]
    
    def filter_by_market_cap(self, min_cap: float = 0, max_cap: float = float('inf')) -> pd.DataFrame:
        """Filtra por capitalización de mercado (en USD)"""
        if self.fundamentals.empty:
            return pd.DataFrame()
        
        if 'market_cap' not in self.fundamentals.columns:
            logger.warning("Columna 'market_cap' no encontrada")
            return pd.DataFrame()
        
        mask = (self.fundamentals['market_cap'] >= min_cap) & (self.fundamentals['market_cap'] <= max_cap)
        return self.fundamentals[mask]
    
    def filter_by_profitability(self, min_profit_margin: float = 0) -> pd.DataFrame:
        """Filtra por margen de beneficio mínimo"""
        if self.fundamentals.empty:
            return pd.DataFrame()
        
        if 'profit_margin' not in self.fundamentals.columns:
            logger.warning("Columna 'profit_margin' no encontrada")
            return pd.DataFrame()
        
        mask = self.fundamentals['profit_margin'] >= min_profit_margin
        return self.fundamentals[mask]
    
    def filter_growth_stocks(self, min_revenue_growth: float = 0.10) -> pd.DataFrame:
        """Filtra acciones de crecimiento"""
        if self.fundamentals.empty:
            return pd.DataFrame()
        
        # Usar la columna correcta
        growth_col = 'revenue_growth_1y'
        if growth_col not in self.fundamentals.columns:
            # Si no existe, crear una columna por defecto
            self.fundamentals[growth_col] = 0.05
            logger.info(f"Columna '{growth_col}' creada con valor por defecto 0.05")
        
        mask = self.fundamentals[growth_col] >= min_revenue_growth
        return self.fundamentals[mask]
    
    def filter_value_stocks(self, max_pe: float = 15, min_earnings_yield: float = 0.06) -> pd.DataFrame:
        """Filtra acciones de valor (value investing)"""
        if self.fundamentals.empty:
            return pd.DataFrame()
        
        if 'pe_ratio' not in self.fundamentals.columns or 'earnings_yield' not in self.fundamentals.columns:
            logger.warning("Columnas necesarias no encontradas")
            return pd.DataFrame()
        
        mask = (self.fundamentals['pe_ratio'] <= max_pe) & \
               (self.fundamentals['earnings_yield'] >= min_earnings_yield)
        return self.fundamentals[mask]
    
    def filter_quality_stocks(self, min_score: float = 70) -> pd.DataFrame:
        """Filtra acciones de calidad según score fundamental"""
        if self.fundamentals.empty:
            return pd.DataFrame()
        
        if 'quality_score' not in self.fundamentals.columns:
            from .fundamental_metrics import FundamentalMetrics
            self.fundamentals['quality_score'] = self.fundamentals.apply(
                lambda row: FundamentalMetrics.score_company(row), axis=1
            )
        
        mask = self.fundamentals['quality_score'] >= min_score
        return self.fundamentals[mask]
    
    def comprehensive_screener(self, criteria: Dict[str, Any]) -> pd.DataFrame:
        """
        Filtro completo con múltiples criterios
        
        Criteria example:
        {
            'min_pe': 0,
            'max_pe': 25,
            'min_market_cap': 1e9,
            'min_profit_margin': 0.10,
            'min_revenue_growth': 0.05,
            'min_quality_score': 60
        }
        """
        if self.fundamentals.empty:
            return pd.DataFrame()
        
        result = self.fundamentals.copy()
        
        if 'min_pe' in criteria or 'max_pe' in criteria:
            min_pe = criteria.get('min_pe', 0)
            max_pe = criteria.get('max_pe', 100)
            if 'pe_ratio' in result.columns:
                result = result[(result['pe_ratio'] >= min_pe) & (result['pe_ratio'] <= max_pe)]
        
        if 'min_market_cap' in criteria and 'market_cap' in result.columns:
            result = result[result['market_cap'] >= criteria['min_market_cap']]
        
        if 'max_market_cap' in criteria and 'market_cap' in result.columns:
            result = result[result['market_cap'] <= criteria['max_market_cap']]
        
        if 'min_profit_margin' in criteria and 'profit_margin' in result.columns:
            result = result[result['profit_margin'] >= criteria['min_profit_margin']]
        
        if 'min_revenue_growth' in criteria:
            growth_col = 'revenue_growth_1y'
            if growth_col not in result.columns:
                result[growth_col] = 0.05
            result = result[result[growth_col] >= criteria['min_revenue_growth']]
        
        if 'min_quality_score' in criteria:
            if 'quality_score' not in result.columns:
                from .fundamental_metrics import FundamentalMetrics
                result['quality_score'] = result.apply(
                    lambda row: FundamentalMetrics.score_company(row), axis=1
                )
            result = result[result['quality_score'] >= criteria['min_quality_score']]
        
        # Ordenar por score descendente si existe
        if 'quality_score' in result.columns and not result.empty:
            result = result.sort_values('quality_score', ascending=False)
        
        logger.info(f"Screener completado: {len(result)} acciones encontradas")
        return result