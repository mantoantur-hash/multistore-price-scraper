"""
stores.py
Um scraper por loja. Cada função é blindada com try/except:
se uma loja falhar (mudou o layout, bloqueou o IP, caiu, etc.)
as outras continuam funcionando normalmente — o erro fica
isolado e registrado no log, nunca derruba o programa inteiro.

IMPORTANTE SOBRE SELETORES:
Sites de e-commerce mudam o HTML com frequência. Por isso cada
busca tenta uma LISTA de seletores candidatos (try_selectors),
do mais específico ao mais genérico. Se um dia todos falharem,
o erro fica logado com a URL e o motivo exato — basta abrir o
site no navegador, inspecionar o elemento do preço/título e
atualizar a lista SELECTORS_* correspondente.
"""

import random
import re
from urllib.parse import quote_plus

from bs4 import BeautifulSoup

from utils import fetch_url, try_selectors, logger, USE_MOCK_DATA


def _limpar_preco(texto: str):
    """Converte 'R$ 1.999,90' -> 1999.90. Retorna None se não conseguir."""
    if not texto:
        return None
    numeros = re.sub(r"[^\d,.]", "", texto)
    numeros = numeros.replace(".", "").replace(",", ".")
    try:
        return float(numeros)
    except ValueError:
        return None


def _resultado_base(loja: str, produto: str):
    return {
        "loja": loja,
        "produto_buscado": produto,
        "nome_encontrado": None,
        "preco": None,
        "url": None,
        "status": "erro",
        "detalhe_erro": None,
    }


# -------------------------------------------------------------
# KABUM
# -------------------------------------------------------------
SELECTORS_KABUM_NOME = [
    "h3.nameCard", "span.nameCard", "a.productLink h3",
    "[data-testid='product-name']", "h3",
]
SELECTORS_KABUM_PRECO = [
    "span.priceCard", "[data-testid='price-value']",
    "span.text-2xl", "span.finalPrice",
]


def buscar_kabum(produto: str) -> dict:
    resultado = _resultado_base("KaBuM!", produto)
    try:
        url_busca = f"https://www.kabum.com.br/busca/{quote_plus(produto)}"
        resposta = fetch_url(url_busca)

        if resposta is None:
            resultado["detalhe_erro"] = "Site indisponível ou bloqueou a requisição"
            return resultado

        soup = BeautifulSoup(resposta.text, "lxml")
        card = soup.select_one("a.productLink, div.productCard")

        if not card:
            resultado["detalhe_erro"] = "Nenhum produto encontrado na busca (ou layout mudou)"
            return resultado

        nome_el = try_selectors(card, SELECTORS_KABUM_NOME)
        preco_el = try_selectors(card, SELECTORS_KABUM_PRECO)

        resultado["nome_encontrado"] = nome_el.get_text(strip=True) if nome_el else produto
        resultado["preco"] = _limpar_preco(preco_el.get_text(strip=True)) if preco_el else None
        resultado["url"] = url_busca
        resultado["status"] = "ok" if resultado["preco"] else "erro"

        if not resultado["preco"]:
            resultado["detalhe_erro"] = "Encontrou o produto mas não conseguiu extrair o preço"

    except Exception as e:
        logger.exception(f"Erro inesperado ao buscar na KaBuM!: {e}")
        resultado["detalhe_erro"] = f"Erro inesperado: {e}"

    return resultado


# -------------------------------------------------------------
# PICHAU
# -------------------------------------------------------------
SELECTORS_PICHAU_NOME = ["h2.MuiTypography-root", "a[title]", "h2"]
SELECTORS_PICHAU_PRECO = ["div.price", "span.value", "div.MuiBox-root span"]


