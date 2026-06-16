# dev_environment.ps1
# Script para activar entorno de desarrollo en Windows

param(
    [string]$Command = "help"
)

$VENV_PATH = ".\venv\Scripts\activate"
$PROJECT_ROOT = "C:\Users\$env:USERNAME\projects\financial_terminal"

function Activate-Environment {
    Write-Host "Activando entorno virtual..." -ForegroundColor Green
    & $VENV_PATH
    
    Write-Host "Variables de entorno cargadas" -ForegroundColor Green
    $env:PYTHONPATH = $PROJECT_ROOT
    $env:DATABRICKS_HOST = "localhost"  # Para pruebas locales
}

function Start-Dashboard {
    Write-Host "Iniciando dashboard..." -ForegroundColor Cyan
    streamlit run dashboard\app.py --server.port 8501
}

function Start-API {
    Write-Host "Iniciando API..." -ForegroundColor Cyan
    uvicorn src.api.main:app --reload --port 8000
}

function Start-Airflow {
    Write-Host "Iniciando Airflow..." -ForegroundColor Cyan
    .\run_airflow_local.bat
}

function Run-Tests {
    Write-Host "Ejecutando tests..." -ForegroundColor Cyan
    pytest tests/ -v --cov=src
}

function Fetch-Data {
    param([string]$Ticker = "AAPL")
    Write-Host "Descargando datos para $Ticker..." -ForegroundColor Cyan
    python -c "from src.ingestion.local_connector_windows import LocalYFinanceConnector; c = LocalYFinanceConnector(); df = c.fetch_prices(['$Ticker'], '2024-01-01', '2024-12-01'); print(f'Descargados {len(df)} registros')"
}

switch ($Command) {
    "activate" { Activate-Environment }
    "dashboard" { Start-Dashboard }
    "api" { Start-API }
    "airflow" { Start-Airflow }
    "test" { Run-Tests }
    "fetch" { Fetch-Data -Ticker $args[0] }
    default {
        Write-Host @"
Financial Terminal - Comandos disponibles:
============================================
  .\dev_environment.ps1 activate    - Activar entorno virtual
  .\dev_environment.ps1 dashboard   - Iniciar dashboard
  .\dev_environment.ps1 api         - Iniciar API
  .\dev_environment.ps1 airflow     - Iniciar Airflow
  .\dev_environment.ps1 test        - Ejecutar tests
  .\dev_environment.ps1 fetch AAPL  - Descargar datos de AAPL
"@
    }
}