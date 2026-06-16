"""
Métricas fundamentales para valoración de empresas
"""
import pandas as pd
import numpy as np
from typing import Dict, Any
import logging

# Configuración simple de logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FundamentalMetrics:
    """Calcula métricas fundamentales"""
    
    @staticmethod
    def calculate_ratios(df: pd.DataFrame) -> pd.DataFrame:
        """
        Calcula ratios financieros clave
        """
        df = df.copy()
        
        # Profitability ratios
        if 'net_income' in df.columns and 'revenue' in df.columns:
            df['profit_margin'] = df['net_income'] / df['revenue']
        
        if 'net_income' in df.columns and 'market_cap' in df.columns:
            df['earnings_yield'] = df['net_income'] / df['market_cap']
        
        logger.info("Ratios fundamentales calculados")
        return df
    
    @staticmethod
    def score_company(fundamentals: pd.Series) -> float:
        """
        Genera un score de calidad para la empresa
        Score de 0 a 100
        """
        score = 0
        weights = {
            'profit_margin': 30,
            'pe_ratio': 25,
            'market_cap': 15,
            'revenue': 30
        }
        
        # Profit margin (target > 15%)
        profit_margin = fundamentals.get('profit_margin', 0)
        if profit_margin and profit_margin > 0.15:
            score += weights['profit_margin']
        elif profit_margin and profit_margin > 0.05:
            score += weights['profit_margin'] * 0.5
        
        # Low P/E (target < 25)
        pe = fundamentals.get('pe_ratio', 100)
        if pe and 0 < pe < 25:
            score += weights['pe_ratio']
        elif pe and 25 <= pe < 35:
            score += weights['pe_ratio'] * 0.5
        
        # Market cap (large caps are more stable)
        market_cap = fundamentals.get('market_cap', 0)
        if market_cap and market_cap > 100e9:  # > $100B
            score += weights['market_cap']
        elif market_cap and market_cap > 10e9:  # > $10B
            score += weights['market_cap'] * 0.5
        
        # Revenue size
        revenue = fundamentals.get('revenue', 0)
        if revenue and revenue > 50e9:  # > $50B
            score += weights['revenue']
        elif revenue and revenue > 10e9:  # > $10B
            score += weights['revenue'] * 0.5
        
        return score