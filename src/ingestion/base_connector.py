"""
Clase base para todos los conectores de datos
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
import pandas as pd
from datetime import datetime, date
from config.logging_config import get_logger

logger = get_logger(__name__)

class BaseConnector(ABC):
    """Clase base abstracta para conectores de datos"""
    
    def __init__(self, source_name: str):
        self.source_name = source_name
        self.last_fetch_time = None
        self.fetch_count = 0
    
    @abstractmethod
    def fetch_prices(self, tickers: List[str], start_date: date, end_date: date) -> pd.DataFrame:
        """Extrae datos de precios históricos"""
        pass
    
    @abstractmethod
    def fetch_fundamentals(self, tickers: List[str]) -> pd.DataFrame:
        """Extrae datos fundamentales"""
        pass
    
    @abstractmethod
    def fetch_macro(self, countries: List[str], indicators: List[str]) -> pd.DataFrame:
        """Extrae datos macroeconómicos"""
        pass
    
    def _add_metadata(self, df: pd.DataFrame, source: str) -> pd.DataFrame:
        """Agrega metadatos al DataFrame"""
        df['source'] = source
        df['ingestion_time'] = datetime.now()
        return df
    
    def _validate_tickers(self, tickers: List[str]) -> List[str]:
        """Valida y limpia lista de tickers"""
        return [t.upper().strip() for t in tickers if t and isinstance(t, str)]
    
    def log_fetch(self, records_count: int):
        """Registra la operación de fetch"""
        self.fetch_count += records_count
        self.last_fetch_time = datetime.now()
        logger.info(f"{self.source_name}: Fetched {records_count} records. Total: {self.fetch_count}")