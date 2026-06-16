"""
Indicadores técnicos para análisis de precios
"""
import pandas as pd
import numpy as np
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)

class TechnicalIndicators:
    """Calcula indicadores técnicos"""
    
    @staticmethod
    def calculate_moving_averages(df: pd.DataFrame, windows: list = [10, 20, 50, 200]) -> pd.DataFrame:
        """
        Calcula medias móviles simples (SMA)
        """
        df = df.copy()
        
        for window in windows:
            df[f'SMA_{window}'] = df.groupby('ticker')['close'].transform(
                lambda x: x.rolling(window=window, min_periods=1).mean()
            )
        
        logger.info(f"Calculadas SMAs para ventanas: {windows}")
        return df
    
    @staticmethod
    def calculate_ema(df: pd.DataFrame, spans: list = [12, 26, 50]) -> pd.DataFrame:
        """
        Calcula medias móviles exponenciales (EMA)
        """
        df = df.copy()
        
        for span in spans:
            df[f'EMA_{span}'] = df.groupby('ticker')['close'].transform(
                lambda x: x.ewm(span=span, adjust=False).mean()
            )
        
        logger.info(f"Calculadas EMAs para spans: {spans}")
        return df
    
    @staticmethod
    def calculate_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """
        Calcula el Relative Strength Index (RSI)
        """
        df = df.copy()
        
        def _rsi(series):
            delta = series.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            return rsi
        
        df['RSI'] = df.groupby('ticker')['close'].transform(_rsi)
        logger.info(f"Calculado RSI (periodo={period})")
        return df
    
    @staticmethod
    def calculate_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
        """
        Calcula MACD (Moving Average Convergence Divergence)
        """
        df = df.copy()
        
        def _macd(series):
            ema_fast = series.ewm(span=fast, adjust=False).mean()
            ema_slow = series.ewm(span=slow, adjust=False).mean()
            macd_line = ema_fast - ema_slow
            signal_line = macd_line.ewm(span=signal, adjust=False).mean()
            histogram = macd_line - signal_line
            return pd.DataFrame({
                'MACD_line': macd_line,
                'MACD_signal': signal_line,
                'MACD_histogram': histogram
            })
        
        macd_data = df.groupby('ticker')['close'].apply(_macd).reset_index()
        df['MACD_line'] = macd_data['MACD_line']
        df['MACD_signal'] = macd_data['MACD_signal']
        df['MACD_histogram'] = macd_data['MACD_histogram']
        
        logger.info(f"Calculado MACD (fast={fast}, slow={slow}, signal={signal})")
        return df
    
    @staticmethod
    def calculate_bollinger_bands(df: pd.DataFrame, window: int = 20, num_std: int = 2) -> pd.DataFrame:
        """
        Calcula Bandas de Bollinger
        """
        df = df.copy()
        
        df['BB_middle'] = df.groupby('ticker')['close'].transform(
            lambda x: x.rolling(window=window, min_periods=1).mean()
        )
        df['BB_std'] = df.groupby('ticker')['close'].transform(
            lambda x: x.rolling(window=window, min_periods=1).std()
        )
        df['BB_upper'] = df['BB_middle'] + (df['BB_std'] * num_std)
        df['BB_lower'] = df['BB_middle'] - (df['BB_std'] * num_std)
        df['BB_width'] = (df['BB_upper'] - df['BB_lower']) / df['BB_middle']
        df['BB_position'] = (df['close'] - df['BB_lower']) / (df['BB_upper'] - df['BB_lower'])
        
        logger.info(f"Calculadas Bandas de Bollinger (window={window})")
        return df
    
    @staticmethod
    def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
        """
        Calcula Average True Range (ATR) para volatilidad
        """
        df = df.copy()
        
        def _atr(group):
            high_low = group['high'] - group['low']
            high_close = abs(group['high'] - group['close'].shift())
            low_close = abs(group['low'] - group['close'].shift())
            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            atr = tr.rolling(window=period).mean()
            return atr
        
        df['ATR'] = df.groupby('ticker').apply(_atr).reset_index(level=0, drop=True)
        logger.info(f"Calculado ATR (period={period})")
        return df

    # En src/analytics/technical_indicators.py, reemplaza el método get_signal:

    @staticmethod
    def get_signal(df: pd.DataFrame, ticker: str) -> dict:
        """
        Genera señal de trading basada en indicadores
        """
        ticker_df = df[df['ticker'] == ticker]
        
        if ticker_df.empty:
            return {'ticker': ticker, 'error': 'No data available'}
        
        last_row = ticker_df.iloc[-1]
        
        signal = {
            'ticker': ticker,
            'date': str(last_row['date']) if 'date' in last_row else 'unknown',
            'price': last_row['close'] if 'close' in last_row else 0,
            'signals': []
        }
        
        # RSI signals (solo si no es NaN)
        if 'RSI' in last_row and pd.notna(last_row['RSI']):
            if last_row['RSI'] < 30:
                signal['signals'].append({'indicator': 'RSI', 'signal': 'OVERSOLD', 'value': last_row['RSI']})
            elif last_row['RSI'] > 70:
                signal['signals'].append({'indicator': 'RSI', 'signal': 'OVERBOUGHT', 'value': last_row['RSI']})
        
        # MACD signals (solo si no es NaN)
        if 'MACD_histogram' in last_row and pd.notna(last_row['MACD_histogram']):
            if last_row['MACD_histogram'] > 0:
                signal['signals'].append({'indicator': 'MACD', 'signal': 'BULLISH', 'value': last_row['MACD_histogram']})
            else:
                signal['signals'].append({'indicator': 'MACD', 'signal': 'BEARISH', 'value': last_row['MACD_histogram']})
        
        # Bollinger Bands signals (solo si no es NaN)
        if 'BB_position' in last_row and pd.notna(last_row['BB_position']):
            if last_row['BB_position'] < 0:
                signal['signals'].append({'indicator': 'Bollinger', 'signal': 'OVERSOLD', 'value': last_row['BB_position']})
            elif last_row['BB_position'] > 1:
                signal['signals'].append({'indicator': 'Bollinger', 'signal': 'OVERBOUGHT', 'value': last_row['BB_position']})
        
        return signal