2. Instalar dependencias
bash
pip install -r requirements.txt
3. Descargar datos de 5 años
bash
python scripts/fetch_5years_data.py
4. Enriquecer con nombres de empresas
bash
python scripts/enrich_stock_names.py
5. Ejecutar los dashboards
📈 Dashboard de Acciones (Long Term)
bash
streamlit run dashboard/long_term_dashboard.py
Abre: http://localhost:8501

🌍 Dashboard Macroeconómico
bash
streamlit run dashboard/macro_dashboard.py
Abre: http://localhost:8502

📊 Dashboards Disponibles
📈 1. Long Term Dashboard
El dashboard principal para análisis de acciones individuales.

Vista	Función
📈 Análisis Individual	Gráfico de 5 años, indicadores, score detallado
🔥 Oportunidades de Compra	Acciones de calidad en corrección
📊 Scoring General	Ranking completo de todas las acciones
🌍 2. Macro Dashboard
Visión del entorno económico y su impacto en acciones.

Sección	Función
Régimen Actual	Crecimiento, Estable, Inflación, Recesión
Sectores Favorecidos	Qué sectores están en tendencia
Impacto en Acciones	Cómo se ajustan los scores por sector
Recomendación	Acciones destacadas por sector
🧠 ¿Cómo funciona el Scoring?
text
SCORE TOTAL = (MACRO × 0.20) + (FUNDAMENTAL × 0.50) + (TÉCNICO × 0.30)
🟢 COMPRAR (Score ≥ 60)
Momento óptimo para entrada

Fundamentales sólidos + tendencia alcista

🟡 MANTENER (Score 40-59)
Fundamentales buenos pero precio no ideal

Esperar mejor momento de entrada

🔴 EVITAR (Score < 40)
Mal momento o fundamentales débiles

Buscar mejores alternativas

🌍 Ajuste Macro
Los scores se multiplican por el peso del sector según el régimen:

Régimen	Sectores Favorecidos
🟢 Crecimiento	Tecnología, Semiconductores, Consumo
🟡 Estable	Tecnología, Salud, Financiero
🔶 Inflación	Energía, Materiales, Financiero
🔴 Recesión	Salud, Utilities, Defensivo
📁 Estructura de Datos
text
data/bronze/5years/
├── all_5years.parquet           # Datos de precios (216,546 registros)
├── all_5years_enriched.parquet  # Datos + nombres de empresas
├── stock_names.parquet          # Nombres por ticker
└── stock_name_cache.parquet     # Caché de nombres
Cobertura: 173 stocks | 5 años | 216,546 registros

🛠️ Mantenimiento
Agregar nuevos stocks:
Agregar ticker a config/all_tickers.py

Ejecutar: python scripts/update_new_stocks.py

Actualizar datos:
bash
python scripts/fetch_5years_data.py
Recalcular scores:
bash
python scripts/generate_portfolio.py
📝 Requisitos
Python 3.9+

4GB RAM mínimo (8GB recomendado para 5 años de datos)

Conexión a Internet para descarga inicial

⚠️ Disclaimer
Esta herramienta es exclusivamente para fines educativos.
No constituye asesoramiento financiero. Siempre consulta con un profesional antes de tomar decisiones de inversión.

📄 Licencia
MIT License - Ver archivo LICENSE

👤 Autor
Patricio Alvial - @palvialperez-tech

⭐ Agradecimientos
Yahoo Finance (yfinance) por los datos

Streamlit para los dashboards interactivos

Plotly para gráficos profesionales

text

---

## 📄 docs/dashboards.md (Documentación de Dashboards)

