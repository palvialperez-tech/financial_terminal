"""
Configuración de Spark Session
"""
import os
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql.types import *
from config.settings import SPARK_CONFIG, DATABRICKS_HOST, DATABRICKS_TOKEN, IS_PRODUCTION, BASE_DIR, TEMP_DIR

def create_spark_session(app_name="FinancialTerminal"):
    """
    Crea una sesión de Spark (funciona en Windows y Databricks)
    """
    builder = SparkSession.builder.appName(app_name)
    
    if not IS_PRODUCTION:
        # Modo local (Windows)
        builder = builder.master("local[*]")
    
    # Aplicar configuraciones
    for key, value in SPARK_CONFIG.items():
        builder = builder.config(key, value)
    
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    
    return spark

# ============================================
# ESQUEMAS DE DATOS
# ============================================

PRICE_SCHEMA = StructType([
    StructField("ticker", StringType(), True),
    StructField("date", DateType(), True),
    StructField("open", DoubleType(), True),
    StructField("high", DoubleType(), True),
    StructField("low", DoubleType(), True),
    StructField("close", DoubleType(), True),
    StructField("volume", LongType(), True),
    StructField("source", StringType(), True),
    StructField("ingestion_time", TimestampType(), True)
])

FUNDAMENTAL_SCHEMA = StructType([
    StructField("ticker", StringType(), True),
    StructField("report_date", DateType(), True),
    StructField("eps", DoubleType(), True),
    StructField("revenue", DoubleType(), True),
    StructField("net_income", DoubleType(), True),
    StructField("market_cap", DoubleType(), True),
    StructField("pe_ratio", DoubleType(), True),
    StructField("sector", StringType(), True),
    StructField("source", StringType(), True),
    StructField("ingestion_time", TimestampType(), True)
])

MACRO_SCHEMA = StructType([
    StructField("country", StringType(), True),
    StructField("indicator", StringType(), True),
    StructField("value", DoubleType(), True),
    StructField("date", DateType(), True),
    StructField("source", StringType(), True),
    StructField("ingestion_time", TimestampType(), True)
])