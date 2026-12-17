"""Extrai internações diárias (SIH/SUS, arquivos RD) de residentes de Botucatu/SP.

Uso: python extrator.py 2015 [--temp temp_dbc] [--saida data]
Gera data/botucatu_{ANO}.csv (DATA_EXATA;GRUPO_DOENCA;Total_Internacoes_Dia).
"""
import argparse, ftplib, gc, os
import numpy as np, pandas as pd, pyreaddbc
from dbfread import DBF

FTP_HOST = 'ftp.datasus.gov.br'
FTP_DIR = '/dissemin/publicos/SIHSUS/200801_/Dados'
MUNIC = '350750'  # Botucatu


def baixar(ano_curto, mes, pasta):
    nome = f'RDSP{ano_curto}{mes:02d}.dbc'
    destino = os.path.join(pasta, nome)
    if os.path.exists(destino) and os.path.getsize(destino) > 0:
        return destino
    for t in range(3):
        try:
            with ftplib.FTP(FTP_HOST, timeout=60) as ftp:
                ftp.login(); ftp.cwd(FTP_DIR)
                with open(destino, 'wb') as f:
                    ftp.retrbinary(f'RETR {nome}', f.write)
            return destino
        except Exception as e:
            print(f'  tentativa {t+1} falhou: {e}')
    return None


def ler(dbc):
    dbf = dbc[:-4] + '.dbf'
    pyreaddbc.dbc2dbf(dbc, dbf)
    df = pd.DataFrame(iter(DBF(dbf, encoding='latin1')))
    df.columns = df.columns.str.upper()
    os.remove(dbf)
    return df


def main():
    p = argparse.ArgumentParser()
    p.add_argument('ano', type=int)
    p.add_argument('--temp', default='temp_dbc')
    p.add_argument('--saida', default='data')
    a = p.parse_args()
    os.makedirs(a.temp, exist_ok=True); os.makedirs(a.saida, exist_ok=True)
    partes = []
    for mes in range(1, 13):
        print(f'{a.ano}-{mes:02d}')
        dbc = baixar(str(a.ano)[2:], mes, a.temp)
        if not dbc:
            print('  ignorado'); continue
        df = ler(dbc)
        df = df[df['MUNIC_RES'].astype(str) == MUNIC]
        partes.append(df[['DT_INTER', 'DIAG_PRINC']])
        del df; gc.collect()
    df = pd.concat(partes)
    d = df['DIAG_PRINC'].astype(str)
    df = df[d.str.contains(r'^A0[0-9]|^I[0-9]|^J[0-9]')].copy()
    d = df['DIAG_PRINC'].astype(str)
    df['GRUPO_DOENCA'] = np.select(
        [d.str.startswith('A0'), d.str.startswith('I'), d.str.startswith('J')],
        ['Diarreicas e Infecciosas Intestinais (A00-A09)',
         'Cardiovasculares (I00-I99)', 'Respiratórias (J00-J99)'])
    df['DATA_EXATA'] = pd.to_datetime(df['DT_INTER'], format='%Y%m%d', errors='coerce')
    df = df.dropna(subset=['DATA_EXATA'])
    df = df[df['DATA_EXATA'].dt.year == a.ano]
    out = (df.groupby(['DATA_EXATA', 'GRUPO_DOENCA']).size()
             .reset_index(name='Total_Internacoes_Dia'))
    out['DATA_EXATA'] = out['DATA_EXATA'].dt.strftime('%Y-%m-%d')
    out.to_csv(os.path.join(a.saida, f'botucatu_{a.ano}.csv'), sep=';',
               index=False, encoding='utf-8-sig')
    print(out.groupby('GRUPO_DOENCA')['Total_Internacoes_Dia'].sum())


if __name__ == '__main__':
    main()