```markdown
# 📊 Dashboards - Guía de Uso

## 📈 Long Term Dashboard (Acciones)

### Vista: 📈 Análisis Individual

**¿Qué hace?**
Muestra el análisis completo de una acción específica con 5 años de datos.

**Componentes:**
1. **Métricas clave:** Precio actual, Score, SMA 200, RSI, Señal
2. **Gráfico principal:** Precio + SMA 50/200 + Golden/Death Cross
3. **Scoring detallado:** Desglose de Macro, Fundamental y Técnico
4. **Rendimiento anual:** Barras de retorno por año
5. **Resumen de señales:** RSI, Golden/Death Cross, recomendación

**Cómo usarlo:**
1. Selecciona una categoría en el sidebar
2. Filtra por recomendación (COMPRAR/MANTENER/EVITAR)
3. Selecciona un stock de la lista
4. Elige el período del gráfico (5 años, 1 año, 1 mes, etc.)

---

### Vista: 🔥 Oportunidades de Compra

**¿Qué hace?**
Identifica acciones de alta calidad que están en corrección (descuento).

**Componentes:**
1. **Estadísticas:** Total acciones calidad, oportunidades fuertes/parciales
2. **Lista de oportunidades:** Por categoría con:
   - Ticker y nombre
   - Precio actual y valor justo
   - % de corrección desde máximos
   - % de descuento
   - Acción recomendada (COMPRA FUERTE, COMPRA PARCIAL)
3. **Estrategia de compra:** Zonas de compra escalonada

**Cómo usarlo:**
1. Revisa las acciones con "🔥 COMPRA FUERTE" o "🟢 COMPRA PARCIAL"
2. Expande cada acción para ver la estrategia
3. Define tu plan de compra basado en las zonas sugeridas

---

### Vista: 📊 Scoring General

**¿Qué hace?**
Ranking completo de todas las acciones con su score.

**Componentes:**
1. **Filtros:** Por categoría y score mínimo
2. **Tabla ranking:** Ticker, Nombre, Categoría, Score, Recomendación, Precio
3. **Gráfico de barras:** Top 15 stocks por score
4. **Exportación:** Descarga el ranking en CSV

**Cómo usarlo:**
1. Filtra por categoría si solo te interesa un sector
2. Ajusta el score mínimo para ver solo los mejores
3. Descarga el ranking para análisis externo

---

## 🌍 Macro Dashboard (Macroeconomía)

### ¿Qué hace?
Analiza el entorno económico y su impacto en la selección de acciones.

### Componentes:

1. **Régimen Económico Actual**
   - 🟢 Crecimiento: Economía fuerte, riesgo alto
   - 🟡 Estable: Crecimiento moderado, riesgo moderado
   - 🔶 Inflación Alta: Precios subiendo, activos reales
   - 🟠 Desaceleración: Crecimiento débil
   - ⚠️ Advertencia: Señales de recesión
   - 🔴 Recesión: Economía en contracción

2. **Sectores Favorecidos**
   - Gráfico de barras con pesos sectoriales
   - 1.0 = neutral, >1.0 = favorecido, <1.0 = desfavorecido

3. **Impacto en Acciones**
   - Explica cómo se ajustan los scores
   - Sectores con bonificación (+) y penalización (-)

4. **Recomendación de Acciones**
   - Top 3 acciones por sector recomendado

### Cómo usarlo:
1. Identifica el régimen actual
2. Revisa qué sectores están favorecidos
3. Usa esta información para filtrar acciones en el dashboard principal

---

## 🎯 Flujo de Trabajo Recomendado

### Paso 1: Visión Macro
```bash
streamlit run dashboard/macro_dashboard.py
✅ Identifica el régimen económico

✅ Ve qué sectores están en tendencia

Paso 2: Oportunidades
bash
streamlit run dashboard/long_term_dashboard.py
✅ Cambia a la vista "Oportunidades de Compra"

✅ Identifica acciones de calidad en descuento

Paso 3: Análisis Detallado
bash
# En el mismo dashboard, cambia a "Análisis Individual"
✅ Selecciona una acción de la lista de oportunidades

✅ Analiza el gráfico de 5 años

✅ Revisa el score y las señales técnicas

Paso 4: Decisión
bash
# Basado en el análisis completo
✅ Define tu estrategia de entrada

✅ Usa las zonas de compra escalonada

✅ Monitorea periódicamente

text

---

## 📄 docs/installation.md (Guía de Instalación)

