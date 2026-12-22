"""Configuração compartilhada pelos scripts da série diária de Botucatu/SP."""
import math
import os

# Período da série (datas de internação / de exposição)
ANO_INI, ANO_FIM = 2015, 2025
DATA_INI, DATA_FIM = f"{ANO_INI}-01-01", f"{ANO_FIM}-12-31"

# Botucatu/SP: código IBGE de 6 dígitos usado no SIH e coordenadas do centro urbano
MUNICIPIO_BOTUCATU = "350750"
LAT_BOTUCATU, LON_BOTUCATU = -22.8858, -48.4450

# Fuso local usado para transformar horários UTC em dias locais.
# Uso fixo de UTC-3 (o horário de verão foi extinto em 2019; antes disso a
# diferença de 1 h em parte do ano só desloca a fronteira do dia à meia-noite).
FUSO_HORAS = -3

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # raiz do repositório
PASTA_BRUTOS = os.path.join(RAIZ, "dados_brutos")         # downloads do DATASUS (grandes; fora do git)
PASTA_SAIDA = os.path.join(RAIZ, "dados", "corrigida")    # série corrigida, lida pelos painéis


def garantir_pastas():
    os.makedirs(PASTA_BRUTOS, exist_ok=True)
    os.makedirs(PASTA_SAIDA, exist_ok=True)


def haversine_km(lat1, lon1, lat2, lon2):
    """Distância em km na esfera (aceita escalares ou arrays numpy/pandas)."""
    import numpy as np
    r = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dlmb = np.radians(lon2) - np.radians(lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))
