"""
Conector para Yahoo Finance - Versión Simplificada
"""
import yfinance as yf
import pandas as pd
from typing import List
from datetime import date, datetime
from pathlib import Path
import logging

# Configurar logging simple
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class YFinanceConnector:
    """Implementación del conector para Yahoo Finance"""
    
    def __init__(self, data_path: Path = None):
        self.name = "yfinance"
        self.last_fetch = None
        self.total_records = 0
        
        # Ruta para datos locales
        if data_path is None:
            from config.settings import DATA_DIR
            self.data_path = DATA_DIR / "bronze"
        else:
            self.data_path = data_path
        
        self.data_path.mkdir(parents=True, exist_ok=True)
    
    def fetch_prices(self, tickers: List[str], start_date: date, end_date: date) -> pd.DataFrame:
        """
        Descarga datos históricos de precios
        """
        import pandas as pd
        
        tickers = self._validate_tickers(tickers)
        all_data = []
        
        for ticker in tickers:
            try:
                logger.info(f"Descargando {ticker} desde {start_date} hasta {end_date}")
                stock = yf.Ticker(ticker)
                hist = stock.history(start=start_date, end=end_date)
                
                if not hist.empty:
                    hist = hist.reset_index()
                    hist['ticker'] = ticker
                    # Renombrar columnas
                    hist.columns = [col.lower().replace(' ', '_') for col in hist.columns]
                    # La columna de fecha se llama 'date' después de reset_index
                    if 'date' not in hist.columns and 'datetime' in hist.columns:
                        hist = hist.rename(columns={'datetime': 'date'})
                    elif 'date' not in hist.columns and 'index' in hist.columns:
                        hist = hist.rename(columns={'index': 'date'})
                    elif 'date' not in hist.columns:
                        # Si no hay columna de fecha, usar el índice
                        hist = hist.reset_index()
                        hist = hist.rename(columns={'index': 'date'})
                    
                    all_data.append(hist)
                    logger.info(f"✓ {ticker}: {len(hist)} registros")
                else:
                    logger.warning(f"⚠ {ticker}: Sin datos")
                    
            except Exception as e:
                logger.error(f"✗ {ticker}: {str(e)}")
                continue
        
        if not all_data:
            return pd.DataFrame()
        
        result = pd.concat(all_data, ignore_index=True)
        result = self._add_metadata(result)
        
        return result
    
    def fetch_fundamentals(self, tickers: List[str]) -> pd.DataFrame:
        """
        Extrae datos fundamentales
        """
        import pandas as pd
        
        tickers = self._validate_tickers(tickers)
        fundamentals = []
        
        for ticker in tickers:
            try:
                logger.info(f"Obteniendo fundamentales de {ticker}")
                stock = yf.Ticker(ticker)
                info = stock.info
                
                fundamental_data = {
                    'ticker': ticker,
                    'report_date': date.today(),
                    'eps': info.get('trailingEps'),
                    'forward_eps': info.get('forwardEps'),
                    'pe_ratio': info.get('trailingPE'),
                    'forward_pe': info.get('forwardPE'),
                    'revenue': info.get('totalRevenue'),
                    'net_income': info.get('netIncomeToCommon'),
                    'profit_margins': info.get('profitMargins'),
                    'market_cap': info.get('marketCap'),
                    'sector': info.get('sector'),
                    'industry': info.get('industry')
                }
                
                fundamentals.append(fundamental_data)
                logger.info(f"✓ {ticker}: Fundamentales obtenidos")
                
            except Exception as e:
                logger.error(f"✗ {ticker}: {str(e)}")
                continue
        
        result = pd.DataFrame(fundamentals)
        if not result.empty:
            result = self._add_metadata(result)
        
        return result
    
    def _add_metadata(self, df: pd.DataFrame) -> pd.DataFrame:
        """Agrega metadatos al DataFrame"""
        if df.empty:
            return df
        
        df['source'] = self.name
        df['ingestion_time'] = datetime.now()
        self.total_records += len(df)
        self.last_fetch = datetime.now()
        
        logger.info(f"{self.name}: Total records: {self.total_records}")
        return df
    
    def _validate_tickers(self, tickers: List[str]) -> List[str]:
        """Valida y limpia lista de tickers"""
        if not tickers:
            return []
        return [t.upper().strip() for t in tickers if t and isinstance(t, str)]