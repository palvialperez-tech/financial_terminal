"""
Prueba local con batch processing optimizado
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from datetime import datetime, timedelta

def test_optimized_pipeline():
    """Prueba el pipeline con batch connector optimizado"""
    
    from src.ingestion.batch_connector import fetch_large_portfolio, BatchYFinanceConnector
    from src.processing.data_cleaner import DataCleaner
    from src.storage.delta_manager import DeltaManager
    from config.settings import DATA_DIR
    from config.all_tickers import ALL_TICKERS  # La lista que creamos antes
    
    print("\n" + "="*60)
    print("🚀 PIPELINE OPTIMIZADO - DESCARGA MASIVA")
    print("="*60)
    
    # Configurar cantidad de tickers a probar
    # Puedes empezar con 50, luego 100, luego todos
    
    # Opción 1: Probar con una muestra
    sample_tickers = ALL_TICKERS[:50]  # Primeros 50
    print(f"📊 Probando con {len(sample_tickers)} tickers")
    
    # Opción 2: Todos los tickers (descomentar cuando estés listo)
    # sample_tickers = ALL_TICKERS
    
    # Descargar datos
    df = fetch_large_portfolio(
        tickers=sample_tickers,
        days_back=60,  # 2 meses de histórico
        use_cache=True
    )
    
    if df.empty:
        print("❌ No se obtuvieron datos")
        return False
    
    print(f"\n✓ Datos descargados: {len(df)} registros")
    print(f"  Tickers únicos: {df['ticker'].nunique()}")
    print(f"  Rango fechas: {df['date'].min()} a {df['date'].max()}")
    
    # Limpiar datos
    print("\n🔄 Limpiando datos...")
    cleaner = DataCleaner()
    df_clean = cleaner.clean_prices(df)
    print(f"  Registros después limpieza: {len(df_clean)}")
    
    # Guardar
    manager = DeltaManager(DATA_DIR)
    manager.write_silver(df_clean, "prices")
    print("✓ Datos guardados en capa SILVER")
    
    # Mostrar últimos precios
    print("\n📈 Últimos precios:")
    latest = df_clean.sort_values('date').groupby('ticker').last()
    for ticker in latest.head(10).index:
        price = latest.loc[ticker, 'close']
        print(f"  {ticker}: ${price:.2f}")
    
    print("\n" + "🎉"*20)
    print("DESCARGA OPTIMIZADA COMPLETADA")
    print("🎉"*20)
    
    return True

if __name__ == "__main__":
    test_optimized_pipeline()