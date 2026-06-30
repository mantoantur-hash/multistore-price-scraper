"""
report_generator.py
Exporta os resultados da busca em dois formatos:
- JSON limpo (para uso em outros programas/integrações)
- Excel formatado (para leitura humana, com a loja mais barata
  destacada, preços fora do orçamento marcados em vermelho, etc.)
"""

import json
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from utils import logger


def salvar_json(resultados: list, produto: str, categoria: str, caminho: str) -> bool:
    try:
        payload = {
            "produto_buscado": produto,
            "categoria": categoria,
            "data_busca": datetime.now().isoformat(timespec="seconds"),
            "total_lojas_consultadas": len(resultados),
            "total_sucesso": sum(1 for r in resultados if r["status"] == "ok"),
            "resultados": resultados,
        }
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        logger.info(f"JSON salvo em {caminho}")
        return True
    except OSError as e:
        logger.error(f"Não foi possível salvar o JSON em {caminho}: {e}")
        return False


def gerar_excel(resultados: list, produto: str, categoria: str, preco_maximo: float, caminho: str) -> bool:
    try:
        wb = Workbook()
        ws = wb.active
        ws.title = "Comparação de Preços"

        # --- Estilos ---
        cor_header = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
        fonte_header = Font(color="FFFFFF", bold=True, size=11)
        cor_mais_barato = PatternFill(start_color="C6F6D5", end_color="C6F6D5", fill_type="solid")
        cor_acima_orcamento = PatternFill(start_color="FED7D7", end_color="FED7D7", fill_type="solid")
        cor_erro = PatternFill(start_color="EDF2F7", end_color="EDF2F7", fill_type="solid")
        fonte_erro = Font(color="A0AEC0", italic=True)

        # --- Cabeçalho do relatório ---
        ws.merge_cells("A1:F1")
        ws["A1"] = f"Relatório de Preços — {produto}"
        ws["A1"].font = Font(bold=True, size=14)

        ws["A2"] = "Categoria:"
        ws["B2"] = categoria
        ws["A3"] = "Preço máximo definido:"
        ws["B3"] = f"R$ {preco_maximo:.2f}"
        ws["A4"] = "Data da busca:"
        ws["B4"] = datetime.now().strftime("%d/%m/%Y %H:%M")

        # --- Tabela ---
        linha_tabela = 6
        colunas = ["Loja", "Produto Encontrado", "Preço (R$)", "Dentro do Orçamento?", "Status", "Link"]
        for i, col in enumerate(colunas, start=1):
            cel = ws.cell(row=linha_tabela, column=i, value=col)
            cel.fill = cor_header
            cel.font = fonte_header
            cel.alignment = Alignment(horizontal="center", vertical="center")

        precos_validos = [r["preco"] for r in resultados if r["status"] == "ok" and r["preco"]]
        menor_preco = min(precos_validos) if precos_validos else None

        linha = linha_tabela + 1
        for r in resultados:
            ws.cell(row=linha, column=1, value=r["loja"])

            if r["status"] == "ok" and r["preco"]:
                ws.cell(row=linha, column=2, value=r["nome_encontrado"])
                cel_preco = ws.cell(row=linha, column=3, value=r["preco"])
                cel_preco.number_format = '"R$" #,##0.00'

                dentro_orcamento = "Sim" if r["preco"] <= preco_maximo else "Não"
                ws.cell(row=linha, column=4, value=dentro_orcamento)
                ws.cell(row=linha, column=5, value="OK")
                ws.cell(row=linha, column=6, value=r["url"])

                if r["preco"] == menor_preco:
                    for col in range(1, 7):
                        ws.cell(row=linha, column=col).fill = cor_mais_barato
                elif r["preco"] > preco_maximo:
                    for col in range(1, 7):
                        ws.cell(row=linha, column=col).fill = cor_acima_orcamento
            else:
                ws.cell(row=linha, column=2, value="—")
                ws.cell(row=linha, column=3, value="—")
                ws.cell(row=linha, column=4, value="—")
                ws.cell(row=linha, column=5, value=f"Erro: {r.get('detalhe_erro') or 'desconhecido'}")
                ws.cell(row=linha, column=6, value="—")
                for col in range(1, 7):
                    ws.cell(row=linha, column=col).fill = cor_erro
                    ws.cell(row=linha, column=col).font = fonte_erro

            linha += 1

        # --- Resumo final ---
        linha += 1
        if menor_preco is not None:
            loja_mais_barata = next(
                r["loja"] for r in resultados if r["status"] == "ok" and r["preco"] == menor_preco
            )
            ws.cell(row=linha, column=1, value="Melhor preço:").font = Font(bold=True)
            ws.cell(row=linha, column=2, value=f"{loja_mais_barata} — R$ {menor_preco:.2f}").font = Font(
                bold=True, color="2F855A"
            )
        else:
            ws.cell(row=linha, column=1, value="Nenhum preço válido encontrado nesta busca.").font = Font(
                bold=True, color="C53030"
            )

        # --- Largura das colunas ---
        larguras = [16, 42, 14, 18, 30, 45]
        for i, largura in enumerate(larguras, start=1):
            ws.column_dimensions[get_column_letter(i)].width = largura

        ws.freeze_panes = f"A{linha_tabela + 1}"

        wb.save(caminho)
        logger.info(f"Excel salvo em {caminho}")
        return True

    except Exception as e:
        logger.exception(f"Erro ao gerar o relatório Excel: {e}")
        return False
