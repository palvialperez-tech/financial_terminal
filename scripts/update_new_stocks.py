
"""
Actualiza solo los stocks nuevos que no están en la base de datos
Detecta automáticamente qué tickers faltan y los agrega
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
from pathlib import Path
from config.settings import DATA_DIR
from config.all_tickers import ALL_TICKERS

def get_existing_tickers():
    """Obtiene los tickers que ya tenemos en la base de datos"""
    
    data_path = DATA_DIR / "bronze" / "5years" / "all_5years_enriched.parquet"
    
    if not data_path.exists():
        return []
    
    df = pd.read_parquet(data_path)
    return df['ticker'].unique().tolist()

def get_missing_tickers(all_tickers, existing_tickers):
    """Identifica los tickers que faltan"""
    return list(set(all_tickers) - set(existing_tickers))

def fetch_missing_prices(missing_tickers, days_back=1825):
    """Descarga solo los tickers faltantes"""
    
    print(f"\n📥 Descargando {len(missing_tickers)} stocks nuevos...")
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    
    new_data = []
    
    for ticker in missing_tickers:
        try:
            print(f"   🌐 Descargando {ticker}...")
            stock = yf.Ticker(ticker)
            hist = stock.history(start=start_date, end=end_date)
            
            if not hist.empty:
                hist.columns = [col.lower() for col in hist.columns]
                hist = hist.reset_index()
                hist['ticker'] = ticker
                
                # Renombrar columna de fecha
                if 'date' not in hist.columns and 'datetime' in hist.columns:
                    hist = hist.rename(columns={'datetime': 'date'})
                
                new_data.append(hist)
                print(f"      ✅ {len(hist)} registros")
            else:
                print(f"      ⚠️ Sin datos para {ticker}")
                
        except Exception as e:
            print(f"      ❌ Error: {e}")
    
    return pd.concat(new_data, ignore_index=True) if new_data else pd.DataFrame()

def fetch_missing_names(missing_tickers):
    """Obtiene los nombres de los stocks faltantes"""
    
    print(f"\n📝 Obteniendo nombres de {len(missing_tickers)} stocks nuevos...")
    
    names_data = []
    
    for ticker in missing_tickers:
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            name = info.get('longName', info.get('shortName', ticker))
            sector = info.get('sector', 'Unknown')
            industry = info.get('industry', 'Unknown')
            
            names_data.append({
                'ticker': ticker,
                'name': name,
                'sector': sector,
                'industry': industry
            })
            print(f"   ✅ {ticker} → {name[:40]}...")
            
        except Exception as e:
            print(f"   ⚠️ {ticker} → Error: {e}")
            names_data.append({
                'ticker': ticker,
                'name': ticker,
                'sector': 'Unknown',
                'industry': 'Unknown'
            })
    
    return pd.DataFrame(names_data)

def append_to_existing_data(new_prices_df, new_names_df):
    """Agrega los nuevos datos a los archivos existentes"""
    
    # Cargar datos existentes
    prices_path = DATA_DIR / "bronze" / "5years" / "all_5years.parquet"
    enriched_path = DATA_DIR / "bronze" / "5years" / "all_5years_enriched.parquet"
    names_path = DATA_DIR / "bronze" / "5years" / "stock_names.parquet"
    
    # 1. Actualizar precios
    if prices_path.exists():
        existing_prices = pd.read_parquet(prices_path)
        updated_prices = pd.concat([existing_prices, new_prices_df], ignore_index=True)
        updated_prices.to_parquet(prices_path, compression='snappy')
        print(f"\n✅ Precios actualizados: {len(updated_prices):,} registros")
    else:
        new_prices_df.to_parquet(prices_path, compression='snappy')
        print(f"\n✅ Archivo de precios creado: {len(new_prices_df):,} registros")
    
    # 2. Actualizar nombres
    if names_path.exists():
        existing_names = pd.read_parquet(names_path)
        updated_names = pd.concat([existing_names, new_names_df], ignore_index=True)
        updated_names = updated_names.drop_duplicates(subset=['ticker'])
        updated_names.to_parquet(names_path, compression='snappy')
        print(f"✅ Nombres actualizados: {len(updated_names)} stocks")
    else:
        new_names_df.to_parquet(names_path, compression='snappy')
        print(f"✅ Archivo de nombres creado: {len(new_names_df)} stocks")
    
    # 3. Actualizar datos enriquecidos
    if enriched_path.exists():
        existing_enriched = pd.read_parquet(enriched_path)
        
        # Combinar nuevos precios con nombres
        new_enriched = new_prices_df.merge(new_names_df, on='ticker', how='left')
        
        updated_enriched = pd.concat([existing_enriched, new_enriched], ignore_index=True)
        updated_enriched.to_parquet(enriched_path, compression='snappy')
        print(f"✅ Datos enriquecidos actualizados: {len(updated_enriched):,} registros")
    else:
        new_enriched = new_prices_df.merge(new_names_df, on='ticker', how='left')
        new_enriched.to_parquet(enriched_path, compression='snappy')
        print(f"✅ Archivo enriquecido creado: {len(new_enriched):,} registros")

def main():
    """Función principal"""
    print("\n" + "🚀"*30)
    print("ACTUALIZACIÓN AUTOMÁTICA DE STOCKS")
    print("🚀"*30)
    
    # 1. Identificar qué tickers tenemos
    existing = get_existing_tickers()
    print(f"\n📊 Stocks existentes: {len(existing)}")
    print(f"📊 Stocks en configuración: {len(ALL_TICKERS)}")
    
    # 2. Identificar faltantes
    missing = get_missing_tickers(ALL_TICKERS, existing)
    
    if not missing:
        print("\n✅ No hay stocks nuevos para agregar")
        print("   Todos los stocks ya están en la base de datos")
        return
    
    print(f"\n🆕 Stocks nuevos detectados: {len(missing)}")
    print(f"   {missing[:10]}{'...' if len(missing) > 10 else ''}")
    
    # 3. Confirmar
    response = input("\n¿Deseas descargar los datos de estos stocks? (s/n): ").lower()
    if response != 's':
        print("❌ Operación cancelada")
        return
    
    # 4. Descargar precios de los faltantes
    new_prices = fetch_missing_prices(missing)
    
    if new_prices.empty:
        print("❌ No se pudieron descargar precios para los nuevos stocks")
        return
    
    # 5. Obtener nombres de los faltantes
    new_names = fetch_missing_names(missing)
    
    # 6. Agregar a los archivos existentes
    append_to_existing_data(new_prices, new_names)
    
    print("\n" + "🎉"*30)
    print("ACTUALIZACIÓN COMPLETADA")
    print("🎉"*30)
    print("\n💡 Ahora puedes ejecutar el dashboard para ver los nuevos stocks")

if __name__ == "__main__":
    main()