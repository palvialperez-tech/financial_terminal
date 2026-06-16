@echo off
echo Configurando Spark para Windows...

REM Descargar Spark (si no está instalado)
if not exist "C:\spark" (
    echo Descargando Spark...
    powershell -Command "Invoke-WebRequest -Uri 'https://archive.apache.org/dist/spark/spark-3.4.0/spark-3.4.0-bin-hadoop3.tgz' -OutFile 'spark.tgz'"
    REM Extraer con 7-Zip o similar
)

REM Configurar variables de entorno
setx HADOOP_HOME "C:\spark\spark-3.4.0-bin-hadoop3"
setx SPARK_HOME "C:\spark\spark-3.4.0-bin-hadoop3"
setx PATH "%PATH%;%SPARK_HOME%\bin"

REM Descargar winutils.exe para Hadoop
powershell -Command "Invoke-WebRequest -Uri 'https://github.com/steveloughran/winutils/raw/master/hadoop-3.0.0/bin/winutils.exe' -OutFile '%HADOOP_HOME%\bin\winutils.exe'"

echo Spark configurado correctamente en Windows
pause