```markdown
# 🛠️ Guía de Instalación

## Requisitos Previos

### Windows
- Python 3.9 o superior ([Descargar](https://www.python.org/downloads/))
- 4GB RAM mínimo (8GB recomendado)
- 5GB espacio en disco para datos

### macOS / Linux
- Python 3.9 o superior
- 4GB RAM mínimo (8GB recomendado)

---

## Instalación Paso a Paso

### 1. Clonar el repositorio

```bash
git clone https://github.com/palvialperez-tech/financial_terminal.git
cd financial_terminal
2. Crear entorno virtual
Windows
bash
python -m venv venv
venv\Scripts\activate
macOS / Linux
bash
python3 -m venv venv
source venv/bin/activate
3. Instalar dependencias
bash
pip install --upgrade pip
pip install -r requirements.txt
4. Verificar instalación
bash
python -c "import yfinance; print('✅ yfinance OK')"
python -c "import streamlit; print('✅ streamlit OK')"
python -c "import pandas; print('✅ pandas OK')"
Descarga de Datos
Opción 1: Descarga completa (recomendado)
bash
# Descargar 5 años de datos de todos los stocks
python scripts/fetch_5years_data.py

# Enriquecer con nombres de empresas
python scripts/enrich_stock_names.py
⏱️ Tiempo estimado: 5-10 minutos (dependiendo de conexión)

Opción 2: Usar datos de muestra
Si solo quieres probar el sistema sin descargar todo:

bash
# Descarga solo los 20 stocks principales (AAPL, MSFT, NVDA, etc.)
# Modifica el script para descargar una muestra más pequeña
Ejecutar Dashboards
Dashboard de Acciones
bash
streamlit run dashboard/long_term_dashboard.py
Abre: http://localhost:8501

Dashboard Macroeconómico
bash
streamlit run dashboard/macro_dashboard.py
Abre: http://localhost:8502

Solución de Problemas
Error: No module named 'yfinance'
bash
pip install yfinance --upgrade
Error: No se encuentran datos
bash
# Verificar que los datos existen
python -c "from pathlib import Path; print(Path('data/bronze/5years/all_5years.parquet').exists())"
Error: Memoria insuficiente
bash
# Para Windows: Aumentar memoria virtual
# Para macOS/Linux: Cerrar otras aplicaciones
# O descargar menos datos modificando days_back en fetch_5years_data.py
Actualización
Actualizar datos
bash
python scripts/fetch_5years_data.py
Agregar nuevos stocks
bash
# 1. Editar config/all_tickers.py
# 2. Ejecutar el actualizador
python scripts/update_new_stocks.py
Actualizar el código
bash
git pull origin main
Desinstalación
bash
# Eliminar entorno virtual
rm -rf venv/          # macOS/Linux
rmdir /s venv         # Windows

# Eliminar datos (opcional)
rm -rf data/          # macOS/Linux
rmdir /s data         # Windows
text

---

## 🚀 COMANDOS PARA SUBIR A GITHUB

### 1. Inicializar repositorio local

```bash
git init
2. Crear archivo .gitignore
bash
echo "# Python"
echo "__pycache__/"
echo "*.py[cod]"
echo "*.so"
echo ".Python"
echo "venv/"
echo "env/"
echo ".env"
echo ""
echo "# Data"
echo "data/"
echo "*.parquet"
echo "*.csv"
echo ""
echo "# IDE"
echo ".vscode/"
echo ".idea/"
echo "*.swp"
echo ""
echo "# Logs"
echo "logs/"
echo "*.log"
echo ""
echo "# Streamlit"
echo ".streamlit/"
echo "*.pyc" > .gitignore
3. Agregar archivos y commit
bash
git add .
git commit -m "Initial commit: Financial Terminal - Long Term Investment Dashboard"
4. Conectar con GitHub
bash
# Agregar remoto
git remote add origin https://github.com/palvialperez-tech/financial_terminal.git

# Verificar remoto
git remote -v

# Subir
git branch -M main
git push -u origin main
5. Crear tags para versiones
bash
git tag -a v1.0.0 -m "Versión inicial: Dashboard de inversión a largo plazo"
git push origin v1.0.0
📋 CHECKLIST PARA SUBIR
Archivo	Estado	Verificado
README.md	✅ Completado	☐
docs/installation.md	✅ Completado	☐
docs/dashboards.md	✅ Completado	☐
requirements.txt	✅	☐
.gitignore	✅	☐
Código fuente	✅	☐
Dashboards	✅	☐
Scripts	✅	☐
