"""
Enriquece los datos de stocks agregando nombres completos de empresas
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import yfinance as yf
from pathlib import Path
from config.settings import DATA_DIR
from config.all_tickers import ALL_TICKERS

def get_stock_names(tickers):
    """Obtiene el nombre completo de cada ticker"""
    
    print("\n" + "="*60)
    print("📝 OBTENIENDO NOMBRES DE STOCKS")
    print("="*60)
    
    stock_names = {}
    failed = []
    
    for i, ticker in enumerate(tickers):
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            name = info.get('longName', info.get('shortName', ticker))
            sector = info.get('sector', 'Unknown')
            industry = info.get('industry', 'Unknown')
            
            stock_names[ticker] = {
                'name': name,
                'sector': sector,
                'industry': industry
            }
            
            print(f"✅ {i+1:3d}/{len(tickers)}: {ticker} → {name[:50]}...")
            
        except Exception as e:
            print(f"⚠️ {i+1:3d}/{len(tickers)}: {ticker} → Error: {e}")
            stock_names[ticker] = {
                'name': ticker,
                'sector': 'Unknown',
                'industry': 'Unknown'
            }
            failed.append(ticker)
    
    print("\n" + "="*60)
    print(f"✅ Completado: {len(stock_names) - len(failed)} exitosos, {len(failed)} fallidos")
    if failed:
        print(f"⚠️ Fallidos: {failed}")
    
    return stock_names

def enrich_existing_data():
    """Agrega nombres a los datos existentes de 5 años"""
    
    print("\n" + "="*60)
    print("📊 ENRIQUECIENDO DATOS EXISTENTES")
    print("="*60)
    
    # Cargar datos existentes
    data_path = DATA_DIR / "bronze" / "5years" / "all_5years.parquet"
    
    if not data_path.exists():
        print("❌ No se encontraron datos de 5 años")
        print("   Ejecuta primero: python scripts/fetch_5years_data.py")
        return False
    
    print(f"\n📥 Cargando datos existentes...")
    df = pd.read_parquet(data_path)
    
    # Verificar y normalizar nombres de columnas
    print(f"   Columnas originales: {df.columns.tolist()}")
    
    # Renombrar columna de fecha si es necesario
    if 'Date' in df.columns:
        df = df.rename(columns={'Date': 'date'})
    elif 'datetime' in df.columns:
        df = df.rename(columns={'datetime': 'date'})
    
    print(f"   Registros: {len(df):,}")
    print(f"   Stocks únicos: {df['ticker'].nunique()}")
    
    # Obtener nombres
    tickers = df['ticker'].unique()
    stock_names = get_stock_names(tickers)
    
    # Crear DataFrame de nombres
    names_df = pd.DataFrame([
        {
            'ticker': ticker,
            'name': info['name'],
            'sector': info['sector'],
            'industry': info['industry']
        }
        for ticker, info in stock_names.items()
    ])
    
    # Guardar nombres
    names_path = DATA_DIR / "bronze" / "5years" / "stock_names.parquet"
    names_df.to_parquet(names_path, compression='snappy')
    print(f"\n💾 Nombres guardados en: {names_path}")
    print(f"   {len(names_df)} stocks")
    
    # Mostrar muestra
    print("\n📋 MUESTRA DE NOMBRES:")
    print("-"*60)
    print(names_df.head(10).to_string(index=False))
    
    # Guardar versión enriquecida de los datos originales (solo agregar nombre)
    df_enriched = df.merge(names_df, on='ticker', how='left')
    
    # Guardar datos enriquecidos
    enriched_path = DATA_DIR / "bronze" / "5years" / "all_5years_enriched.parquet"
    df_enriched.to_parquet(enriched_path, compression='snappy')
    print(f"\n💾 Datos enriquecidos guardados en: {enriched_path}")
    
    return True

def create_enriched_dataframe():
    """Verifica y muestra el DataFrame enriquecido"""
    
    print("\n" + "="*60)
    print("🔗 VERIFICANDO DATAFRAME ENRIQUECIDO")
    print("="*60)
    
    # Cargar datos enriquecidos
    enriched_path = DATA_DIR / "bronze" / "5years" / "all_5years_enriched.parquet"
    
    if not enriched_path.exists():
        print("❌ No se encontraron datos enriquecidos")
        print("   Ejecuta primero: enrich_existing_data()")
        return None
    
    df_enriched = pd.read_parquet(enriched_path)
    
    print(f"\n✅ DataFrame enriquecido cargado:")
    print(f"   Registros: {len(df_enriched):,}")
    print(f"   Columnas: {df_enriched.columns.tolist()}")
    
    # Mostrar muestra usando la columna correcta
    print("\n📋 MUESTRA DE DATOS ENRIQUECIDOS:")
    print("-"*80)
    
    # Determinar qué columnas están disponibles
    display_cols = ['ticker', 'name']
    if 'date' in df_enriched.columns:
        display_cols.append('date')
    elif 'Date' in df_enriched.columns:
        display_cols.append('Date')
    
    display_cols.extend(['close', 'sector', 'industry'])
    
    # Filtrar solo columnas que existen
    display_cols = [col for col in display_cols if col in df_enriched.columns]
    
    print(df_enriched[display_cols].head(10).to_string(index=False))
    
    return df_enriched

if __name__ == "__main__":
    print("\n" + "🚀"*30)
    print("ENRIQUECIMIENTO DE DATOS DE STOCKS")
    print("🚀"*30)
    
    # Paso 1: Enriquecer datos existentes
    success = enrich_existing_data()
    
    if success:
        # Paso 2: Verificar DataFrame enriquecido
        create_enriched_dataframe()
    
    print("\n" + "🎉"*30)
    print("PROCESO COMPLETADO")
    print("🎉"*30)