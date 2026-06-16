# src/ingestion/local_connector_windows.py
"""
Versión para Windows con almacenamiento local
"""
import pandas as pd
import yfinance as yf
from pathlib import Path
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class LocalYFinanceConnector:
    """Conector que guarda datos localmente en Windows"""
    
    def __init__(self, data_path: Path = None):
        if data_path is None:
            from config.settings import DATA_DIR
            data_path = DATA_DIR / "raw"
        
        self.data_path = Path(data_path)
        self.data_path.mkdir(parents=True, exist_ok=True)
    
    def fetch_prices(self, tickers: list, start_date, end_date):
        """Descarga y guarda precios localmente"""
        all_data = []
        
        for ticker in tickers:
            try:
                logger.info(f"Descargando {ticker}...")
                stock = yf.Ticker(ticker)
                hist = stock.history(start=start_date, end=end_date)
                
                if not hist.empty:
                    hist['ticker'] = ticker
                    hist = hist.reset_index()
                    all_data.append(hist)
                    
                    # Guardar por ticker
                    file_path = self.data_path / f"{ticker}_prices.parquet"
                    hist.to_parquet(file_path)
                    logger.info(f"Guardado: {file_path}")
                    
            except Exception as e:
                logger.error(f"Error con {ticker}: {e}")
        
        if all_data:
            result = pd.concat(all_data, ignore_index=True)
            # Guardar consolidado
            result.to_parquet(self.data_path / "all_prices.parquet")
            return result
        
        return pd.DataFrame()
    
    def load_local_data(self, ticker=None):
        """Carga datos guardados localmente"""
        if ticker:
            file_path = self.data_path / f"{ticker}_prices.parquet"
            if file_path.exists():
                return pd.read_parquet(file_path)
        else:
            file_path = self.data_path / "all_prices.parquet"
            if file_path.exists():
                return pd.read_parquet(file_path)
        
        return pd.DataFrame()