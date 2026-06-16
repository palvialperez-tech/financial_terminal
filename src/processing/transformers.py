"""
Transformaciones de datos para análisis
"""
import pandas as pd
import numpy as np
from typing import List, Tuple

class PriceTransformer:
    """Transformaciones para datos de precios"""
    
    @staticmethod
    def add_returns(df: pd.DataFrame) -> pd.DataFrame:
        """Agrega columnas de retornos"""
        df = df.sort_values(['ticker', 'date'])
        
        # Retorno simple diario
        df['daily_return'] = df.groupby('ticker')['close'].pct_change()
        
        # Retorno logarítmico
        df['log_return'] = np.log(df['close'] / df.groupby('ticker')['close'].shift(1))
        
        return df
    
    @staticmethod
    def add_rolling_metrics(df: pd.DataFrame, windows: List[int] = [5, 10, 20, 50]) -> pd.DataFrame:
        """Agrega métricas móviles"""
        for window in windows:
            # Media móvil
            df[f'sma_{window}'] = df.groupby('ticker')['close'].transform(
                lambda x: x.rolling(window=window, min_periods=1).mean()
            )
            
            # Volatilidad (desviación estándar de retornos)
            if 'daily_return' in df.columns:
                df[f'volatility_{window}'] = df.groupby('ticker')['daily_return'].transform(
                    lambda x: x.rolling(window=window, min_periods=1).std()
                )
        
        return df
    
    @staticmethod
    def add_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """Agrega indicador RSI"""
        def calculate_rsi(series):
            delta = series.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return rsi
        
        df['rsi'] = df.groupby('ticker')['close'].transform(calculate_rsi)
        return df
    
    @staticmethod
    def add_bollinger_bands(df: pd.DataFrame, window: int = 20, num_std: int = 2) -> pd.DataFrame:
        """Agrega bandas de Bollinger"""
        df['bb_middle'] = df.groupby('ticker')['close'].transform(
            lambda x: x.rolling(window=window, min_periods=1).mean()
        )
        df['bb_std'] = df.groupby('ticker')['close'].transform(
            lambda x: x.rolling(window=window, min_periods=1).std()
        )
        df['bb_upper'] = df['bb_middle'] + (df['bb_std'] * num_std)
        df['bb_lower'] = df['bb_middle'] - (df['bb_std'] * num_std)
        
        return df