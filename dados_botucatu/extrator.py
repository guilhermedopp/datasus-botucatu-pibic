import ftplib
import os
import pyreaddbc
import pandas as pd
import numpy as np
from dbfread import DBF
import gc

# ==========================================
ANO_PESQUISA = 2016
# ==========================================

PASTA_TEMP = r'C:\Users\guilh\Desktop\PIBIC\dados_botucatu\temp_dbc'
FTP_HOST = 'ftp.datasus.gov.br'
FTP_DIR = '/dissemin/publicos/SIHSUS/200801_/Dados'
ANO_CURTO = str(ANO_PESQUISA)[2:]

os.makedirs(PASTA_TEMP, exist_ok=True)

print(f"\n--- Extraindo RD via FTP para {ANO_PESQUISA} ---")

def baixar_dbc_ftp(mes, tentativas=3):
    nome = f"RDSP{ANO_CURTO}{mes:02d}.dbc"
    destino = os.path.join(PASTA_TEMP, nome)
    
    if os.path.exists(destino):
        print(f"  Cache local encontrado: {nome}")
        return destino
    
    for tentativa in range(1, tentativas + 1):
        try:
            ftp = ftplib.FTP(FTP_HOST, timeout=60)
            ftp.login()
            ftp.cwd(FTP_DIR)
            with open(destino, 'wb') as f:
                ftp.retrbinary(f'RETR {nome}', f.write)
            ftp.quit()
            return destino
        except Exception as e:
            print(f"  Tentativa {tentativa}/3 falhou: {e}")
            if os.path.exists(destino):
                os.remove(destino)
    return None

def dbc_para_df(caminho_dbc):
    caminho_dbf = caminho_dbc.replace('.dbc', '.dbf')
    try:
        pyreaddbc.dbc2dbf(caminho_dbc, caminho_dbf)
        tabela = DBF(caminho_dbf, encoding='latin1')
        df = pd.DataFrame(iter(tabela))
        df.columns = df.columns.str.upper()
        return df
    finally:
        if os.path.exists(caminho_dbf):
            os.remove(caminho_dbf)

dfs_ano = []

for mes in range(1, 13):
    print(f"Mês {mes:02d}...", end=" ")
    
    caminho_dbc = baixar_dbc_ftp(mes)
    
    if caminho_dbc is None:
        print("FALHOU após 3 tentativas.")
        continue
    
    df_mes = dbc_para_df(caminho_dbc)
    
    if 'MUNIC_RES' in df_mes.columns:
        df_filtrado = df_mes[df_mes['MUNIC_RES'] == '350750'].copy()
        print(f"OK ({len(df_filtrado)} registros de Botucatu)")
        if not df_filtrado.empty:
            dfs_ano.append(df_filtrado)
    else:
        print("ERRO: MUNIC_RES não encontrada.")
    
    del df_mes
    gc.collect()

# ==========================================
# PROCESSAMENTO E EXPORTAÇÃO
# ==========================================

if dfs_ano:
    print(f"\nConsolidando os dados de {ANO_PESQUISA}...")
    df_anual = pd.concat(dfs_ano, ignore_index=True)

    mascara_cid = df_anual['DIAG_PRINC'].str.contains(
        r'^A0[0-9]|^I[0-9]|^J[0-9]', regex=True, na=False
    )
    df_alvo = df_anual[mascara_cid].copy()

    condicoes = [
        df_alvo['DIAG_PRINC'].str.match(r'^A0[0-9]', na=False),
        df_alvo['DIAG_PRINC'].str.match(r'^I',        na=False),
        df_alvo['DIAG_PRINC'].str.match(r'^J',        na=False),
    ]
    categorias = [
        'Diarreicas e Infecciosas Intestinais (A00-A09)',
        'Cardiovasculares (I00-I99)',
        'Respiratórias (J00-J99)',
    ]
    df_alvo['GRUPO_DOENCA'] = np.select(condicoes, categorias, default='Outros')

    df_alvo['DATA_EXATA'] = pd.to_datetime(
        df_alvo['DT_INTER'], format='%Y%m%d', errors='coerce'
    )
    df_alvo = df_alvo.dropna(subset=['DATA_EXATA'])
    df_alvo = df_alvo[df_alvo['DATA_EXATA'].dt.year == ANO_PESQUISA]

    resumo_diario = (
        df_alvo
        .groupby(['DATA_EXATA', 'GRUPO_DOENCA'])
        .size()
        .reset_index(name='Total_Internacoes_Dia')
        .sort_values('DATA_EXATA')
    )

    nome_arquivo = f'botucatu_{ANO_PESQUISA}.csv'
    resumo_diario.to_csv(nome_arquivo, index=False, sep=';', encoding='utf-8-sig')
    print(f"\n--> SUCESSO! '{nome_arquivo}' salvo com {len(resumo_diario)} linhas.")
    print("\nTotais por grupo (validação):")
    print(resumo_diario.groupby('GRUPO_DOENCA')['Total_Internacoes_Dia'].sum().to_string())
    print(f"\nPeríodo: {resumo_diario['DATA_EXATA'].min()} até {resumo_diario['DATA_EXATA'].max()}")

    del df_anual, df_alvo, dfs_ano
    gc.collect()

else:
    print(f"\nAVISO: Nenhum dado válido encontrado para {ANO_PESQUISA}.")