"""
Lista completa de tickers por categoría - 180 acciones globales
"""

# ============================================
# 🏦 SERVICIOS FINANCIEROS (30)
# ============================================
FINANCIAL_SERVICES = [
    "JPM", "BAC", "WFC", "C", "GS", "MS", "V", "MA", "PYPL", "SQ",
    "BRK.B", "AXP", "BLK", "BX", "SCHW", "SPGI", "MCO", "ICE", "NDAQ", "CME",
    "KKR", "APO", "USB", "PNC", "TROW", "STT", "BK", "FITB", "COF", "DFS"
]

# ============================================
# 🏥 SALUD (32)
# ============================================
HEALTHCARE = [
    "LLY", "UNH", "JNJ", "PFE", "MRK", "ABBV", "TMO", "DHR", "AMGN", "GILD",
    "BSX", "SYK", "ISRG", "ELV", "CVS", "CI", "HUM", "MDT", "BMY", "REGN",
    "VRTX", "ZTS", "IQV", "IDXX", "WST", "MRNA", "BNTX", "NVO", "RHHBY", "NVS",
    "SNY", "CAH"
]

# ============================================
# 🏗️ INFRAESTRUCTURA, ENERGÍA E INDUSTRIAL (30)
# ============================================
INFRASTRUCTURE_ENERGY = [
    "XOM", "CVX", "GE", "CAT", "HON", "UNP", "UPS", "FDX", "BA", "RTX",
    "LMT", "NOC", "GD", "ETN", "EMR", "ITW", "MMM", "DE", "NEE", "DUK",
    "SO", "OKE", "WMB", "KMI", "ET", "BKR", "SLB", "HAL", "CNI", "CP"
]

# ============================================
# 🛒 COMERCIO ELECTRÓNICO Y CONSUMO (30)
# ============================================
CONSUMER_DISCRETIONARY = [
    "AMZN", "WMT", "COST", "TSLA", "HD", "LOW", "TJX", "NKE", "SBUX", "MCD",
    "CMG", "BKNG", "MAR", "HLT", "ABNB", "UBER", "DASH", "MELI", "JD", "BABA",
    "PDD", "CPNG", "SE", "LULU", "TPR", "RL", "AZO", "ORLY", "YUM", "DRI"
]

# ============================================
# 💻 SOFTWARE, DATOS E IA (28)
# ============================================
SOFTWARE_AI_DATA = [
    "MSFT", "GOOGL", "META", "ORCL", "CRM", "ADBE", "INTU", "NOW", "PANW", "CRWD",
    "ZS", "SNOW", "DDOG", "NET", "PLTR", "APP", "TEAM", "WDAY", "HUBS", "TTD",
    "PINS", "RBLX", "U", "SHOP", "SAP", "ADSK"
]

# ============================================
# 🚀 TECNOLOGÍA Y SEMICONDUCTORES (30)
# ============================================
TECH_SEMICONDUCTORS = [
    "NVDA", "AVGO", "AAPL", "TSM", "ASML", "AMD", "QCOM", "INTC", "TXN", "ADI",
    "MU", "LRCX", "AMAT", "KLAC", "CDNS", "SNPS", "MRVL", "ON", "MPWR", "NXPI",
    "MCHP", "STM", "ARM", "SMCI", "DELL", "HPQ", "HPE", "WDC"
]

# ============================================
# COMBINAR TODOS
# ============================================
ALL_TICKERS = (FINANCIAL_SERVICES + HEALTHCARE + INFRASTRUCTURE_ENERGY + 
               CONSUMER_DISCRETIONARY + SOFTWARE_AI_DATA + TECH_SEMICONDUCTORS)

# Diccionario por categoría
TICKERS_BY_CATEGORY = {
    "financial_services": FINANCIAL_SERVICES,
    "healthcare": HEALTHCARE,
    "infrastructure_energy": INFRASTRUCTURE_ENERGY,
    "consumer_discretionary": CONSUMER_DISCRETIONARY,
    "software_ai_data": SOFTWARE_AI_DATA,
    "tech_semiconductors": TECH_SEMICONDUCTORS
}

# Estadísticas
print("="*60)
print("📊 CONFIGURACIÓN DE TICKERS CARGADA")
print("="*60)
print(f"🏦 Servicios Financieros:     {len(FINANCIAL_SERVICES)}")
print(f"🏥 Salud:                     {len(HEALTHCARE)}")
print(f"🏗️ Infraestructura/Energía:    {len(INFRASTRUCTURE_ENERGY)}")
print(f"🛒 Consumo Discrecional:       {len(CONSUMER_DISCRETIONARY)}")
print(f"💻 Software/IA/Datos:          {len(SOFTWARE_AI_DATA)}")
print(f"🚀 Tecnología/Semiconductores: {len(TECH_SEMICONDUCTORS)}")
print("-"*60)
print(f"✅ TOTAL GENERAL:              {len(ALL_TICKERS)} tickers")
print("="*60)