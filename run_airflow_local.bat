@echo off
echo Iniciando Airflow en Windows...

REM Configurar variables de entorno
set AIRFLOW_HOME=%CD%\airflow_home
set AIRFLOW__CORE__EXECUTOR=LocalExecutor
set AIRFLOW__CORE__SQL_ALCHEMY_CONN=sqlite:///%AIRFLOW_HOME%/airflow.db

REM Crear directorio de Airflow
if not exist %AIRFLOW_HOME% mkdir %AIRFLOW_HOME%

REM Activar entorno virtual
call venv\Scripts\activate.bat

REM Inicializar base de datos de Airflow (solo primera vez)
if not exist %AIRFLOW_HOME%\airflow.db (
    echo Inicializando base de datos de Airflow...
    airflow db init
    airflow users create ^
        --username admin ^
        --password admin ^
        --firstname Admin ^
        --lastname User ^
        --role Admin ^
        --email admin@example.com
)

REM Copiar DAGs al directorio de Airflow
xcopy /E /I dags %AIRFLOW_HOME%\dags

REM Iniciar scheduler y webserver en ventanas separadas
start "Airflow Scheduler" cmd /k "airflow scheduler"
start "Airflow Webserver" cmd /k "airflow webserver --port 8080"

echo ========================================
echo Airflow iniciado!
echo ========================================
echo Webserver: http://localhost:8080
echo Usuario: admin
echo Password: admin
echo ========================================
pause