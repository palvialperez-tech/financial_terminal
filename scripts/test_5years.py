"""
Prueba del sistema con 5 años de datos - VERSIÓN CORREGIDA
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from datetime import datetime

def test_5years_system():
    """Prueba el sistema completo con 5 años"""
    
    print("\n" + "="*70)
    print("🧪 PRUEBA DEL SISTEMA CON 5 AÑOS DE DATOS")
    print("="*70)
    
    # 1. Verificar si existen datos de 5 años
    from config.settings import DATA_DIR
    
    data_path = DATA_DIR / "bronze" / "5years" / "all_5years.parquet"
    
    if not data_path.exists():
        print("\n❌ No se encontraron datos de 5 años")
        print("   Ejecuta primero: python scripts/fetch_5years_data.py")
        return False
    
    print(f"\n📥 Cargando datos de 5 años...")
    df = pd.read_parquet(data_path)
    
    # Verificar nombres de columnas
    print(f"Columnas disponibles: {df.columns.tolist()}")
    
    # Asegurar que tenemos la columna de fecha (puede ser 'Date' o 'date')
    if 'Date' in df.columns:
        df = df.rename(columns={'Date': 'date'})
    elif 'datetime' in df.columns:
        df = df.rename(columns={'datetime': 'date'})
    
    # Convertir fecha a datetime si es necesario
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
    
    print(f"✅ Datos cargados:")
    print(f"   Registros: {len(df):,}")
    print(f"   Tickers: {df['ticker'].nunique()}")
    
    if 'date' in df.columns:
        print(f"   Período: {df['date'].min()} → {df['date'].max()}")
    
    # 2. Probar scoring de largo plazo
    print("\n" + "="*70)
    print("📊 ANALIZANDO TICKERS SELECCIONADOS")
    print("="*70)
    
    from src.analytics.long_term_scoring import LongTermScorer
    
    scorer = LongTermScorer()
    
    # Tickers a analizar
    test_tickers = ["AAPL", "MSFT", "NVDA", "JPM", "LLY", "TSM", "GOOGL"]
    
    results = []
    
    for ticker in test_tickers:
        print(f"\n🔍 Analizando {ticker}...")
        
        ticker_data = df[df['ticker'] == ticker].sort_values('date')
        
        if ticker_data.empty:
            print(f"   ⚠️ No hay datos para {ticker}")
            continue
        
        # Asegurar que el DataFrame tiene las columnas necesarias
        if 'close' not in ticker_data.columns:
            if 'Close' in ticker_data.columns:
                ticker_data = ticker_data.rename(columns={'Close': 'close'})
            else:
                print(f"   ⚠️ No hay columna 'close' para {ticker}")
                continue
        
        print(f"   📊 Registros: {len(ticker_data)}")
        print(f"   💰 Precio actual: ${ticker_data['close'].iloc[-1]:.2f}")
        
        # Calcular score de largo plazo
        try:
            score = scorer.calculate(ticker, ticker_data)
            
            results.append({
                'ticker': ticker,
                'long_term_score': score['long_term_score'],
                'trend_score': score['trend_score'],
                'cycle_score': score['cycle_score'],
                'consistency_score': score['consistency_score'],
                'current_price': score['current_price']
            })
            
            print(f"   📈 Score largo plazo: {score['long_term_score']:.1f}/100")
            print(f"      - Tendencia: {score['trend_score']:.1f}")
            print(f"      - Ciclo: {score['cycle_score']:.1f}")
            print(f"      - Consistencia: {score['consistency_score']:.1f}")
            
            if 'trend_details' in score and score['trend_details'].get('reasons'):
                for reason in score['trend_details']['reasons'][:2]:
                    print(f"      • {reason}")
                    
        except Exception as e:
            print(f"   ❌ Error en scoring: {e}")
            continue
    
    # 3. Mostrar ranking
    if results:
        print("\n" + "="*70)
        print("🏆 RANKING DE LARGO PLAZO")
        print("="*70)
        
        df_results = pd.DataFrame(results)
        df_results = df_results.sort_values('long_term_score', ascending=False)
        
        print(f"\n{'Ticker':<10} {'Score LP':<12} {'Tendencia':<12} {'Ciclo':<10} {'Consistencia':<12} {'Precio':<10}")
        print("-"*70)
        
        for _, row in df_results.iterrows():
            print(f"{row['ticker']:<10} {row['long_term_score']:<12.1f} "
                  f"{row['trend_score']:<12.1f} {row['cycle_score']:<10.1f} "
                  f"{row['consistency_score']:<12.1f} ${row['current_price']:<10.2f}")
    else:
        print("\n❌ No se pudieron analizar tickers")
    
    print("\n" + "🎉"*35)
    print("PRUEBA COMPLETADA")
    print("🎉"*35)
    
    return bool(results)

if __name__ == "__main__":
    test_5years_system()