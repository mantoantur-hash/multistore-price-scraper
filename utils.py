"""
utils.py
Funções de apoio: logging centralizado, rotação de User-Agent
e requisições HTTP com retry/backoff para não derrubar o programa
quando um site falha, bloqueia ou demora pra responder.
"""

import logging
import os
import random
import time
from logging.handlers import RotatingFileHandler

import requests
from dotenv import load_dotenv

load_dotenv()

# -------------------------------------------------------------
# Configurações vindas do .env (nunca hardcoded no código)
# -------------------------------------------------------------
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "15"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
RETRY_DELAY = float(os.getenv("RETRY_DELAY", "2"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_FILE = os.getenv("LOG_FILE", "scraper.log")
USE_MOCK_DATA = os.getenv("USE_MOCK_DATA", "false").lower() == "true"


# -------------------------------------------------------------
# Logging — tudo que dá errado vai pro log, NUNCA crasha o app
# -------------------------------------------------------------
def setup_logging() -> logging.Logger:
    logger = logging.getLogger("price_scraper")

    if logger.handlers:
        # evita handlers duplicados se a função for chamada mais de uma vez
        return logger

    logger.setLevel(LOG_LEVEL)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    try:
        file_handler = RotatingFileHandler(
            LOG_FILE, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as e:
        # se não conseguir criar o arquivo de log (ex: sem permissão),
        # o programa continua rodando só com log no console
        logger.warning(f"Não foi possível criar arquivo de log ({LOG_FILE}): {e}")

    return logger


logger = setup_logging()


# -------------------------------------------------------------
# Rotação de User-Agent — finge ser Chrome, Firefox, Safari, Edge
# -------------------------------------------------------------
USER_AGENTS = [
    # Chrome - Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    # Chrome - Mac
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    # Firefox - Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) "
    "Gecko/20100101 Firefox/127.0",
    # Firefox - Linux
    "Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0",
    # Safari - Mac
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    # Edge - Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0",
]


def get_random_headers() -> dict:
    """Monta um cabeçalho HTTP completo com User-Agent aleatório,
    parecendo uma requisição real de navegador (não de bot)."""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Cache-Control": "no-cache",
    }


# -------------------------------------------------------------
# Requisição HTTP robusta: retry com backoff exponencial.
# Nunca lança exceção pro chamador — devolve None em caso de
# falha definitiva, e quem chamou decide o que fazer.
# -------------------------------------------------------------
def fetch_url(url: str, max_retries: int = None, timeout: int = None):
    max_retries = max_retries or MAX_RETRIES
    timeout = timeout or REQUEST_TIMEOUT

    last_error = None

    for tentativa in range(1, max_retries + 1):
        try:
            headers = get_random_headers()
            response = requests.get(url, headers=headers, timeout=timeout)

            if response.status_code == 200:
                return response

            if response.status_code in (403, 429):
                logger.warning(
                    f"[{response.status_code}] Possível bloqueio de bot em {url} "
                    f"(tentativa {tentativa}/{max_retries})"
                )
            else:
                logger.warning(
                    f"[{response.status_code}] Resposta inesperada de {url} "
                    f"(tentativa {tentativa}/{max_retries})"
                )

        except requests.exceptions.Timeout:
            last_error = "timeout"
            logger.warning(f"Timeout ao acessar {url} (tentativa {tentativa}/{max_retries})")

        except requests.exceptions.ConnectionError:
            last_error = "conexão"
            logger.warning(
                f"Erro de conexão ao acessar {url} (tentativa {tentativa}/{max_retries}). "
                f"Site pode estar fora do ar."
            )

        except requests.exceptions.RequestException as e:
            last_error = str(e)
            logger.warning(
                f"Erro de requisição em {url}: {e} (tentativa {tentativa}/{max_retries})"
            )

        if tentativa < max_retries:
            espera = RETRY_DELAY * (2 ** (tentativa - 1))  # backoff exponencial
            time.sleep(espera)

    logger.error(f"Falha definitiva ao acessar {url} após {max_retries} tentativas ({last_error}).")
    return None


def try_selectors(soup, candidates: list):
    """
    Recebe uma lista de seletores CSS candidatos e tenta cada um
    em ordem até encontrar um resultado. Isso é o que protege o
    scraper quando o site muda o HTML: em vez de quebrar porque
    UMA classe mudou, ele tenta as alternativas antes de desistir.
    """
    for seletor in candidates:
        try:
            elemento = soup.select_one(seletor)
            if elemento and elemento.get_text(strip=True):
                return elemento
        except Exception:
            continue
    return None
