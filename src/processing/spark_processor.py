"""
Procesamiento de datos con Spark
"""
from pyspark.sql import DataFrame
from pyspark.sql.functions import *
from pyspark.sql.window import Window
from typing import List, Dict, Optional
from datetime import datetime
from config.spark_config import create_spark_session
from config.logging_config import get_logger

logger = get_logger(__name__)

class SparkProcessor:
    """Clase para procesamiento distribuido con Spark"""
    
    def __init__(self, spark=None):
        self.spark = spark or create_spark_session()
        self.spark.sparkContext.setLogLevel("WARN")
    
    def process_prices_batch(self, df: DataFrame, bronze_path: str, silver_path: str):
        """
        Procesa lote de precios: limpieza, deduplicación y escritura
        
        Args:
            df: DataFrame con datos de precios
            bronze_path: Ruta de la capa bronze
            silver_path: Ruta de la capa silver
        """
        logger.info("Starting price batch processing")
        
        # 1. Escribir a bronze (raw)
        df.write \
            .format("delta") \
            .mode("append") \
            .partitionBy("ticker", "source") \
            .save(bronze_path)
        
        # 2. Limpieza y transformación para silver
        silver_df = df \
            .dropDuplicates(["ticker", "timestamp"]) \
            .filter(col("close") > 0) \
            .filter(col("volume") >= 0) \
            .withColumn("date", to_date(col("timestamp"))) \
            .withColumn("year", year(col("timestamp"))) \
            .withColumn("month", month(col("timestamp"))) \
            .withColumn("week", weekofyear(col("timestamp"))) \
            .withColumn("returns", (col("close") - lag("close", 1).over(
                Window.partitionBy("ticker").orderBy("timestamp")
            )) / lag("close", 1).over(Window.partitionBy("ticker").orderBy("timestamp")))
        
        # 3. Escribir a silver (cleaned)
        silver_df.write \
            .format("delta") \
            .mode("append") \
            .partitionBy("ticker", "year", "month") \
            .save(silver_path)
        
        logger.info(f"Processed {df.count()} records to bronze and silver")
        
        return silver_df
    
    def create_aggregated_views(self, silver_path: str, gold_path: str):
        """
        Crea vistas agregadas en la capa gold
        
        Args:
            silver_path: Ruta de datos limpios
            gold_path: Ruta de datos agregados
        """
        # Cargar datos silver
        prices_df = self.spark.read.format("delta").load(silver_path)
        
        # 1. Agregación diaria
        daily_agg = prices_df.groupBy("ticker", "date") \
            .agg(
                first("open").alias("open"),
                max("high").alias("high"),
                min("low").alias("low"),
                last("close").alias("close"),
                sum("volume").alias("volume"),
                avg("returns").alias("avg_daily_return"),
                count("timestamp").alias("records_count")
            )
        
        daily_agg.write \
            .format("delta") \
            .mode("overwrite") \
            .partitionBy("ticker") \
            .save(f"{gold_path}/daily_metrics")
        
        # 2. Agregación semanal
        weekly_agg = prices_df.groupBy("ticker", "year", "week") \
            .agg(
                first("open").alias("open"),
                max("high").alias("high"),
                min("low").alias("low"),
                last("close").alias("close"),
                sum("volume").alias("volume"),
                avg("returns").alias("avg_weekly_return"),
                stddev("returns").alias("volatility")
            )
        
        weekly_agg.write \
            .format("delta") \
            .mode("overwrite") \
            .save(f"{gold_path}/weekly_metrics")
        
        # 3. Registrar tablas en metastore
        self.spark.sql(f"CREATE DATABASE IF NOT EXISTS financial")
        
        daily_agg.write \
            .format("delta") \
            .mode("overwrite") \
            .saveAsTable("financial.daily_prices")
        
        logger.info("Aggregated views created successfully")
    
    def merge_incremental_data(self, df: DataFrame, target_path: str, merge_keys: List[str]):
        """
        Merge incremental de datos usando Delta Lake
        
        Args:
            df: DataFrame con nuevos datos
            target_path: Ruta de la tabla Delta
            merge_keys: Columnas para la condición de merge
        """
        target_table = self.spark.read.format("delta").load(target_path)
        
        # Condición de merge
        condition = " AND ".join([f"target.{key} = source.{key}" for key in merge_keys])
        
        # Realizar merge
        from delta.tables import DeltaTable
        
        delta_table = DeltaTable.forPath(self.spark, target_path)
        
        delta_table.alias("target") \
            .merge(df.alias("source"), condition) \
            .whenMatchedUpdateAll() \
            .whenNotMatchedInsertAll() \
            .execute()
        
        logger.info(f"Merge completed for {target_path}")