# =============================================================
#  CONFIGURAÇÃO DA BUSCA
#  Edite SOMENTE esta seção. O resto do sistema lê estas
#  variáveis automaticamente — não precisa mexer em mais nada.
# =============================================================

# Nome do produto que você quer buscar (use termos como você digitaria
# na busca do site, ex: "RTX 4060", "iPhone 15 128GB", "SSD 1TB NVMe")
PRODUTO = "RTX 4060"

# Categoria do produto (apenas organizacional, aparece no relatório)
CATEGORIA = "Placas de Vídeo"

# Preço máximo que você está disposto a pagar (em reais, use ponto
# para decimais). Produtos acima disso aparecem marcados no relatório.
PRECO_MAXIMO = 2500.00

# =============================================================
#  LOJAS ATIVAS
#  Coloque False para desativar a busca em alguma loja sem
#  precisar mexer no resto do código.
# =============================================================

LOJAS_ATIVAS = {
    "kabum": True,
    "pichau": True,
    "terabyte": True,
    "magalu": True,
    "casas_bahia": True,
    "americanas": True,
    "amazon": True,
    "mercado_livre": True,
}

# =============================================================
#  NÃO EDITE DAQUI PARA BAIXO
#  (validação automática para evitar configuração inválida)
# =============================================================

if not PRODUTO or not isinstance(PRODUTO, str):
    raise ValueError("config.py: PRODUTO precisa ser um texto não vazio.")

if not isinstance(PRECO_MAXIMO, (int, float)) or PRECO_MAXIMO <= 0:
    raise ValueError("config.py: PRECO_MAXIMO precisa ser um número maior que zero.")

if not any(LOJAS_ATIVAS.values()):
    raise ValueError("config.py: pelo menos uma loja precisa estar com True em LOJAS_ATIVAS.")
