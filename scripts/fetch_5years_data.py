"""
Descarga optimizada de 5 años de datos históricos
Para inversión de largo plazo
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yfinance as yf
import pandas as pd
import time
from datetime import datetime, timedelta
from pathlib import Path
import warnings
warnings.filterwarnings('ignore')

from config.settings import DATA_DIR, BATCH_SIZE, SLEEP_BETWEEN_BATCHES, HISTORICAL_DAYS
from config.all_tickers import ALL_TICKERS

class FiveYearDataFetcher:
    """Descarga optimizada para 5 años de datos"""
    
    def __init__(self):
        self.data_dir = DATA_DIR / "bronze" / "5years"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.end_date = datetime.now()
        self.start_date = self.end_date - timedelta(days=HISTORICAL_DAYS)
        
        self.results = {}
        self.stats = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'cached': 0
        }
    
    def check_cache(self, ticker: str) -> pd.DataFrame:
        """Verifica si ya existe caché para el ticker"""
        cache_file = self.data_dir / f"{ticker}_5y.parquet"
        if cache_file.exists():
            df = pd.read_parquet(cache_file)
            # Verificar que los datos son recientes (menos de 7 días)
            if (datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)).days < 7:
                self.stats['cached'] += 1
                return df
        return pd.DataFrame()
    
    def save_cache(self, ticker: str, df: pd.DataFrame):
        """Guarda datos en caché"""
        cache_file = self.data_dir / f"{ticker}_5y.parquet"
        df.to_parquet(cache_file, compression='snappy')
    
    def fetch_ticker(self, ticker: str, use_cache: bool = True) -> pd.DataFrame:
        """Descarga un ticker individual"""
        
        # Verificar caché
        if use_cache:
            cached = self.check_cache(ticker)
            if not cached.empty:
                print(f"   📦 {ticker}: Usando caché ({len(cached)} registros)")
                return cached
        
        try:
            print(f"   🌐 {ticker}: Descargando 5 años...")
            stock = yf.Ticker(ticker)
            hist = stock.history(start=self.start_date, end=self.end_date)
            
            if hist.empty:
                print(f"   ⚠️ {ticker}: Sin datos")
                self.stats['failed'] += 1
                return pd.DataFrame()
            
            # Normalizar columnas
            hist.columns = [col.lower() for col in hist.columns]
            hist['ticker'] = ticker
            hist = hist.reset_index()
            
            # Renombrar columna de fecha
            if 'date' not in hist.columns and 'datetime' in hist.columns:
                hist = hist.rename(columns={'datetime': 'date'})
            elif 'date' not in hist.columns and 'index' in hist.columns:
                hist = hist.rename(columns={'index': 'date'})
            
            # Guardar en caché
            self.save_cache(ticker, hist)
            
            print(f"   ✅ {ticker}: {len(hist)} registros (5 años)")
            self.stats['success'] += 1
            return hist
            
        except Exception as e:
            print(f"   ❌ {ticker}: Error - {str(e)[:50]}")
            self.stats['failed'] += 1
            return pd.DataFrame()
    
    def fetch_all(self, tickers: list, use_cache: bool = True):
        """Descarga todos los tickers en lotes"""
        
        print("\n" + "="*70)
        print("📊 DESCARGA DE 5 AÑOS DE DATOS HISTÓRICOS")
        print("="*70)
        print(f"📅 Período: {self.start_date.date()} → {self.end_date.date()}")
        print(f"📈 Total tickers: {len(tickers)}")
        print(f"💾 Almacenamiento: {self.data_dir}")
        print(f"⚙️ Batch size: {BATCH_SIZE}, Pausa: {SLEEP_BETWEEN_BATCHES}s")
        print("="*70)
        
        self.stats['total'] = len(tickers)
        
        total_batches = (len(tickers) + BATCH_SIZE - 1) // BATCH_SIZE
        
        for batch_num in range(total_batches):
            start_idx = batch_num * BATCH_SIZE
            end_idx = min(start_idx + BATCH_SIZE, len(tickers))
            batch_tickers = tickers[start_idx:end_idx]
            
            print(f"\n📦 Lote {batch_num + 1}/{total_batches} ({len(batch_tickers)} tickers)")
            print("-" * 40)
            
            batch_start = time.time()
            
            for ticker in batch_tickers:
                df = self.fetch_ticker(ticker, use_cache)
                if not df.empty:
                    self.results[ticker] = df
            
            batch_time = time.time() - batch_start
            print(f"\n   ⏱️ Lote completado en {batch_time:.1f}s")
            
            if batch_num < total_batches - 1:
                print(f"   ⏳ Esperando {SLEEP_BETWEEN_BATCHES}s...")
                time.sleep(SLEEP_BETWEEN_BATCHES)
        
        # Estadísticas finales
        print("\n" + "="*70)
        print("📊 ESTADÍSTICAS DE DESCARGA")
        print("="*70)
        print(f"✅ Exitosos: {self.stats['success']}/{self.stats['total']}")
        print(f"📦 Cache hits: {self.stats['cached']}")
        print(f"❌ Fallidos: {self.stats['failed']}")
        print(f"💾 Datos totales: {sum(len(df) for df in self.results.values()):,} registros")
        print("="*70)
    
    def get_combined_data(self) -> pd.DataFrame:
        """Combina todos los datos en un solo DataFrame"""
        if not self.results:
            return pd.DataFrame()
        
        all_dfs = []
        for ticker, df in self.results.items():
            all_dfs.append(df)
        
        combined = pd.concat(all_dfs, ignore_index=True)
        return combined
    
    def save_combined(self, filename: str = "all_5years.parquet"):
        """Guarda todos los datos combinados"""
        combined = self.get_combined_data()
        if not combined.empty:
            output_path = self.data_dir / filename
            combined.to_parquet(output_path, compression='snappy')
            print(f"\n💾 Datos combinados guardados: {output_path}")
            print(f"   {len(combined)} registros, {combined['ticker'].nunique()} tickers")
            return output_path
        return None


def main():
    """Función principal"""
    print("\n" + "🚀"*35)
    print("SISTEMA DE DESCARGA - 5 AÑOS DE DATOS")
    print("🚀"*35)
    
    # Filtrar tickers problemáticos conocidos
    tickers = [t for t in ALL_TICKERS if t not in ["SQ", "DFS", "BRK.B"]]
    
    print(f"\n📋 Tickers a procesar: {len(tickers)}")
    
    # Preguntar si usar caché
    use_cache = input("¿Usar caché existente? (s/n): ").lower() == 's'
    
    # Ejecutar descarga
    fetcher = FiveYearDataFetcher()
    fetcher.fetch_all(tickers, use_cache=use_cache)
    
    # Guardar datos combinados
    output_path = fetcher.save_combined()
    
    if output_path:
        print(f"\n✅ Datos listos para análisis")
        print(f"   Ruta: {output_path}")
        
        # Mostrar muestra
        df = pd.read_parquet(output_path)
        print(f"\n📊 Muestra de datos:")
        print(df.head(10))
    
    print("\n" + "🎉"*35)
    print("DESCARGA COMPLETADA")
    print("🎉"*35)


if __name__ == "__main__":
    main()