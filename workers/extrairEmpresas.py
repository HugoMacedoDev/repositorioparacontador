import math
from pathlib import Path

import pandas as pd
import requests
from auth import obter_token_valido

ROOT_DIR = Path(__file__).resolve().parent.parent
TOKEN_FILE = ROOT_DIR / "input" / "token.txt"
OUTPUT_CSV = ROOT_DIR / "dados" / "cadastro_empresas" / "cadastro_empresas.csv"
BASE_URL = "https://siga.sefaz.ce.gov.br/api/v1/unidades-resumo-malha"


def extrairListaEmpresas(api_token: str, page_size: int = 1000) -> pd.DataFrame:
    headers = {"Authorization": f"Bearer {api_token}"}

    print("Iniciando extração de dados da API da SEFAZ...")

    # 1. Faz a primeira consulta (página 0)
    primeira_consulta = requests.get(
        BASE_URL,
        headers=headers,
        params={"size": page_size, "page": 0, "sort": "indicadores,desc"},
        timeout=30,
    )
    primeira_consulta.raise_for_status()

    dados_iniciais = primeira_consulta.json()
    data_empresas = dados_iniciais.get("data", [])
    qtd_empresas = int(dados_iniciais.get("totalElements", 0))
    qtd_paginas = math.ceil(qtd_empresas / page_size) if qtd_empresas else 1

    print(f"Quantidade total de empresas reportada pela API: {qtd_empresas}")

    # Guardamos os dados da primeira página
    todas_empresas = list(data_empresas)

    # 2. Se houver mais páginas (caso ultrapasse o page_size)
    for page in range(1, qtd_paginas):
        consulta = requests.get(
            BASE_URL,
            headers=headers,
            params={"size": page_size, "page": page, "sort": "indicadores,desc"},
            timeout=30,
        )
        consulta.raise_for_status()
        pagina = consulta.json()
        todas_empresas.extend(pagina.get("data", []))

    # 3. Montar listas dos campos desejados
    cnpj = []
    cgf = []
    razao_social = []
    regime = []

    for empresa in todas_empresas:
        cnpj.append(empresa.get("cnpj", ""))
        cgf.append(empresa.get("cgf", ""))
        razao_social.append(empresa.get("razaoSocial", ""))
        regime.append(empresa.get("regime", ""))

    df_final = pd.DataFrame(
        {
            "cnpj": cnpj,
            "cgf": cgf,
            "razaoSocial": razao_social,
            "regime": regime,
        }
    )

    # Garantia extra: remove duplicados caso a API retorne algo repetido
    antes = len(df_final)
    df_final = df_final.drop_duplicates(subset=["cnpj"])
    depois = len(df_final)
    if antes != depois:
        print(f"Removidas {antes - depois} empresas duplicadas em memória.")

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df_final.to_csv(OUTPUT_CSV, index=False)
    print(f"Arquivo salvo em {OUTPUT_CSV} ({len(df_final)} empresas únicas)")
    return df_final


def main() -> None:
    try:
        api_token = obter_token_valido()
        extrairListaEmpresas(api_token)
    except Exception as exc:
        print(f"Execução interrompida: {exc}")


if __name__ == "__main__":
    main()

