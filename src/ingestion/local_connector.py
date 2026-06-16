"""
Conector local para pruebas (guarda/lee de archivos)
"""
import pandas as pd
from pathlib import Path
from typing import List, Optional
from datetime import date
from .base_connector import BaseConnector
from config.settings import BRONZE_PATH
import logging

logger = logging.getLogger(__name__)

class LocalConnector(BaseConnector):
    """Conector para almacenamiento local (desarrollo)"""
    
    def __init__(self, data_path: Path = None):
        super().__init__("Local")
        self.data_path = data_path or BRONZE_PATH
        self.data_path.mkdir(parents=True, exist_ok=True)
    
    def fetch_prices(self, tickers: List[str], start: date, end: date) -> pd.DataFrame:
        """
        Intenta cargar desde archivo local, si no existe descarga
        """
        import yfinance as yf
        
        all_data = []
        
        for ticker in tickers:
            file_path = self.data_path / f"{ticker}_prices.parquet"
            
            # Si existe el archivo local, cargarlo
            if file_path.exists():
                logger.info(f"Cargando {ticker} desde archivo local")
                df = pd.read_parquet(file_path)
                # Filtrar por fechas
                df = df[(df['date'] >= pd.to_datetime(start)) & (df['date'] <= pd.to_datetime(end))]
                all_data.append(df)
            else:
                # Descargar de Yahoo Finance
                logger.info(f"Descargando {ticker} de Yahoo Finance")
                stock = yf.Ticker(ticker)
                hist = stock.history(start=start, end=end)
                
                if not hist.empty:
                    hist = hist.reset_index()
                    hist['ticker'] = ticker
                    hist.columns = [col.lower().replace(' ', '_') for col in hist.columns]
                    all_data.append(hist)
                    
                    # Guardar para próxima vez
                    hist.to_parquet(file_path)
                    logger.info(f"Guardado local: {file_path}")
        
        if not all_data:
            return pd.DataFrame()
        
        result = pd.concat(all_data, ignore_index=True)
        return self._add_metadata(result, "local")
    
    def fetch_fundamentals(self, tickers: List[str]) -> pd.DataFrame:
        """Carga fundamentales desde archivo local"""
        file_path = self.data_path / "fundamentals.parquet"
        
        if file_path.exists():
            logger.info("Cargando fundamentales desde archivo local")
            return pd.read_parquet(file_path)
        
        logger.warning("No hay datos locales de fundamentales")
        return pd.DataFrame()
    
    def save_prices(self, df: pd.DataFrame, ticker: str):
        """Guarda datos de precios localmente"""
        file_path = self.data_path / f"{ticker}_prices.parquet"
        df.to_parquet(file_path)
        logger.info(f"Datos guardados: {file_path}")