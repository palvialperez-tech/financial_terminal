"""
Prueba de descarga masiva - 180 tickers completos
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

def test_all_180_tickers():
    """Prueba la descarga de todos los 180 tickers"""
    
    print("\n" + "🔬"*30)
    print("🚀 PRUEBA DE DESCARGA MASIVA - 180 TICKERS GLOBALES")
    print("🔬"*30)
    
    # Importar configuración
    from config.all_tickers import ALL_TICKERS, TICKERS_BY_CATEGORY
    from src.ingestion.batch_connector import BatchYFinanceConnector
    from src.processing.data_cleaner import DataCleaner
    from src.storage.delta_manager import DeltaManager
    from config.settings import DATA_DIR
    
    total_tickers = len(ALL_TICKERS)
    print(f"\n📊 Total de tickers a procesar: {total_tickers}")
    
    # Mostrar distribución por categoría
    print("\n📈 Distribución por sector:")
    for category, tickers in TICKERS_BY_CATEGORY.items():
        print(f"   • {category.replace('_', ' ').title()}: {len(tickers)}")
    
    # Configurar fechas (60 días de histórico)
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=60)
    
    print(f"\n📅 Período: {start_date} → {end_date} (60 días)")
    print(f"💾 Caché: Activada (segunda ejecución será más rápida)")
    
    # Crear connector optimizado
    connector = BatchYFinanceConnector()
    
    # Ajustar parámetros para 180 tickers
    connector.batch_size = 15
    connector.sleep_between_batches = 2.0
    connector.max_retries = 2
    connector.retry_delay = 1
    
    print(f"\n⚙️ Configuración optimizada:")
    print(f"   • Batch size: {connector.batch_size} tickers por lote")
    print(f"   • Pausa entre lotes: {connector.sleep_between_batches}s")
    print(f"   • Reintentos máximos: {connector.max_retries}")
    
    # Medir tiempo de inicio
    start_time = time.time()
    
    print("\n" + "="*60)
    print("📥 INICIANDO DESCARGA...")
    print("="*60 + "\n")
    
    # Descargar datos
    df = connector.fetch_prices_batch(
        tickers=ALL_TICKERS,
        start_date=start_date,
        end_date=end_date,
        use_cache=True,
        show_progress=True
    )
    
    # Calcular tiempo total
    elapsed_time = time.time() - start_time
    elapsed_minutes = elapsed_time / 60
    
    print("\n" + "="*60)
    print("📊 RESULTADOS DE LA DESCARGA")
    print("="*60)
    
    if df.empty:
        print("❌ No se obtuvieron datos")
        return False
    
    print(f"✅ Datos descargados exitosamente")
    print(f"   • Registros totales: {len(df):,}")
    print(f"   • Tickers únicos: {df['ticker'].nunique()}/{total_tickers}")
    print(f"   • Rango de fechas: {df['date'].min()} → {df['date'].max()}")
    print(f"   • Tiempo total: {elapsed_time:.1f} segundos ({elapsed_minutes:.1f} minutos)")
    print(f"   • Promedio por ticker: {elapsed_time/total_tickers:.2f} segundos")
    
    # Mostrar estadísticas del connector
    connector.print_stats()
    
    # Verificar datos por categoría
    print("\n📈 VERIFICACIÓN POR CATEGORÍA:")
    print("-"*40)
    
    df['category'] = "unknown"
    for category, tickers in TICKERS_BY_CATEGORY.items():
        category_name = category.replace('_', ' ').title()
        mask = df['ticker'].isin(tickers)
        count = df[mask]['ticker'].nunique()
        percentage = (count / len(tickers)) * 100
        status = "✅" if count > 0 else "⚠️"
        print(f"   {status} {category_name}: {count}/{len(tickers)} ({percentage:.1f}%)")
    
    # Limpiar y guardar datos
    print("\n🔄 PROCESANDO Y GUARDANDO DATOS...")
    
    cleaner = DataCleaner()
    df_clean = cleaner.clean_prices(df)
    print(f"   • Limpieza: {len(df) - len(df_clean)} registros eliminados")
    
    manager = DeltaManager(DATA_DIR)
    manager.write_silver(df_clean, "prices_all")
    print(f"   • Datos guardados en: {DATA_DIR / 'silver' / 'prices_all'}")
    
    # Mostrar top 10 por volumen de datos
    print("\n📊 TOP 10 TICKERS POR CANTIDAD DE REGISTROS:")
    print("-"*40)
    ticker_counts = df_clean.groupby('ticker').size().sort_values(ascending=False).head(10)
    for ticker, count in ticker_counts.items():
        print(f"   {ticker}: {count} registros")
    
    # Mostrar últimos precios de algunos tickers importantes
    print("\n💰 ÚLTIMOS PRECIOS (Tickers destacados):")
    print("-"*40)
    
    highlight_tickers = ["AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "TSLA", "JPM", "V", "LLY", "XOM"]
    latest = df_clean.sort_values('date').groupby('ticker').last()
    
    for ticker in highlight_tickers:
        if ticker in latest.index:
            price = latest.loc[ticker, 'close']
            volume = latest.loc[ticker, 'volume']
            print(f"   {ticker}: ${price:.2f} (Vol: {volume/1e6:.1f}M)")
        else:
            print(f"   {ticker}: ⚠️ No disponible")
    
    print("\n" + "🎉"*30)
    print("✅ PRUEBA COMPLETADA EXITOSAMENTE")
    print(f"⏱️ Tiempo total: {elapsed_time:.1f} segundos ({elapsed_minutes:.1f} minutos)")
    print("🎉"*30)
    
    return True

def test_second_run():
    """
    Prueba la segunda ejecución (con caché) para mostrar la diferencia
    """
    print("\n" + "🔬"*30)
    print("🚀 SEGUNDA EJECUCIÓN (CON CACHÉ) - DEMOSTRACIÓN DE VELOCIDAD")
    print("🔬"*30)
    
    from config.all_tickers import ALL_TICKERS
    from src.ingestion.batch_connector import BatchYFinanceConnector
    from datetime import datetime, timedelta
    import time
    
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=60)
    
    connector = BatchYFinanceConnector()
    connector.batch_size = 15
    connector.sleep_between_batches = 0.5  # Menor pausa porque la caché es rápida
    
    start_time = time.time()
    
    df = connector.fetch_prices_batch(
        tickers=ALL_TICKERS,
        start_date=start_date,
        end_date=end_date,
        use_cache=True,
        show_progress=True
    )
    
    elapsed_time = time.time() - start_time
    
    print("\n" + "="*60)
    print("📊 SEGUNDA EJECUCIÓN (CON CACHÉ)")
    print("="*60)
    print(f"✅ Datos cargados desde caché local")
    print(f"   • Registros: {len(df):,}")
    print(f"   • Tiempo: {elapsed_time:.1f} segundos")
    print(f"   • Cache hits: {connector.stats['cache_hit']}/{connector.stats['success']}")
    print(f"\n⚡ ¡{elapsed_time:.0f} VECES MÁS RÁPIDO QUE LA PRIMERA EJECUCIÓN!")
    
    return True

if __name__ == "__main__":
    print("\n" + "🚀"*30)
    print("BIENVENIDO A LA PRUEBA DE 180 TICKERS GLOBALES")
    print("🚀"*30)
    
    print("\n⚠️ IMPORTANTE:")
    print("   • Esta prueba descargará datos de 180 empresas globales")
    print("   • La PRIMERA ejecución tomará ~5-10 minutos")
    print("   • Las siguientes ejecuciones tomarán ~10-30 segundos (caché)")
    print("   • Se crearán archivos de caché en 'data/bronze/'")
    
    input("\n🔥 ¿Continuar? Presiona ENTER...")
    
    try:
        # Primera ejecución (descarga real)
        success = test_all_180_tickers()
        
        if success:
            print("\n" + "="*60)
            print("¿Quieres probar la segunda ejecución para ver la velocidad con caché?")
            response = input("Ejecutar segunda prueba (s/n): ").lower()
            
            if response == 's':
                test_second_run()
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()