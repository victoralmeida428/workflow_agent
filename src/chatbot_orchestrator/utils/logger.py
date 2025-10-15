import logging
import sys
from logging.handlers import RotatingFileHandler
from colorlog import ColoredFormatter

# --- CONFIGURAÇÕES ---
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s (%(filename)s:%(lineno)d)"
COLOR_LOG_FORMAT = "%(log_color)s%(levelname)-8s%(reset)s %(blue)s%(message)s"

def setup_logger(
    log_level: str = "INFO",
    log_file: str = "logs/app.log",
    logger_name: str = "ChatbotOrchestrator"
):
    """
    Configura e retorna uma instância de logger (singleton).

    - Loga para o console com cores.
    - Loga para um arquivo com rotação.
    """
    logger = logging.getLogger(logger_name)
    
    # Previne que handlers sejam adicionados múltiplas vezes se a função for chamada de novo
    if logger.handlers:
        return logger
        
    logger.setLevel(log_level.upper())
    
    # --- Handler para Console (Colorido) ---
    console_handler = logging.StreamHandler(sys.stdout)
    console_formatter = ColoredFormatter(COLOR_LOG_FORMAT)
    console_handler.setFormatter(console_formatter)
    
    # --- Handler para Arquivo (com Rotação) ---
    # Cria o diretório de logs se não existir
    import os
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    # Rotaciona o log quando atinge 5MB, mantendo 5 arquivos de backup.
    file_handler = RotatingFileHandler(log_file, maxBytes=5*1024*1024, backupCount=5)
    file_formatter = logging.Formatter(LOG_FORMAT)
    file_handler.setFormatter(file_formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger

# Instância única para ser importada em outros lugares do projeto.
# Será configurada no ponto de entrada da aplicação (run.py).
log = logging.getLogger("ChatbotOrchestrator")