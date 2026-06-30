"""
main.py
Ponto de entrada do programa. Lê config.py, busca o produto em
cada loja ativa, e gera os relatórios JSON e Excel.

Como usar:
    python main.py

O programa NUNCA crasha por causa de uma loja com problema —
no pior caso, o relatório sai com aquela loja marcada como erro
e as demais preenchidas normalmente.
"""

import os
import sys

import config
from stores import buscar_em_loja
from report_generator import salvar_json, gerar_excel
from utils import logger, USE_MOCK_DATA

PASTA_SAIDA = os.getenv("PASTA_SAIDA", "saida")


def main():
    logger.info("=" * 60)
    logger.info(f"Iniciando busca de preços: '{config.PRODUTO}'")
    if USE_MOCK_DATA:
        logger.info("MODO MOCK ATIVADO — dados simulados, nenhuma requisição real será feita.")
    logger.info("=" * 60)

    os.makedirs(PASTA_SAIDA, exist_ok=True)

    lojas_para_buscar = [loja for loja, ativa in config.LOJAS_ATIVAS.items() if ativa]

    if not lojas_para_buscar:
        logger.error("Nenhuma loja está ativa em config.py. Encerrando.")
        sys.exit(1)

    resultados = []
    for loja in lojas_para_buscar:
        try:
            resultado = buscar_em_loja(loja, config.PRODUTO)
            resultados.append(resultado)
        except Exception as e:
            # rede de segurança extra: mesmo um erro não previsto
            # em uma loja não derruba a busca nas outras
            logger.exception(f"Falha não tratada ao processar a loja '{loja}': {e}")
            resultados.append({
                "loja": loja,
                "produto_buscado": config.PRODUTO,
                "nome_encontrado": None,
                "preco": None,
                "url": None,
                "status": "erro",
                "detalhe_erro": f"Falha não tratada: {e}",
            })

    sucesso_count = sum(1 for r in resultados if r["status"] == "ok")
    logger.info(f"Busca finalizada: {sucesso_count}/{len(resultados)} lojas retornaram preço.")

    caminho_json = os.path.join(PASTA_SAIDA, "resultados.json")
    caminho_excel = os.path.join(PASTA_SAIDA, "relatorio_precos.xlsx")

    json_ok = salvar_json(resultados, config.PRODUTO, config.CATEGORIA, caminho_json)
    excel_ok = gerar_excel(
        resultados, config.PRODUTO, config.CATEGORIA, config.PRECO_MAXIMO, caminho_excel
    )

    if json_ok:
        print(f"\n✅ JSON salvo em: {caminho_json}")
    else:
        print(f"\n⚠️  Falha ao salvar o JSON — veja o log para detalhes.")

    if excel_ok:
        print(f"✅ Excel salvo em: {caminho_excel}")
    else:
        print(f"⚠️  Falha ao gerar o Excel — veja o log para detalhes.")

    if sucesso_count > 0:
        precos_validos = [(r["loja"], r["preco"]) for r in resultados if r["status"] == "ok"]
        loja_barata, preco_barato = min(precos_validos, key=lambda x: x[1])
        print(f"\n💰 Melhor preço encontrado: {loja_barata} — R$ {preco_barato:.2f}")
    else:
        print("\n⚠️  Nenhuma loja retornou um preço válido nesta execução.")


if __name__ == "__main__":
    main()
