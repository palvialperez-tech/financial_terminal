"""
Batch Connector con manejo de rate limiting y caché local
"""
import yfinance as yf
import pandas as pd
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Tuple
import logging
from tqdm import tqdm  # pip install tqdm

logger = logging.getLogger(__name__)

class BatchYFinanceConnector:
    """
    Conector optimizado para grandes volúmenes de tickers
    """
    
    def __init__(self, data_path: Path = None):
        from config.settings import DATA_DIR
        
        self.data_path = data_path or DATA_DIR / "bronze"
        self.data_path.mkdir(parents=True, exist_ok=True)
        
        # Configuración de estrategia
        self.batch_size = 10          # Tickers por lote
        self.sleep_between_batches = 1.5  # Segundos entre lotes
        self.max_retries = 3          # Reintentos por ticker
        self.retry_delay = 2          # Segundos entre reintentos
        
        # Estadísticas
        self.stats = {
            'total': 0,
            'success': 0,
            'cache_hit': 0,
            'failed': 0,
            'retries': 0
        }
    
    def _should_use_cache(self, ticker: str, start_date: date, end_date: date) -> Tuple[bool, pd.DataFrame]:
        """
        Verifica si tenemos datos en caché que cubran el período solicitado
        """
        cache_file = self.data_path / f"{ticker}_cache.parquet"
        
        if not cache_file.exists():
            return False, pd.DataFrame()
        
        try:
            cached_df = pd.read_parquet(cache_file)
            
            if 'date' in cached_df.columns:
                cached_df['date'] = pd.to_datetime(cached_df['date'])
                cache_min = cached_df['date'].min().date()
                cache_max = cached_df['date'].max().date()
                
                # Si la caché cubre todo el período, usar caché
                if cache_min <= start_date and cache_max >= end_date:
                    # Filtrar por fechas
                    mask = (cached_df['date'].dt.date >= start_date) & (cached_df['date'].dt.date <= end_date)
                    filtered = cached_df[mask].copy()
                    if not filtered.empty:
                        return True, filtered
            
            return False, pd.DataFrame()
            
        except Exception as e:
            logger.warning(f"Error leyendo caché para {ticker}: {e}")
            return False, pd.DataFrame()
    
    def _save_to_cache(self, ticker: str, df: pd.DataFrame):
        """
        Guarda datos en caché local
        """
        if df.empty:
            return
        
        cache_file = self.data_path / f"{ticker}_cache.parquet"
        
        try:
            # Si ya existe, combinar
            if cache_file.exists():
                existing = pd.read_parquet(cache_file)
                df = pd.concat([existing, df]).drop_duplicates(subset=['date'])
            
            df.to_parquet(cache_file)
            logger.debug(f"Caché guardada para {ticker}: {len(df)} registros")
            
        except Exception as e:
            logger.warning(f"Error guardando caché para {ticker}: {e}")
    
    def _fetch_with_retry(self, ticker: str, start_date: date, end_date: date) -> Optional[pd.DataFrame]:
        """
        Descarga con reintentos y backoff exponencial
        """
        for attempt in range(self.max_retries):
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(start=start_date, end=end_date)
                
                if not hist.empty:
                    hist = hist.reset_index()
                    hist['ticker'] = ticker
                    hist.columns = [col.lower().replace(' ', '_') for col in hist.columns]
                    
                    # Renombrar columna de fecha
                    if 'date' not in hist.columns and 'datetime' in hist.columns:
                        hist = hist.rename(columns={'datetime': 'date'})
                    elif 'date' not in hist.columns and 'index' in hist.columns:
                        hist = hist.rename(columns={'index': 'date'})
                    
                    return hist
                else:
                    if attempt == self.max_retries - 1:
                        return pd.DataFrame()
                    
            except Exception as e:
                if attempt == self.max_retries - 1:
                    logger.error(f"Error en {ticker} después de {self.max_retries} intentos: {e}")
                    return None
                
                # Backoff exponencial
                wait_time = self.retry_delay * (2 ** attempt)
                logger.warning(f"Reintento {attempt + 1} para {ticker} en {wait_time}s")
                time.sleep(wait_time)
                self.stats['retries'] += 1
        
        return None
    
    def fetch_prices_batch(self, tickers: List[str], start_date: date, end_date: date, 
                           use_cache: bool = True, show_progress: bool = True) -> pd.DataFrame:
        """
        Descarga múltiple optimizada con:
        - Caché local
        - Procesamiento por lotes
        - Reintentos automáticos
        - Barra de progreso
        
        Args:
            tickers: Lista de símbolos
            start_date: Fecha inicio
            end_date: Fecha fin
            use_cache: Usar caché local
            show_progress: Mostrar barra de progreso
        
        Returns:
            DataFrame combinado de todos los tickers
        """
        tickers = [t.upper().strip() for t in tickers if t]
        self.stats['total'] = len(tickers)
        
        all_data = []
        
        # Configurar iterator con o sin barra de progreso
        if show_progress:
            iterator = tqdm(enumerate(tickers), total=len(tickers), desc="Descargando tickers")
        else:
            iterator = enumerate(tickers)
        
        for idx, ticker in iterator:
            # Verificar caché
            if use_cache:
                cache_hit, cached_data = self._should_use_cache(ticker, start_date, end_date)
                if cache_hit:
                    all_data.append(cached_data)
                    self.stats['cache_hit'] += 1
                    self.stats['success'] += 1
                    if show_progress:
                        iterator.set_postfix({"status": f"✓ {ticker} (caché)"})
                    continue
            
            # Descargar con reintentos
            hist = self._fetch_with_retry(ticker, start_date, end_date)
            
            if hist is not None and not hist.empty:
                all_data.append(hist)
                self.stats['success'] += 1
                
                # Guardar en caché
                if use_cache:
                    self._save_to_cache(ticker, hist)
                
                if show_progress:
                    iterator.set_postfix({"status": f"✓ {ticker}"})
            else:
                self.stats['failed'] += 1
                if show_progress:
                    iterator.set_postfix({"status": f"✗ {ticker}"})
            
            # Sleep entre tickers SOLO si no estamos en el último de un batch
            # La estrategia de batch ya maneja los sleeps agrupados
            if (idx + 1) % self.batch_size == 0 and idx < len(tickers) - 1:
                if show_progress:
                    tqdm.write(f"  ⏳ Pausa de {self.sleep_between_batches}s entre lotes...")
                time.sleep(self.sleep_between_batches)
        
        if not all_data:
            return pd.DataFrame()
        
        result = pd.concat(all_data, ignore_index=True)
        
        # Agregar metadatos
        result['ingestion_time'] = datetime.now()
        result['source'] = 'yfinance_batch'
        
        return result
    
    def get_stats(self) -> Dict:
        """Retorna estadísticas de la última operación"""
        success_rate = (self.stats['success'] / self.stats['total']) * 100 if self.stats['total'] > 0 else 0
        cache_rate = (self.stats['cache_hit'] / self.stats['success']) * 100 if self.stats['success'] > 0 else 0
        
        return {
            'total_tickers': self.stats['total'],
            'successful': self.stats['success'],
            'failed': self.stats['failed'],
            'cache_hits': self.stats['cache_hit'],
            'retries_performed': self.stats['retries'],
            'success_rate_%': round(success_rate, 2),
            'cache_hit_rate_%': round(cache_rate, 2)
        }
    
    def print_stats(self):
        """Imprime estadísticas formateadas"""
        stats = self.get_stats()
        print("\n" + "="*50)
        print("📊 ESTADÍSTICAS DE DESCARGA")
        print("="*50)
        print(f"Total tickers:     {stats['total_tickers']}")
        print(f"Exitosos:          {stats['successful']} ({stats['success_rate_%']}%)")
        print(f"Fallidos:          {stats['failed']}")
        print(f"Cache hits:        {stats['cache_hits']} ({stats['cache_hit_rate_%']}% del éxito)")
        print(f"Reintentos:        {stats['retries_performed']}")
        print("="*50)


