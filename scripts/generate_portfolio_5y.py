"""
Versión para 5 años de datos históricos
Inversión a largo plazo
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
from pathlib import Path
import time

# Configuración
HISTORICAL_DAYS = 1825  # 5 años
BATCH_SIZE = 20
SLEEP_BETWEEN_BATCHES = 2

def fetch_5y_data(tickers, batch_size=BATCH_SIZE):
    """Descarga 5 años de datos en lotes"""
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=HISTORICAL_DAYS)
    
    print(f"\n{'='*60}")
    print(f"📊 DESCARGA DE 5 AÑOS DE DATOS")
    print(f"{'='*60}")
    print(f"📅 Período: {start_date.date()} → {end_date.date()}")
    print(f"📈 Tickers: {len(tickers)}")
    print(f"💾 Espacio estimado: ~{len(tickers) * 15 / 1024:.1f} GB")
    print(f"⏱️ Tiempo estimado: {len(tickers) * 3 / 60:.1f} minutos")
    print(f"{'='*60}\n")
    
    all_data = {}
    total_batches = (len(tickers) + batch_size - 1) // batch_size
    
    for batch_num in range(total_batches):
        start_idx = batch_num * batch_size
        end_idx = min(start_idx + batch_size, len(tickers))
        batch_tickers = tickers[start_idx:end_idx]
        
        print(f"\n📦 Lote {batch_num + 1}/{total_batches} ({len(batch_tickers)} tickers)")
        print(f"   Tickers: {', '.join(batch_tickers[:5])}{'...' if len(batch_tickers) > 5 else ''}")
        
        batch_start = time.time()
        
        for ticker in batch_tickers:
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(start=start_date, end=end_date)
                
                if not hist.empty:
                    hist.columns = [col.lower() for col in hist.columns]
                    all_data[ticker] = (None, hist)  # Por ahora sin fundamentales
                    print(f"   ✓ {ticker}: {len(hist)} registros")
                else:
                    print(f"   ⚠️ {ticker}: Sin datos")
                    
            except Exception as e:
                print(f"   ✗ {ticker}: Error - {str(e)[:50]}")
        
        batch_time = time.time() - batch_start
        print(f"   ⏱️ Lote completado en {batch_time:.1f}s")
        
        if batch_num < total_batches - 1:
            print(f"   ⏳ Esperando {SLEEP_BETWEEN_BATCHES}s antes del siguiente lote...")
            time.sleep(SLEEP_BETWEEN_BATCHES)
    
    print(f"\n✅ Descarga completada: {len(all_data)}/{len(tickers)} tickers")
    return all_data

if __name__ == "__main__":
    from config.all_tickers import ALL_TICKERS
    
    # Filtrar tickers problemáticos
    tickers = [t for t in ALL_TICKERS if t not in ["SQ", "DFS", "BRK.B"]]
    
    data = fetch_5y_data(tickers)
    
    print(f"\n📊 Resumen final:")
    print(f"   Tickers exitosos: {len(data)}")
    print(f"   Total registros: {sum(len(df) for _, df in data.values()):,}")