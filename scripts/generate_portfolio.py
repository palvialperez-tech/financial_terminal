"""
Script para generar cartera recomendada automáticamente
Ejecutar periódicamente para rebalancear
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
from pathlib import Path

from src.analytics.scoring_engine import PortfolioScoringEngine
from config.settings import DATA_DIR
from config.all_tickers import ALL_TICKERS, TICKERS_BY_CATEGORY


# Cambiar la función fetch_all_data
def fetch_all_data(tickers, days_back=1825):  # 5 años = 1825 días
    """
    Descarga 5 años de datos históricos para análisis de largo plazo
    
    Args:
        tickers: Lista de símbolos
        days_back: Días de histórico (default 1825 = 5 años)
    """
    print(f"\n📥 Descargando {days_back} días de datos históricos (5 años)...")
    print(f"   Período: {start_date.date()} hasta {end_date.date()}")
    print(f"   Total: {days_back} días")
    print(f"   Esto tomará aproximadamente 5-8 minutos...")
    print(f"   💾 Espacio estimado: ~15-20 MB por ticker")
    print()
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days_back)
    
    # Resto del código igual...
    
    for i, ticker in enumerate(tickers):
        try:
            # Datos de precios
            stock = yf.Ticker(ticker)
            hist = stock.history(start=start_date, end=end_date)
            
            if hist.empty:
                continue
            
            # Normalizar columnas a minúsculas
            hist.columns = [col.lower() for col in hist.columns]
            
            # Asegurar que existe la columna 'close'
            if 'close' not in hist.columns:
                continue
            
            # Datos fundamentales
            info = stock.info
            
            # Determinar sector
            sector = info.get('sector', 'Unknown')
            sector_map = {
                'Technology': 'Technology',
                'Semiconductors': 'Semiconductors', 
                'Healthcare': 'Healthcare',
                'Financial Services': 'Financial Services',
                'Financial': 'Financial Services',
                'Consumer Cyclical': 'Consumer Cyclical',
                'Consumer Defensive': 'Consumer Cyclical',
                'Energy': 'Energy',
                'Industrials': 'Industrials',
                'Utilities': 'Utilities',
                'Communication Services': 'Technology',
                'Real Estate': 'Financial Services'
            }
            mapped_sector = sector_map.get(sector, 'Technology')
            
            # Calcular métricas adicionales si es posible
            profit_margin = info.get('profitMargins', 0)
            if profit_margin is None:
                profit_margin = 0
            else:
                profit_margin = profit_margin * 100 if abs(profit_margin) < 1 else profit_margin
            
            roe = info.get('returnOnEquity', 0)
            if roe is None:
                roe = 0
            else:
                roe = roe * 100 if abs(roe) < 1 else roe
            
            ticker_data = {
                'ticker': ticker,
                'name': info.get('longName', ticker),
                'sector': mapped_sector,
                'pe_ratio': info.get('trailingPE', 0) or 0,
                'forward_pe': info.get('forwardPE', 0) or 0,
                'eps_ttm': info.get('trailingEps', 0) or 0,
                'eps_forward': info.get('forwardEps', 0) or 0,
                'profit_margin': profit_margin,
                'roe': roe,
                'debt_to_ebitda': (info.get('debtToEquity', 50) / 100) if info.get('debtToEquity') else 1.0,
                'dividend_yield': (info.get('dividendYield', 0) * 100) if info.get('dividendYield') else 0,
                'beta': info.get('beta', 1.0) or 1.0,
                'market_cap': info.get('marketCap', 0) or 0,
                'revenue': info.get('totalRevenue', 0) or 0
            }
            
            all_ticker_data[ticker] = (ticker_data, hist)
            
            if (i + 1) % 20 == 0:
                print(f"  Procesados {i + 1}/{len(tickers)}...")
                
        except Exception as e:
            print(f"  Error con {ticker}: {e}")
            continue
    
    print(f"✅ Datos cargados para {len(all_ticker_data)} tickers")
    return all_ticker_data


def generate_portfolio_report(df_ranked, df_portfolio):
    """Genera reporte completo de la cartera recomendada"""
    
    print("\n" + "="*80)
    print("📊 REPORTE DE SCORING - TODOS LOS TICKERS")
    print("="*80)
    
    print(f"\n{'Rank':<6} {'Ticker':<10} {'Score':<8} {'Macro':<8} {'Fund':<8} {'Tech':<8} {'Sector':<20}")
    print("-"*80)
    
    for _, row in df_ranked.head(20).iterrows():
        print(f"{row['rank']:<6} {row['ticker']:<10} {row['total_score']:<8.1f} "
              f"{row['macro_score']:<8.1f} {row['fundamental_score']:<8.1f} "
              f"{row['technical_score']:<8.1f} {row['sector']:<20}")
    
    print("\n" + "="*80)
    print("🎯 CARTERA RECOMENDADA (Generada Automáticamente)")
    print("="*80)
    
    if df_portfolio.empty:
        print("❌ No se pudo generar cartera")
        return
    
    print(f"\n{'Ticker':<10} {'Nombre':<30} {'Score':<8} {'Peso':<10} {'Sector':<20}")
    print("-"*80)
    
    for _, row in df_portfolio.iterrows():
        print(f"{row['ticker']:<10} {row.get('name', row['ticker'])[:28]:<30} "
              f"{row['total_score']:<8.1f} {row['recommended_weight']*100:<10.1f}% {row['sector']:<20}")
    
    # Guardar resultados
    output_dir = DATA_DIR / "portfolios"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    df_ranked.to_csv(output_dir / f"ranking_{timestamp}.csv", index=False)
    df_portfolio.to_csv(output_dir / f"portfolio_{timestamp}.csv", index=False)
    
    print(f"\n💾 Resultados guardados en: {output_dir}")
    print(f"   - Ranking: ranking_{timestamp}.csv")
    print(f"   - Portfolio: portfolio_{timestamp}.csv")
    
    return df_portfolio


def main():
    """Función principal"""
    print("\n" + "🚀"*30)
    print("SISTEMA AUTOMÁTICO DE GENERACIÓN DE CARTERA")
    print("Macro (20%) + Fundamental (50%) + Técnico (30%)")
    print("🚀"*30)
    
    # Usar todos los tickers disponibles
    tickers = [t for t in ALL_TICKERS if t != "BRK.B"]  # Excluir BRK.B por problemas técnicos
    
    print(f"\n📊 Analizando {len(tickers)} tickers...")
    
    # Descargar datos
    all_data = fetch_all_data(tickers, days_back=90)
    
    # Crear motor de scoring
    engine = PortfolioScoringEngine()
    
    # Generar ranking
    print("\n📈 Calculando scores...")
    df_ranked = engine.rank_tickers(all_data)
    
    # Generar cartera recomendada
    print("\n🎯 Generando cartera recomendada...")
    df_portfolio = engine.generate_recommended_portfolio(
        df_ranked, 
        max_tickers=7, 
        max_per_sector=2
    )
    
    # Generar reporte
    generate_portfolio_report(df_ranked, df_portfolio)
    
    print("\n" + "🎉"*30)
    print("SISTEMA COMPLETADO EXITOSAMENTE")
    print("🎉"*30)


if __name__ == "__main__":
    main()