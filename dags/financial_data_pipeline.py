"""
DAG principal para pipeline de datos financieros
"""
from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.dummy import DummyOperator
import sys
import os

# Agregar path del proyecto
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.ingestion.yfinance_connector import YFinanceConnector
from src.processing.data_cleaner import DataCleaner
from src.processing.transformers import PriceTransformer
from src.storage.delta_manager import DeltaManager
from config.settings import DEFAULT_TICKERS, DATA_DIR, BRONZE_PATH, SILVER_PATH, GOLD_PATH

# Argumentos por defecto
default_args = {
    'owner': 'financial_team',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 3,
    'retry_delay': timedelta(minutes=5)
}

def extract_prices(**context):
    """Extrae datos de precios"""
    execution_date = context['execution_date']
    start_date = execution_date - timedelta(days=30)
    end_date = execution_date
    
    connector = YFinanceConnector()
    df = connector.fetch_prices(
        tickers=DEFAULT_TICKERS,
        start=start_date.date(),
        end=end_date.date()
    )
    
    if df.empty:
        raise ValueError("No se obtuvieron datos")
    
    # Guardar temporalmente
    temp_path = DATA_DIR / f"temp_prices_{execution_date.strftime('%Y%m%d')}.parquet"
    df.to_parquet(temp_path)
    
    context['ti'].xcom_push(key='prices_path', value=str(temp_path))
    return str(temp_path)

def process_prices(**context):
    """Procesa y limpia datos de precios"""
    ti = context['ti']
    prices_path = ti.xcom_pull(key='prices_path', task_ids='extract_prices')
    
    df = pd.read_parquet(prices_path)
    
    # Limpiar datos
    cleaner = DataCleaner()
    df_clean = cleaner.clean_prices(df)
    
    # Agregar transformaciones
    transformer = PriceTransformer()
    df_clean = transformer.add_returns(df_clean)
    df_clean = transformer.add_rolling_metrics(df_clean)
    
    # Guardar procesado
    processed_path = DATA_DIR / f"processed_prices_{datetime.now().strftime('%Y%m%d')}.parquet"
    df_clean.to_parquet(processed_path)
    
    context['ti'].xcom_push(key='processed_path', value=str(processed_path))
    return str(processed_path)

def load_to_silver(**context):
    """Carga datos procesados a capa silver"""
    ti = context['ti']
    processed_path = ti.xcom_pull(key='processed_path', task_ids='process_prices')
    
    df = pd.read_parquet(processed_path)
    
    manager = DeltaManager(DATA_DIR)
    manager.write_silver(df, "prices")
    
    return "Carga completada"

def extract_fundamentals(**context):
    """Extrae datos fundamentales"""
    connector = YFinanceConnector()
    df = connector.fetch_fundamentals(tickers=DEFAULT_TICKERS)
    
    if df.empty:
        raise ValueError("No se obtuvieron datos fundamentales")
    
    # Limpiar
    cleaner = DataCleaner()
    df_clean = cleaner.clean_fundamentals(df)
    
    # Guardar
    manager = DeltaManager(DATA_DIR)
    manager.write_silver(df_clean, "fundamentals")
    
    return "Fundamentales extraídos"

# Definir DAG
dag = DAG(
    'financial_data_pipeline',
    default_args=default_args,
    description='Pipeline de datos financieros',
    schedule_interval='0 18 * * 1-5',  # Lunes a viernes a las 6 PM
    catchup=False,
    tags=['finance', 'etl']
)

# Tareas
start = DummyOperator(task_id='start', dag=dag)

extract_prices_task = PythonOperator(
    task_id='extract_prices',
    python_callable=extract_prices,
    provide_context=True,
    dag=dag
)

process_prices_task = PythonOperator(
    task_id='process_prices',
    python_callable=process_prices,
    provide_context=True,
    dag=dag
)

load_prices_task = PythonOperator(
    task_id='load_prices_to_silver',
    python_callable=load_to_silver,
    provide_context=True,
    dag=dag
)

extract_fundamentals_task = PythonOperator(
    task_id='extract_fundamentals',
    python_callable=extract_fundamentals,
    provide_context=True,
    dag=dag
)

end = DummyOperator(task_id='end', dag=dag)

# Dependencias
start >> [extract_prices_task, extract_fundamentals_task]
extract_prices_task >> process_prices_task >> load_prices_task >> end
extract_fundamentals_task >> end