"""
Configuración de logging para el proyecto
"""
import logging
import sys
from pathlib import Path
from config.settings import LOGS_DIR, LOG_LEVEL, LOG_FORMAT

# Asegurar que el directorio de logs existe
LOGS_DIR.mkdir(parents=True, exist_ok=True)

def get_logger(name: str) -> logging.Logger:
    """
    Obtiene un logger configurado para el módulo
    
    Args:
        name: Nombre del módulo (usualmente __name__)
    
    Returns:
        Logger configurado
    """
    logger = logging.getLogger(name)
    
    # Evitar duplicación de handlers
    if logger.handlers:
        return logger
    
    # Configurar nivel
    logger.setLevel(getattr(logging, LOG_LEVEL.upper(), logging.INFO))
    
    # Formateador
    formatter = logging.Formatter(LOG_FORMAT)
    
    # Handler para consola
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Handler para archivo
    log_file = LOGS_DIR / "financial_terminal.log"
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger

# Logger raíz
root_logger = get_logger("financial_terminal")