def buscar_pichau(produto: str) -> dict:
    resultado = _resultado_base("Pichau", produto)
    try:
        url_busca = f"https://www.pichau.com.br/search?q={quote_plus(produto)}"
        resposta = fetch_url(url_busca)

        if resposta is None:
            resultado["detalhe_erro"] = "Site indisponível ou bloqueou a requisição"
            return resultado

        soup = BeautifulSoup(resposta.text, "lxml")
        card = soup.select_one("a.MuiBox-root, div[data-testid='product-card']")

        if not card:
            resultado["detalhe_erro"] = "Nenhum produto encontrado na busca (ou layout mudou)"
            return resultado

        nome_el = try_selectors(card, SELECTORS_PICHAU_NOME)
        preco_el = try_selectors(card, SELECTORS_PICHAU_PRECO)

        resultado["nome_encontrado"] = nome_el.get_text(strip=True) if nome_el else produto
        resultado["preco"] = _limpar_preco(preco_el.get_text(strip=True)) if preco_el else None
        resultado["url"] = url_busca
        resultado["status"] = "ok" if resultado["preco"] else "erro"

        if not resultado["preco"]:
            resultado["detalhe_erro"] = "Encontrou o produto mas não conseguiu extrair o preço"

    except Exception as e:
        logger.exception(f"Erro inesperado ao buscar na Pichau: {e}")
        resultado["detalhe_erro"] = f"Erro inesperado: {e}"

    return resultado


# -------------------------------------------------------------
# TERABYTE
# -------------------------------------------------------------
SELECTORS_TERABYTE_NOME = ["h2.tit-prod", "span.nm-prod", "h2"]
SELECTORS_TERABYTE_PRECO = ["div.prc", "span.prc-value", "div.box-preco span"]


def buscar_terabyte(produto: str) -> dict:
    resultado = _resultado_base("Terabyte", produto)
    try:
        url_busca = f"https://www.terabyteshop.com.br/busca?str={quote_plus(produto)}"
        resposta = fetch_url(url_busca)

        if resposta is None:
            resultado["detalhe_erro"] = "Site indisponível ou bloqueou a requisição"
            return resultado

        soup = BeautifulSoup(resposta.text, "lxml")
        card = soup.select_one("div.product-item, li.product")

        if not card:
            resultado["detalhe_erro"] = "Nenhum produto encontrado na busca (ou layout mudou)"
            return resultado

        nome_el = try_selectors(card, SELECTORS_TERABYTE_NOME)
        preco_el = try_selectors(card, SELECTORS_TERABYTE_PRECO)

        resultado["nome_encontrado"] = nome_el.get_text(strip=True) if nome_el else produto
        resultado["preco"] = _limpar_preco(preco_el.get_text(strip=True)) if preco_el else None
        resultado["url"] = url_busca
        resultado["status"] = "ok" if resultado["preco"] else "erro"

        if not resultado["preco"]:
            resultado["detalhe_erro"] = "Encontrou o produto mas não conseguiu extrair o preço"

    except Exception as e:
        logger.exception(f"Erro inesperado ao buscar na Terabyte: {e}")
        resultado["detalhe_erro"] = f"Erro inesperado: {e}"

    return resultado


# -------------------------------------------------------------
# MODO MOCK — usado quando USE_MOCK_DATA=true no .env
# Permite testar TODO o pipeline (JSON + Excel + comparação)
# sem depender de internet ou dos sites estarem no ar.
# -------------------------------------------------------------
def _mock_resultado(loja: str, produto: str) -> dict:
    preco = round(random.uniform(1800, 3200), 2)
    return {
        "loja": loja,
        "produto_buscado": produto,
        "nome_encontrado": f"{produto} - Edição Gamer OC (loja {loja})",
        "preco": preco,
        "url": f"https://exemplo-{loja.lower().replace('!', '').replace(' ', '')}.com.br/produto",
        "status": "ok",
        "detalhe_erro": None,
    }


SCRAPERS = {
    "kabum": ("KaBuM!", buscar_kabum),
    "pichau": ("Pichau", buscar_pichau),
    "terabyte": ("Terabyte", buscar_terabyte),
}


def buscar_em_loja(chave_loja: str, produto: str) -> dict:
    nome_loja, funcao = SCRAPERS[chave_loja]

    if USE_MOCK_DATA:
        logger.info(f"[MOCK] Gerando dado simulado para {nome_loja}")
        return _mock_resultado(nome_loja, produto)

    logger.info(f"Buscando '{produto}' em {nome_loja}...")
    resultado = funcao(produto)

    if resultado["status"] == "ok":
        logger.info(f"{nome_loja}: R$ {resultado['preco']:.2f}")
    else:
        logger.warning(f"{nome_loja}: falhou — {resultado['detalhe_erro']}")

    return resultado