# Versión mejorada de la función principal para usar el batch connector
def fetch_large_portfolio(tickers: List[str], days_back: int = 90, use_cache: bool = True):
    """
    Función de alto nivel para descargar portfolios grandes
    
    Args:
        tickers: Lista de tickers (ej: desde config.all_tickers.ALL_TICKERS)
        days_back: Días de histórico
        use_cache: Usar caché local
    
    Returns:
        DataFrame con todos los datos
    """
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=days_back)
    
    print(f"\n🚀 Iniciando descarga optimizada")
    print(f"   Tickers: {len(tickers)}")
    print(f"   Período: {start_date} → {end_date}")
    print(f"   Caché: {'Activada' if use_cache else 'Desactivada'}")
    print()
    
    connector = BatchYFinanceConnector()
    
    # Configurar estrategia según cantidad
    if len(tickers) > 100:
        connector.batch_size = 15
        connector.sleep_between_batches = 2.0
        print("   📦 Modo: Portfolio grande (>100 tickers)")
        print(f"   Batch size: {connector.batch_size}")
        print(f"   Pausa entre batches: {connector.sleep_between_batches}s")
    elif len(tickers) > 50:
        connector.batch_size = 10
        connector.sleep_between_batches = 1.5
        print("   📦 Modo: Portfolio mediano (50-100 tickers)")
    else:
        connector.batch_size = 5
        connector.sleep_between_batches = 1.0
        print("   📦 Modo: Portfolio pequeño (<50 tickers)")
    
    print()
    
    # Descargar
    df = connector.fetch_prices_batch(
        tickers=tickers,
        start_date=start_date,
        end_date=end_date,
        use_cache=use_cache,
        show_progress=True
    )
    
    # Mostrar estadísticas
    connector.print_stats()
    
    return df