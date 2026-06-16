@echo off
echo ========================================
echo Financial Terminal - Windows Setup
echo ========================================

REM Crear estructura de carpetas
echo Creando estructura de carpetas...
mkdir src\ingestion 2>nul
mkdir src\processing 2>nul
mkdir src\analytics 2>nul
mkdir src\storage 2>nul
mkdir src\api 2>nul
mkdir src\api\routes 2>nul
mkdir src\api\models 2>nul
mkdir src\utils 2>nul
mkdir config 2>nul
mkdir dags 2>nul
mkdir notebooks 2>nul
mkdir tests 2>nul
mkdir scripts 2>nul
mkdir jobs\spark 2>nul
mkdir jobs\python 2>nul
mkdir dashboard\pages 2>nul
mkdir dashboard\components 2>nul
mkdir dashboard\assets 2>nul
mkdir data\raw 2>nul
mkdir data\processed 2>nul
mkdir data\gold 2>nul
mkdir logs 2>nul
mkdir temp 2>nul

echo Estructura de carpetas creada exitosamente.

REM Crear entorno virtual
echo Creando entorno virtual...
python -m venv venv

REM Activar entorno virtual e instalar dependencias
echo Instalando dependencias...
call venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt

echo ========================================
echo Setup completado!
echo ========================================
echo Para activar el entorno virtual:
echo   venv\Scripts\activate
echo.
echo Para ejecutar el dashboard:
echo   streamlit run dashboard\app.py
echo.
echo Para ejecutar pruebas:
echo   pytest tests/
echo ========================================
pause