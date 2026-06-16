"""
Rotación sectorial basada en datos macroeconómicos
Identifica qué sectores favorecer y qué acciones seleccionar
"""
import pandas as pd
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)

class SectorRotator:
    """
    Rotación sectorial que usa datos macro para recomendar sectores y acciones
    """
    
    def __init__(self, macro_regime: Dict):
        self.regime = macro_regime.get('regime', 'neutral')
        self.phase = macro_regime.get('phase', 'unknown')
        
        # Mapeo de régimen → sectores favorecidos con ponderación
        self.SECTOR_WEIGHTS = {
            'growth': {
                'Technology': 1.4,
                'Consumer Cyclical': 1.3,
                'Semiconductors': 1.5,
                'Financial Services': 1.1,
                'Healthcare': 1.0,
                'Energy': 0.8,
                'Industrials': 1.0,
                'Utilities': 0.6
            },
            'stable': {
                'Technology': 1.2,
                'Healthcare': 1.3,
                'Financial Services': 1.1,
                'Consumer Cyclical': 1.0,
                'Semiconductors': 1.0,
                'Industrials': 1.0,
                'Energy': 0.9,
                'Utilities': 0.8
            },
            'inflation': {
                'Energy': 1.5,
                'Semiconductors': 1.2,
                'Financial Services': 1.3,
                'Materials': 1.4,
                'Industrials': 1.1,
                'Healthcare': 0.9,
                'Technology': 0.8,
                'Consumer Cyclical': 0.7,
                'Utilities': 0.6
            },
            'slowdown': {
                'Healthcare': 1.4,
                'Utilities': 1.3,
                'Consumer Cyclical': 0.8,
                'Technology': 0.9,
                'Financial Services': 1.0,
                'Energy': 0.7,
                'Semiconductors': 0.8,
                'Industrials': 0.9
            },
            'warning': {
                'Healthcare': 1.5,
                'Utilities': 1.4,
                'Consumer Cyclical': 0.7,
                'Technology': 0.8,
                'Financial Services': 0.9,
                'Energy': 0.8,
                'Semiconductors': 0.7,
                'Industrials': 0.8
            },
            'recession': {
                'Healthcare': 1.6,
                'Utilities': 1.5,
                'Consumer Cyclical': 0.6,
                'Technology': 0.7,
                'Financial Services': 0.8,
                'Energy': 0.6,
                'Semiconductors': 0.6,
                'Industrials': 0.7
            },
            'neutral': {
                'Technology': 1.1,
                'Healthcare': 1.1,
                'Financial Services': 1.0,
                'Consumer Cyclical': 1.0,
                'Semiconductors': 1.0,
                'Industrials': 1.0,
                'Energy': 1.0,
                'Utilities': 1.0
            }
        }
    
    def get_sector_weights(self) -> Dict[str, float]:
        """Obtiene los pesos de los sectores para el régimen actual"""
        return self.SECTOR_WEIGHTS.get(self.regime, self.SECTOR_WEIGHTS['neutral'])
    
    def get_top_sectors(self, n: int = 3) -> List[Tuple[str, float]]:
        """Obtiene los N sectores con mayor ponderación"""
        weights = self.get_sector_weights()
        sorted_sectors = sorted(weights.items(), key=lambda x: x[1], reverse=True)
        return sorted_sectors[:n]
    
    def adjust_scores_with_macro(self, scores_df: pd.DataFrame) -> pd.DataFrame:
        """
        Ajusta los scores de acciones según el régimen macro
        Multiplica el score de cada acción por el peso de su sector
        """
        if scores_df.empty:
            return scores_df
        
        sector_weights = self.get_sector_weights()
        
        def apply_macro_adjustment(row):
            sector = row.get('sector', 'Unknown')
            weight = sector_weights.get(sector, 1.0)
            return row['score'] * weight
        
        # Crear copia para no modificar el original
        adjusted_df = scores_df.copy()
        adjusted_df['score'] = adjusted_df.apply(apply_macro_adjustment, axis=1)
        
        return adjusted_df
    
    def get_macro_adjustment_factor(self, sector: str) -> float:
        """Obtiene el factor de ajuste para un sector específico"""
        weights = self.get_sector_weights()
        return weights.get(sector, 1.0)
    
    def get_sector_recommendation(self) -> Dict:
        """Genera recomendación de sectores y estrategia"""
        weights = self.get_sector_weights()
        top_sectors = self.get_top_sectors(3)
        
        # Generar mensaje estratégico
        regime_messages = {
            'growth': '🌱 Entorno de crecimiento: favorecer tecnología, consumo y semiconductores',
            'stable': '⚖️ Entorno estable: diversificar con enfoque en calidad',
            'inflation': '🔥 Inflación alta: favorecer energía, materiales y financieras',
            'slowdown': '📉 Desaceleración: inclinarse a defensivos (salud, utilities)',
            'warning': '⚠️ Señales de advertencia: priorizar calidad y defensivos',
            'recession': '🔒 Recesión: máxima protección con salud, utilities y efectivo',
            'neutral': '⚪ Entorno neutral: mantener diversificación equilibrada'
        }
        
        # Crear lista de sectores recomendados
        sector_list = [f"{sector} (peso: {weight:.1f}x)" for sector, weight in top_sectors]
        
        return {
            'regime': self.regime,
            'phase': self.phase,
            'top_sectors': sector_list,
            'sector_weights': weights,
            'strategy_message': regime_messages.get(self.regime, 'Mantener diversificación'),
            'adjusted_stocks': f"Los scores de acciones en sectores favorecidos se multiplican por hasta {weights.get(top_sectors[0][0], 1.0):.1f}x" if top_sectors else "Sin ajuste significativo"
        }