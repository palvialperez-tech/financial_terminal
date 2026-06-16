"""
Limpieza y validación de datos
"""
import pandas as pd
import numpy as np
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

class DataCleaner:
    """Clase para limpiar y validar datos"""
    
    @staticmethod
    def clean_prices(df: pd.DataFrame) -> pd.DataFrame:
        """
        Limpia datos de precios:
        - Elimina duplicados
        - Elimina valores nulos
        - Filtra outliers
        """
        if df.empty:
            return df
        
        original_count = len(df)
        
        # Eliminar duplicados
        df = df.drop_duplicates(subset=['ticker', 'date'])
        
        # Eliminar filas con precios nulos o cero
        df = df.dropna(subset=['open', 'high', 'low', 'close'])
        df = df[(df['close'] > 0) & (df['volume'] >= 0)]
        
        # Eliminar outliers (precios fuera de 3 desviaciones estándar)
        for ticker in df['ticker'].unique():
            mask = df['ticker'] == ticker
            mean = df.loc[mask, 'close'].mean()
            std = df.loc[mask, 'close'].std()
            lower = mean - 3 * std
            upper = mean + 3 * std
            df = df[~((mask) & ((df['close'] < lower) | (df['close'] > upper)))]
        
        removed = original_count - len(df)
        if removed > 0:
            logger.info(f"Limpieza: {removed} registros eliminados")
        
        return df
    
    @staticmethod
    def clean_fundamentals(df: pd.DataFrame) -> pd.DataFrame:
        """Limpia datos fundamentales"""
        if df.empty:
            return df
        
        # Eliminar duplicados
        df = df.drop_duplicates(subset=['ticker'])
        
        # Rellenar valores nulos con 0
        numeric_cols = ['eps', 'revenue', 'net_income', 'market_cap', 'pe_ratio']
        for col in numeric_cols:
            if col in df.columns:
                df[col] = df[col].fillna(0)
        
        return df
    
    @staticmethod
    def validate_data(df: pd.DataFrame, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Valida que los datos cumplan con el esquema"""
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Verificar columnas requeridas
        for col, col_type in schema.items():
            if col not in df.columns:
                validation_result['is_valid'] = False
                validation_result['errors'].append(f"Columna faltante: {col}")
        
        # Verificar datos nulos
        null_counts = df.isnull().sum()
        for col, count in null_counts.items():
            if count > len(df) * 0.5:  # Más del 50% nulos
                validation_result['warnings'].append(f"Alta tasa de nulos en {col}: {count/len(df)*100:.1f}%")
        
        return validation_result