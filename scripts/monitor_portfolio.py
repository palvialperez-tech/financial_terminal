"""
Monitor automático de cartera en tiempo real
Actualiza precios, calcula rendimientos y genera alertas
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import yfinance as yf
from datetime import datetime
import time
from pathlib import Path


class PortfolioMonitor:
    """Monitor en tiempo real de la cartera"""
    
    def __init__(self, portfolio_path: Path = None):
        self.data_dir = Path(__file__).parent.parent / "data" / "portfolios"
        
        # Cargar la cartera más reciente
        if portfolio_path is None:
            portfolio_path = self._get_latest_portfolio()
        
        self.portfolio = pd.read_csv(portfolio_path)
        
        # Inicializar variables
        self.total_value = 0.0
        self.total_return = 0.0
        self.base_investment = 10000.0
        
        # Inicializar columnas
        self.portfolio['current_price'] = 0.0
        self.portfolio['daily_return'] = 0.0
        self.portfolio['total_return'] = 0.0
        self.portfolio['current_value'] = 0.0
        self.portfolio['entry_price'] = 0.0
        self.portfolio['shares'] = 0.0
        
        print("📥 Obteniendo precios iniciales...")
        self._update_all_prices()
        
        # Calcular asignación basada en precios actuales
        self._calculate_initial_allocation()
        
        print(f"\n📊 Portfolio Monitor Inicializado")
        print(f"   Base: ${self.base_investment:,.2f}")
        print(f"   Tickers: {len(self.portfolio)}")
    
    def _get_latest_portfolio(self) -> Path:
        """Obtiene el archivo de portfolio más reciente"""
        portfolio_files = list(self.data_dir.glob("portfolio_*.csv"))
        if not portfolio_files:
            raise FileNotFoundError("No se encontró archivo de portfolio")
        return max(portfolio_files, key=lambda x: x.stat().st_mtime)
    
    def _update_all_prices(self):
        """Actualiza todos los precios"""
        for idx, row in self.portfolio.iterrows():
            ticker = row['ticker']
            try:
                stock = yf.Ticker(ticker)
                info = stock.info
                current_price = info.get('regularMarketPrice', info.get('currentPrice', 0))
                
                if current_price == 0 or current_price is None:
                    hist = stock.history(period="2d")
                    if not hist.empty:
                        current_price = hist['Close'].iloc[-1]
                
                if current_price and current_price > 0:
                    self.portfolio.loc[idx, 'current_price'] = float(current_price)
                else:
                    print(f"   ⚠️ No se pudo obtener precio para {ticker}")
                    self.portfolio.loc[idx, 'current_price'] = 100.0  # Valor por defecto
                    
            except Exception as e:
                print(f"   ⚠️ Error con {ticker}: {e}")
                self.portfolio.loc[idx, 'current_price'] = 100.0
    
    def _calculate_initial_allocation(self):
        """Calcula la asignación inicial basada en precios actuales"""
        # Verificar que tenemos precios válidos
        valid_prices = self.portfolio['current_price'] > 0
        if not valid_prices.any():
            print("❌ No hay precios válidos para calcular asignación")
            return
        
        # Calcular valor de cada posición basado en el peso
        self.portfolio['initial_value'] = self.base_investment * self.portfolio['recommended_weight']
        
        # Calcular número de acciones (usando precios actuales)
        self.portfolio['shares'] = self.portfolio['initial_value'] / self.portfolio['current_price']
        
        # Usar precio actual como precio de entrada
        self.portfolio['entry_price'] = self.portfolio['current_price']
        
        # Calcular valor actual
        self.portfolio['current_value'] = self.portfolio['shares'] * self.portfolio['current_price']
        
        # Calcular valor total
        self.total_value = self.portfolio['current_value'].sum()
        self.total_return = ((self.total_value - self.base_investment) / self.base_investment) * 100
    
    def update_prices(self):
        """Actualiza precios en tiempo real"""
        print(f"\n🔄 Actualizando precios... {datetime.now().strftime('%H:%M:%S')}")
        
        for idx, row in self.portfolio.iterrows():
            ticker = row['ticker']
            try:
                stock = yf.Ticker(ticker)
                info = stock.info
                current_price = info.get('regularMarketPrice', info.get('currentPrice', 0))
                
                if current_price == 0 or current_price is None:
                    hist = stock.history(period="2d")
                    if not hist.empty:
                        current_price = hist['Close'].iloc[-1]
                
                if current_price and current_price > 0:
                    current_price = float(current_price)
                    old_price = row['current_price']
                    entry_price = row['entry_price']
                    
                    self.portfolio.loc[idx, 'current_price'] = current_price
                    
                    # Calcular retornos
                    if entry_price > 0:
                        self.portfolio.loc[idx, 'total_return'] = ((current_price - entry_price) / entry_price) * 100
                    
                    if old_price > 0:
                        self.portfolio.loc[idx, 'daily_return'] = ((current_price - old_price) / old_price) * 100
                    
                    # Recalcular valor actual
                    shares = row['shares']
                    self.portfolio.loc[idx, 'current_value'] = shares * current_price
                    
                else:
                    print(f"   ⚠️ No se pudo obtener precio para {ticker}")
                    
            except Exception as e:
                print(f"   ⚠️ Error con {ticker}: {e}")
        
        # Calcular valor total del portfolio
        self.total_value = self.portfolio['current_value'].sum()
        if self.base_investment > 0:
            self.total_return = ((self.total_value - self.base_investment) / self.base_investment) * 100
        else:
            self.total_return = 0
        
        # Guardar snapshot
        self._save_snapshot()
    
    def _save_snapshot(self):
        """Guarda un snapshot del estado actual"""
        snapshot_dir = self.data_dir / "snapshots"
        snapshot_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        snapshot_data = []
        for _, row in self.portfolio.iterrows():
            snapshot_data.append({
                'ticker': row['ticker'],
                'current_price': row['current_price'],
                'daily_return': row['daily_return'],
                'total_return': row['total_return'],
                'current_value': row['current_value'],
                'shares': row['shares'],
                'entry_price': row['entry_price']
            })
        
        snapshot = pd.DataFrame(snapshot_data)
        snapshot['timestamp'] = timestamp
        snapshot['total_value'] = self.total_value
        snapshot['total_return'] = self.total_return
        
        snapshot_path = snapshot_dir / f"snapshot_{timestamp}.csv"
        snapshot.to_csv(snapshot_path, index=False)
        print(f"   💾 Snapshot guardado: {snapshot_path.name}")
    
    def check_alerts(self) -> list:
        """Verifica alertas basadas en umbrales"""
        alerts = []
        
        # Alerta 1: Cambio de precio > 3%
        for _, row in self.portfolio.iterrows():
            daily_return = row['daily_return']
            if daily_return != 0 and abs(daily_return) > 3:
                direction = "📈 SUBIDA" if daily_return > 0 else "📉 BAJADA"
                alerts.append({
                    'type': 'price_movement',
                    'ticker': row['ticker'],
                    'message': f"{direction} del {daily_return:.1f}% en {row['ticker']}",
                    'severity': 'high' if abs(daily_return) > 5 else 'medium'
                })
        
        # Alerta 2: Portfolio retorno fuera de rango
        if hasattr(self, 'total_return') and abs(self.total_return) > 10 and self.total_return != 0:
            direction = "positivo" if self.total_return > 0 else "negativo"
            alerts.append({
                'type': 'portfolio_movement',
                'message': f"Portfolio con retorno {direction} del {self.total_return:.1f}%",
                'severity': 'high'
            })
        
        # Alerta 3: Volumen anormal (solo si hay datos)
        for _, row in self.portfolio.iterrows():
            ticker = row['ticker']
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(period="5d")
                if len(hist) >= 5:
                    avg_volume = hist['Volume'].mean()
                    current_volume = hist['Volume'].iloc[-1]
                    if current_volume > avg_volume * 2 and avg_volume > 0:
                        alerts.append({
                            'type': 'volume_spike',
                            'ticker': ticker,
                            'message': f"Volumen anormal en {ticker}: {current_volume/avg_volume:.1f}x promedio",
                            'severity': 'medium'
                        })
            except:
                pass
        
        return alerts
    
    def display_summary(self):
        """Muestra resumen del portfolio"""
        print("\n" + "="*80)
        print(f"📊 RESUMEN DEL PORTFOLIO - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*80)
        
        # Mostrar valores totales
        if self.total_value > 0:
            print(f"\n💰 Valor Total: ${self.total_value:,.2f}")
            print(f"📈 Retorno Total: {self.total_return:+.2f}%")
            print(f"💵 Ganancia/Pérdida: ${self.total_value - self.base_investment:+,.2f}")
        else:
            print("\n⚠️ Calculando valores...")
        
        # Mostrar tabla de posiciones
        print(f"\n{'Ticker':<10} {'Precio':<12} {'Entry':<12} {'Retorno':<10} {'Valor':<15} {'Peso':<10}")
        print("-"*75)
        
        for _, row in self.portfolio.iterrows():
            if row['current_price'] > 0:
                retorno = row['total_return']
                retorno_str = f"{retorno:+.1f}%" if retorno != 0 else "+0.0%"
                print(f"{row['ticker']:<10} ${row['current_price']:<11.2f} "
                      f"${row['entry_price']:<11.2f} "
                      f"{retorno_str:<10} "
                      f"${row['current_value']:<14.2f} "
                      f"{row['recommended_weight']*100:<10.1f}%")
            else:
                print(f"{row['ticker']:<10} {'N/A':<12} {'N/A':<12} {'N/A':<10} {'N/A':<15} {row['recommended_weight']*100:<10.1f}%")
        
        # Mostrar alertas
        alerts = self.check_alerts()
        if alerts:
            print("\n⚠️ ALERTAS ACTIVAS:")
            for alert in alerts:
                severity_icon = "🔴" if alert['severity'] == 'high' else "🟡"
                print(f"   {severity_icon} {alert['message']}")
        else:
            print("\n✅ No hay alertas activas")
    
    def run(self, interval_seconds=60, iterations=5):
        """Ejecuta el monitoreo continuo"""
        print(f"\n🚀 Iniciando monitoreo continuo (cada {interval_seconds}s)")
        print(f"   Duración: {iterations} iteraciones\n")
        
        for i in range(iterations):
            self.update_prices()
            self.display_summary()
            
            if i < iterations - 1:
                print(f"\n⏳ Esperando {interval_seconds} segundos...")
                time.sleep(interval_seconds)
        
        print("\n✅ Monitoreo completado")


def main():
    """Función principal"""
    print("\n" + "🔍"*30)
    print("SISTEMA DE MONITOREO AUTOMÁTICO DE CARTERA")
    print("🔍"*30)
    
    try:
        monitor = PortfolioMonitor()
        
        # Mostrar resumen inicial
        monitor.display_summary()
        
        # Preguntar si quiere monitoreo continuo
        print("\n" + "-"*50)
        response = input("¿Iniciar monitoreo continuo? (s/n): ").lower()
        
        if response == 's':
            try:
                interval_input = input("Intervalo entre actualizaciones (segundos, default 60): ")
                interval = int(interval_input) if interval_input else 60
                
                iterations_input = input("Número de actualizaciones (default 10): ")
                iterations = int(iterations_input) if iterations_input else 10
                
                monitor.run(interval_seconds=interval, iterations=iterations)
            except KeyboardInterrupt:
                print("\n\n⏹️ Monitoreo detenido por el usuario")
            except ValueError:
                print("❌ Valor inválido, usando valores por defecto")
                monitor.run(interval_seconds=60, iterations=10)
        
        print("\n📁 Snapshots guardados en: data/portfolios/snapshots/")
        
    except FileNotFoundError as e:
        print(f"❌ Error: {e}")
        print("   Ejecuta primero: python scripts/generate_portfolio.py")
    except Exception as e:
        print(f"❌ Error inesperado: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()