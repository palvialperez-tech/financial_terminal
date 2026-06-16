"""
Análisis de ciclo económico y recomendación de activos
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class MacroAnalyzer:
    """Analiza datos macro y recomienda asignación de activos"""
    
    def __init__(self, macro_data: Dict):
        self.data = macro_data
        self.regime = macro_data.get('regime', {})
        self.yield_curve = macro_data.get('yield_curve', {})
        self.inflation = macro_data.get('inflation', {})
        self.gdp = macro_data.get('gdp', {})
        
        # Matriz de asignación según régimen
        self.ALLOCATION_MATRIX = {
            'growth': {
                'stocks': 0.70,
                'bonds': 0.15,
                'commodities': 0.05,
                'real_estate': 0.05,
                'cash': 0.05
            },
            'stable': {
                'stocks': 0.60,
                'bonds': 0.20,
                'commodities': 0.05,
                'real_estate': 0.05,
                'cash': 0.10
            },
            'inflation': {
                'stocks': 0.40,
                'bonds': 0.15,
                'commodities': 0.25,
                'real_estate': 0.10,
                'cash': 0.10
            },
            'slowdown': {
                'stocks': 0.40,
                'bonds': 0.30,
                'commodities': 0.05,
                'real_estate': 0.05,
                'cash': 0.20
            },
            'warning': {
                'stocks': 0.35,
                'bonds': 0.35,
                'commodities': 0.05,
                'real_estate': 0.05,
                'cash': 0.20
            },
            'recession': {
                'stocks': 0.20,
                'bonds': 0.45,
                'commodities': 0.05,
                'real_estate': 0.05,
                'cash': 0.25
            },
            'neutral': {
                'stocks': 0.50,
                'bonds': 0.25,
                'commodities': 0.05,
                'real_estate': 0.05,
                'cash': 0.15
            }
        }
        
        # Sub-asignación dentro de acciones según régimen
        self.EQUITY_SUB_ALLOCATION = {
            'growth': {'tech': 0.35, 'consumer': 0.25, 'financial': 0.20, 'industrial': 0.20},
            'stable': {'tech': 0.25, 'healthcare': 0.25, 'financial': 0.20, 'industrial': 0.15, 'defensive': 0.15},
            'inflation': {'energy': 0.30, 'materials': 0.25, 'financial': 0.20, 'defensive': 0.25},
            'slowdown': {'defensive': 0.35, 'healthcare': 0.25, 'financial': 0.20, 'utilities': 0.20},
            'warning': {'defensive': 0.35, 'utilities': 0.25, 'healthcare': 0.20, 'cash_like': 0.20},
            'recession': {'defensive': 0.40, 'utilities': 0.30, 'healthcare': 0.30, 'cash_like': 0.00},
            'neutral': {'tech': 0.30, 'financial': 0.25, 'healthcare': 0.25, 'defensive': 0.20}
        }
        
        # Sub-asignación dentro de bonos según régimen
        self.BOND_SUB_ALLOCATION = {
            'growth': {'long_term': 0.10, 'intermediate': 0.40, 'short_term': 0.40, 'corporate': 0.10},
            'stable': {'long_term': 0.20, 'intermediate': 0.40, 'short_term': 0.30, 'corporate': 0.10},
            'inflation': {'long_term': 0.10, 'intermediate': 0.20, 'short_term': 0.30, 'tips': 0.40},
            'slowdown': {'long_term': 0.30, 'intermediate': 0.35, 'short_term': 0.20, 'treasury': 0.15},
            'warning': {'long_term': 0.35, 'intermediate': 0.30, 'short_term': 0.20, 'treasury': 0.15},
            'recession': {'long_term': 0.50, 'intermediate': 0.25, 'short_term': 0.15, 'treasury': 0.10},
            'neutral': {'long_term': 0.20, 'intermediate': 0.35, 'short_term': 0.35, 'corporate': 0.10}
        }
    
    def get_allocation(self) -> Dict:
        """Obtiene la asignación recomendada para el régimen actual"""
        regime = self.regime.get('regime', 'neutral')
        return self.ALLOCATION_MATRIX.get(regime, self.ALLOCATION_MATRIX['neutral'])
    
    def get_equity_sub_allocation(self) -> Dict:
        """Obtiene la sub-asignación dentro de acciones"""
        regime = self.regime.get('regime', 'neutral')
        return self.EQUITY_SUB_ALLOCATION.get(regime, self.EQUITY_SUB_ALLOCATION['neutral'])
    
    def get_bond_sub_allocation(self) -> Dict:
        """Obtiene la sub-asignación dentro de bonos"""
        regime = self.regime.get('regime', 'neutral')
        return self.BOND_SUB_ALLOCATION.get(regime, self.BOND_SUB_ALLOCATION['neutral'])
    
    def get_etf_recommendations(self) -> List[Dict]:
        """
        Genera lista de ETFs recomendados según el régimen
        """
        allocation = self.get_allocation()
        equity_sub = self.get_equity_sub_allocation()
        bond_sub = self.get_bond_sub_allocation()
        
        recommendations = []
        
        # ETFs de acciones
        equity_etfs = {
            'tech': 'QQQ',
            'consumer': 'XLY',
            'financial': 'XLF',
            'industrial': 'XLI',
            'healthcare': 'XLV',
            'defensive': 'XLP',
            'energy': 'XLE',
            'materials': 'XLB',
            'utilities': 'XLU',
            'cash_like': 'BIL'
        }
        
        # ETFs de bonos
        bond_etfs = {
            'long_term': 'TLT',
            'intermediate': 'IEF',
            'short_term': 'SHY',
            'corporate': 'LQD',
            'treasury': 'GOVT',
            'tips': 'TIP'
        }
        
        # Acciones
        for sector, weight in equity_sub.items():
            if weight > 0:
                etf = equity_etfs.get(sector, 'SPY')
                total_equity_weight = allocation.get('stocks', 0.5)
                final_weight = total_equity_weight * weight
                recommendations.append({
                    'etf': etf,
                    'class': 'stocks',
                    'sub_class': sector,
                    'weight': final_weight,
                    'description': f'{sector.replace("_", " ").title()} ETF'
                })
        
        # Bonos
        for duration, weight in bond_sub.items():
            if weight > 0:
                etf = bond_etfs.get(duration, 'BND')
                total_bond_weight = allocation.get('bonds', 0.25)
                final_weight = total_bond_weight * weight
                recommendations.append({
                    'etf': etf,
                    'class': 'bonds',
                    'sub_class': duration,
                    'weight': final_weight,
                    'description': f'{duration.replace("_", " ").title()} Bonds'
                })
        
        # Otros activos
        other_assets = {
            'commodities': 'DBC',
            'real_estate': 'VNQ',
            'cash': 'BIL',
            'gold': 'GLD'
        }
        
        for asset, weight in allocation.items():
            if asset in ['commodities', 'real_estate', 'cash', 'gold'] and weight > 0:
                etf = other_assets.get(asset, 'SPY')
                recommendations.append({
                    'etf': etf,
                    'class': asset,
                    'sub_class': 'main',
                    'weight': weight,
                    'description': asset.replace('_', ' ').title()
                })
        
        return recommendations
    
    def get_full_analysis(self) -> Dict:
        """Obtiene análisis completo con recomendaciones"""
        return {
            'timestamp': datetime.now().isoformat(),
            'regime': self.regime,
            'allocation': self.get_allocation(),
            'equity_sub_allocation': self.get_equity_sub_allocation(),
            'bond_sub_allocation': self.get_bond_sub_allocation(),
            'etf_recommendations': self.get_etf_recommendations(),
            'summary': self.data.get('summary', '')
        }