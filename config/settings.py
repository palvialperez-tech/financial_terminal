"""
Configuración central del proyecto - VERSIÓN 5 AÑOS
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# ============================================
# RUTAS BASE
# ============================================
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
TEMP_DIR = BASE_DIR / "temp"

# Crear directorios
for dir_path in [DATA_DIR, LOGS_DIR, TEMP_DIR]:
    dir_path.mkdir(exist_ok=True, parents=True)

# ============================================
# CAPAS DEL DATALAKE (LOCAL - para pruebas)
# ============================================
BRONZE_PATH = DATA_DIR / "bronze"
SILVER_PATH = DATA_DIR / "silver"
GOLD_PATH = DATA_DIR / "gold"

# ============================================
# CONFIGURACIÓN DE DATABRICKS (para producción)
# ============================================
DATABRICKS_HOST = os.getenv("DATABRICKS_HOST", "")
DATABRICKS_TOKEN = os.getenv("DATABRICKS_TOKEN", "")
DATABRICKS_CLUSTER_ID = os.getenv("DATABRICKS_CLUSTER_ID", "")

# Rutas DBFS
DBFS_BRONZE = "dbfs:/mnt/financial/bronze"
DBFS_SILVER = "dbfs:/mnt/financial/silver"
DBFS_GOLD = "dbfs:/mnt/financial/gold"
DBFS_CHECKPOINTS = "dbfs:/mnt/checkpoints"

# ============================================
# CONFIGURACIÓN HISTÓRICA - 5 AÑOS
# ============================================
HISTORICAL_DAYS = 1825  # 5 años = 1825 días aprox
HISTORICAL_YEARS = 5
TRADING_DAYS_PER_YEAR = 252
TOTAL_TRADING_DAYS = HISTORICAL_YEARS * TRADING_DAYS_PER_YEAR  # 1260 días

# Indicadores de largo plazo
LONG_TERM_INDICATORS = {
    'sma_50': 50,
    'sma_200': 200,
    'sma_50w': 250,
    'sma_200w': 1000,
    'volume_annual': 252,
    'beta_3y': 756,
}

# ============================================
# OPTIMIZACIÓN PARA 5 AÑOS
# ============================================
BATCH_SIZE = 15
SLEEP_BETWEEN_BATCHES = 3
CACHE_COMPRESSION = 'snappy'

# ============================================
# TICKERS POR DEFECTO
# ============================================
DEFAULT_TICKERS = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "TSLA",
    "META", "NVDA", "JPM", "V", "UNH"
]

# Configuración MACRO
MACRO_CONFIG = {
    'fred_api_key': os.getenv('FRED_API_KEY', ''),
    'trading_economics_api_key': os.getenv('TRADING_ECONOMICS_API_KEY', ''),
    'update_frequency': 'daily',
    'indicators': [
        'GDP', 'CPIAUCSL', 'UNRATE', 'FEDFUNDS', 
        'DGS10', 'DGS2', 'NAPM', 'UMCSENT'
    ]
}

# Asignación base para cada régimen
ASSET_ALLOCATION = {
    'growth': {'stocks': 0.70, 'bonds': 0.15, 'commodities': 0.05, 'real_estate': 0.05, 'cash': 0.05},
    'stable': {'stocks': 0.60, 'bonds': 0.20, 'commodities': 0.05, 'real_estate': 0.05, 'cash': 0.10},
    'inflation': {'stocks': 0.40, 'bonds': 0.15, 'commodities': 0.25, 'real_estate': 0.10, 'cash': 0.10},
    'slowdown': {'stocks': 0.40, 'bonds': 0.30, 'commodities': 0.05, 'real_estate': 0.05, 'cash': 0.20},
    'warning': {'stocks': 0.35, 'bonds': 0.35, 'commodities': 0.05, 'real_estate': 0.05, 'cash': 0.20},
    'recession': {'stocks': 0.20, 'bonds': 0.45, 'commodities': 0.05, 'real_estate': 0.05, 'cash': 0.25},
    'neutral': {'stocks': 0.50, 'bonds': 0.25, 'commodities': 0.05, 'real_estate': 0.05, 'cash': 0.15}
}

# ============================================
# CONFIGURACIÓN DE LOGGING
# ============================================
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# ============================================
# CONFIGURACIÓN DE SPARK
# ============================================
SPARK_CONFIG = {
    "spark.sql.extensions": "io.delta.sql.DeltaSparkSessionExtension",
    "spark.sql.catalog.spark_catalog": "org.apache.spark.sql.delta.catalog.DeltaCatalog",
    "spark.sql.adaptive.enabled": "true",
    "spark.sql.adaptive.coalescePartitions.enabled": "true",
    "spark.sql.warehouse.dir": str(BASE_DIR / "spark-warehouse").replace('\\', '/'),
    "spark.local.dir": str(TEMP_DIR).replace('\\', '/')
}

# ============================================
# CONFIGURACIÓN DE STREAMING
# ============================================
STREAMING_CONFIG = {
    "max_rate_per_partition": 1000,
    "rows_per_second": 10,
    "watermark_duration": "10 seconds",
    "window_duration": "1 minute",
    "slide_duration": "30 seconds"
}

# ============================================
# CONFIGURACIÓN DE AIRFLOW
# ============================================
DAG_SCHEDULE = {
    "prices": "0 9-16 * * 1-5",
    "fundamentals": "0 6 * * 1",
    "macro": "0 5 * * 0",
    "cleanup": "0 0 * * 0"
}

# ============================================
# FLAG DE ENTORNO
# ============================================
IS_PRODUCTION = False