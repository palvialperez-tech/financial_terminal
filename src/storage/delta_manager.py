"""
Gestor de almacenamiento con Delta Lake
"""
import pandas as pd
from pathlib import Path
from typing import Optional, List
from datetime import date, datetime
import logging

logger = logging.getLogger(__name__)

class DeltaManager:
    """Gestiona la lectura/escritura en Delta Lake"""
    
    def __init__(self, base_path: Path):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)
    
    def write_bronze(self, df: pd.DataFrame, layer: str = "prices") -> None:
        """Escribe datos en capa bronze (raw)"""
        path = self.base_path / "bronze" / layer
        path.mkdir(parents=True, exist_ok=True)
        
        # Guardar con timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = path / f"batch_{timestamp}.parquet"
        
        df.to_parquet(file_path)
        logger.info(f"Bronze escrito: {file_path}")
    
    def write_silver(self, df: pd.DataFrame, layer: str = "prices") -> None:
        """Escribe datos en capa silver (limpia)"""
        path = self.base_path / "silver" / layer
        path.mkdir(parents=True, exist_ok=True)
        
        file_path = path / f"{layer}.parquet"
        
        # Merge con datos existentes
        if file_path.exists():
            existing = pd.read_parquet(file_path)
            df = pd.concat([existing, df]).drop_duplicates(subset=['ticker', 'date'])
        
        df.to_parquet(file_path)
        logger.info(f"Silver escrito: {file_path}")
    
    def write_gold(self, df: pd.DataFrame, metric_name: str) -> None:
        """Escribe métricas agregadas en capa gold"""
        path = self.base_path / "gold"
        path.mkdir(parents=True, exist_ok=True)
        
        file_path = path / f"{metric_name}.parquet"
        df.to_parquet(file_path)
        logger.info(f"Gold escrito: {file_path}")
    
    def read_prices(self, ticker: Optional[str] = None, start_date: Optional[date] = None, end_date: Optional[date] = None) -> pd.DataFrame:
        """Lee datos de precios desde silver"""
        path = self.base_path / "silver" / "prices" / "prices.parquet"
        
        if not path.exists():
            return pd.DataFrame()
        
        df = pd.read_parquet(path)
        
        if ticker:
            df = df[df['ticker'] == ticker]
        
        if start_date:
            df = df[df['date'] >= pd.to_datetime(start_date)]
        
        if end_date:
            df = df[df['date'] <= pd.to_datetime(end_date)]
        
        return df
    
    def read_fundamentals(self, ticker: Optional[str] = None) -> pd.DataFrame:
        """Lee datos fundamentales"""
        path = self.base_path / "silver" / "fundamentals" / "fundamentals.parquet"
        
        if not path.exists():
            return pd.DataFrame()
        
        df = pd.read_parquet(path)
        
        if ticker:
            df = df[df['ticker'] == ticker]
        
        return df