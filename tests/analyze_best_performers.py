"""
Análisis de los 7 mejores tickers por categoría
Basado en datos de rendimiento, fundamentales y técnicos
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path

def analyze_best_performers():
    """Analiza y ranking los mejores 7 tickers por categoría"""
    
    print("\n" + "="*80)
    print("📊 ANÁLISIS DE LOS 7 MEJORES TICKERS POR CATEGORÍA")
    print("="*80)
    
    # Importar datos
    from src.storage.delta_manager import DeltaManager
    from src.ingestion.batch_connector import BatchYFinanceConnector
    from src.analytics.technical_indicators import TechnicalIndicators
    from src.analytics.fundamental_metrics import FundamentalMetrics
    from config.settings import DATA_DIR
    from config.all_tickers import TICKERS_BY_CATEGORY
    
    # Cargar datos de precios
    manager = DeltaManager(DATA_DIR)
    prices_path = DATA_DIR / "silver" / "prices_all" / "prices_all.parquet"
    
    if not prices_path.exists():
        print("❌ No se encontraron datos. Ejecuta primero test_all_180_tickers.py")
        return
    
    print("\n📥 Cargando datos...")
    df_prices = pd.read_parquet(prices_path)
    df_prices['date'] = pd.to_datetime(df_prices['date'])
    
    print(f"✅ Datos cargados: {len(df_prices)} registros")
    print(f"   Tickers: {df_prices['ticker'].nunique()}")
    print(f"   Período: {df_prices['date'].min().date()} → {df_prices['date'].max().date()}")
    
    # Descargar datos fundamentales actualizados
    print("\n📊 Descargando datos fundamentales...")
    connector = BatchYFinanceConnector()
    
    # Obtener todos los tickers únicos
    all_tickers = df_prices['ticker'].unique().tolist()
    
    fundamentals_list = []
    for ticker in all_tickers:
        try:
            connector.name = "yfinance"
            stock = yf.Ticker(ticker)
            info = stock.info
            
            fundamental = {
                'ticker': ticker,
                'pe_ratio': info.get('trailingPE', 0),
                'eps': info.get('trailingEps', 0),
                'revenue': info.get('totalRevenue', 0),
                'market_cap': info.get('marketCap', 0),
                'profit_margin': info.get('profitMargins', 0),
                'sector': info.get('sector', 'Unknown'),
                'industry': info.get('industry', 'Unknown'),
                'dividend_yield': info.get('dividendYield', 0),
                'beta': info.get('beta', 1)
            }
            fundamentals_list.append(fundamental)
        except:
            continue
    
    df_fundamentals = pd.DataFrame(fundamentals_list)
    print(f"✅ Fundamentales cargados: {len(df_fundamentals)} empresas")
    
    # Calcular rendimientos por ticker
    print("\n📈 Calculando métricas de rendimiento...")
    
    results = {}
    
    for category, tickers in TICKERS_BY_CATEGORY.items():
        category_name = category.replace('_', ' ').title()
        print(f"\n🔍 Analizando {category_name}...")
        
        # Filtrar datos de esta categoría
        available_tickers = [t for t in tickers if t in df_prices['ticker'].unique()]
        
        if not available_tickers:
            print(f"   ⚠️ No hay datos disponibles para esta categoría")
            continue
        
        category_results = []
        
        for ticker in available_tickers:
            # Datos de precios
            ticker_data = df_prices[df_prices['ticker'] == ticker].sort_values('date')
            
            if len(ticker_data) < 10:
                continue
            
            # Calcular métricas
            current_price = ticker_data['close'].iloc[-1]
            price_30d_ago = ticker_data['close'].iloc[-30] if len(ticker_data) >= 30 else ticker_data['close'].iloc[0]
            price_60d_ago = ticker_data['close'].iloc[0]
            
            # Rendimientos
            return_30d = ((current_price - price_30d_ago) / price_30d_ago) * 100 if price_30d_ago > 0 else 0
            return_60d = ((current_price - price_60d_ago) / price_60d_ago) * 100 if price_60d_ago > 0 else 0
            
            # Volatilidad
            daily_returns = ticker_data['close'].pct_change().dropna()
            volatility = daily_returns.std() * (252 ** 0.5) * 100  # Anualizada
            
            # Sharpe ratio (asumiendo tasa libre de riesgo 3%)
            risk_free_rate = 0.03
            excess_returns = daily_returns.mean() * 252 - risk_free_rate
            sharpe = excess_returns / (volatility/100) if volatility > 0 else 0
            
            # Datos fundamentales
            fund_data = df_fundamentals[df_fundamentals['ticker'] == ticker]
            if not fund_data.empty:
                fund = fund_data.iloc[0]
                pe_ratio = fund.get('pe_ratio', 0)
                eps = fund.get('eps', 0)
                market_cap = fund.get('market_cap', 0)
                profit_margin = fund.get('profit_margin', 0) * 100
                dividend_yield = fund.get('dividend_yield', 0) * 100
            else:
                pe_ratio = eps = market_cap = profit_margin = dividend_yield = 0
            
            # Score compuesto (0-100)
            score = 0
            
            # Rendimiento (40% del score)
            if return_30d > 0:
                score += min(return_30d / 20, 20)  # hasta 20 puntos por rendimiento positivo
            else:
                score += max(return_30d / 10, -10)
            
            # Volatilidad (20% del score - menor es mejor)
            if volatility < 20:
                score += 15
            elif volatility < 30:
                score += 10
            elif volatility < 40:
                score += 5
            
            # Sharpe ratio (20% del score)
            if sharpe > 2:
                score += 15
            elif sharpe > 1:
                score += 10
            elif sharpe > 0.5:
                score += 5
            
            # Fundamentales (20% del score)
            if profit_margin > 20:
                score += 10
            elif profit_margin > 10:
                score += 5
            
            if pe_ratio > 0 and pe_ratio < 25:
                score += 10
            elif pe_ratio < 35:
                score += 5
            
            category_results.append({
                'ticker': ticker,
                'price': current_price,
                'return_30d': return_30d,
                'return_60d': return_60d,
                'volatility': volatility,
                'sharpe_ratio': sharpe,
                'pe_ratio': pe_ratio,
                'eps': eps,
                'market_cap_b': market_cap / 1e9 if market_cap else 0,
                'profit_margin': profit_margin,
                'dividend_yield': dividend_yield,
                'score': score
            })
        
        # Ordenar por score y tomar top 7
        category_results.sort(key=lambda x: x['score'], reverse=True)
        results[category] = category_results[:7]
    
    # ============================================
    # MOSTRAR RESULTADOS
    # ============================================
    print("\n" + "="*80)
    print("🏆 TOP 7 MEJORES TICKERS POR CATEGORÍA")
    print("="*80)
    
    all_top_picks = []
    
    for category, top_tickers in results.items():
        category_name = category.replace('_', ' ').title()
        
        print(f"\n{'─'*80}")
        print(f"📌 {category_name}")
        print(f"{'─'*80}")
        print(f"{'Rank':<4} {'Ticker':<8} {'Precio':<10} {'30d %':<8} {'60d %':<8} {'Vol%':<8} {'Sharpe':<8} {'P/E':<8} {'Score':<6}")
        print(f"{'─'*80}")
        
        for i, ticker_data in enumerate(top_tickers, 1):
            # Indicadores visuales de rendimiento
            up_down_30 = "🟢" if ticker_data['return_30d'] > 0 else "🔴"
            up_down_60 = "🟢" if ticker_data['return_60d'] > 0 else "🔴"
            
            print(f"{i:<4} {ticker_data['ticker']:<8} ${ticker_data['price']:<9.2f} "
                  f"{up_down_30}{ticker_data['return_30d']:<7.1f} "
                  f"{up_down_60}{ticker_data['return_60d']:<7.1f} "
                  f"{ticker_data['volatility']:<8.1f} "
                  f"{ticker_data['sharpe_ratio']:<8.2f} "
                  f"{ticker_data['pe_ratio']:<8.1f} "
                  f"{ticker_data['score']:<6.0f}")
        
        # Guardar top picks para resumen final
        all_top_picks.extend([(category_name, t['ticker'], t['score']) for t in top_tickers])
    
    # ============================================
    # RESUMEN FINAL - MEJORES DE TODOS
    # ============================================
    print("\n" + "="*80)
    print("🏆 TOP 10 GLOBAL - MEJORES TICKERS DE TODAS LAS CATEGORÍAS")
    print("="*80)
    
    all_top_picks.sort(key=lambda x: x[2], reverse=True)
    
    print(f"\n{'Rank':<4} {'Categoría':<30} {'Ticker':<8} {'Score':<6}")
    print(f"{'─'*50}")
    
    for i, (category, ticker, score) in enumerate(all_top_picks[:10], 1):
        print(f"{i:<4} {category:<30} {ticker:<8} {score:<6.0f}")
    
    # ============================================
    # RECOMENDACIONES POR ESTRATEGIA
    # ============================================
    print("\n" + "="*80)
    print("💡 RECOMENDACIONES POR ESTRATEGIA DE INVERSIÓN")
    print("="*80)
    
    # Crecimiento (Growth)
    print("\n🚀 CRECIMIENTO (Alto rendimiento reciente):")
    growth_stocks = []
    for category, top_tickers in results.items():
        for t in top_tickers:
            if t['return_30d'] > 10 and t['return_60d'] > 15:
                growth_stocks.append((t['ticker'], t['return_30d'], t['return_60d'], category))
    
    growth_stocks.sort(key=lambda x: x[1], reverse=True)
    for ticker, ret30, ret60, cat in growth_stocks[:7]:
        print(f"   • {ticker} ({cat}): +{ret30:.1f}% (30d) / +{ret60:.1f}% (60d)")
    
    # Valor (Value)
    print("\n💎 VALOR (P/E bajo, buena rentabilidad):")
    value_stocks = []
    for category, top_tickers in results.items():
        for t in top_tickers:
            if 5 < t['pe_ratio'] < 20 and t['profit_margin'] > 10:
                value_stocks.append((t['ticker'], t['pe_ratio'], t['profit_margin'], category))
    
    value_stocks.sort(key=lambda x: x[1])
    for ticker, pe, margin, cat in value_stocks[:7]:
        print(f"   • {ticker} ({cat}): P/E = {pe:.1f}, Margen = {margin:.1f}%")
    
    # Dividendos (Dividend)
    print("\n💰 DIVIDENDOS (Alto rendimiento por dividendo):")
    div_stocks = []
    for category, top_tickers in results.items():
        for t in top_tickers:
            if t['dividend_yield'] > 2:
                div_stocks.append((t['ticker'], t['dividend_yield'], t['profit_margin'], category))
    
    div_stocks.sort(key=lambda x: x[1], reverse=True)
    for ticker, div, margin, cat in div_stocks[:7]:
        print(f"   • {ticker} ({cat}): {div:.2f}% dividend yield")
    
    # Baja volatilidad (Low volatility)
    print("\n🛡️ BAJA VOLATILIDAD (Menor riesgo):")
    low_vol_stocks = []
    for category, top_tickers in results.items():
        for t in top_tickers:
            if t['volatility'] < 25:
                low_vol_stocks.append((t['ticker'], t['volatility'], t['return_30d'], category))
    
    low_vol_stocks.sort(key=lambda x: x[1])
    for ticker, vol, ret, cat in low_vol_stocks[:7]:
        print(f"   • {ticker} ({cat}): Vol = {vol:.1f}%, Ret = {ret:.1f}%")
    
    # ============================================
    # EXPORTAR RESULTADOS
    # ============================================
    print("\n" + "="*80)
    print("💾 EXPORTANDO RESULTADOS...")
    print("="*80)
    
    # Crear DataFrame con todos los resultados
    all_results = []
    for category, top_tickers in results.items():
        for t in top_tickers:
            t['category'] = category.replace('_', ' ').title()
            all_results.append(t)
    
    df_results = pd.DataFrame(all_results)
    
    # Guardar a CSV
    output_path = DATA_DIR / "analysis_results" / "top_performers.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df_results.to_csv(output_path, index=False)
    print(f"✅ Resultados guardados en: {output_path}")
    
    # Guardar recomendaciones por estrategia
    recommendations = {
        'growth': growth_stocks[:7],
        'value': value_stocks[:7],
        'dividend': div_stocks[:7],
        'low_volatility': low_vol_stocks[:7]
    }
    
    import json
    rec_path = DATA_DIR / "analysis_results" / "recommendations.json"
    with open(rec_path, 'w') as f:
        json.dump(recommendations, f, indent=2)
    print(f"✅ Recomendaciones guardadas en: {rec_path}")
    
    print("\n" + "🎉"*30)
    print("ANÁLISIS COMPLETADO EXITOSAMENTE")
    print("🎉"*30)
    
    return df_results

if __name__ == "__main__":
    import yfinance as yf  # Asegurar import
    analyze_best_performers()