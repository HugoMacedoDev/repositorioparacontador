import time
from pathlib import Path
import pandas as pd
import requests
from auth import obter_token_valido

ROOT_DIR = Path(__file__).resolve().parent.parent
EMPRESAS_CSV = ROOT_DIR / "dados" / "cadastro_empresas" / "cadastro_empresas.csv"
OUTPUT_CSV = ROOT_DIR / "dados" / "resumo_nfce" / "resumo_nfce.csv"

def extrair_resumo_nfce(api_token: str, dat_referencia: str = "2026-01-01,2026-06-01") -> pd.DataFrame:
    headers = {"Authorization": f"Bearer {api_token}"}
    
    if not EMPRESAS_CSV.exists():
        raise FileNotFoundError(f"Arquivo de cadastro de empresas não encontrado em: {EMPRESAS_CSV}")
        
    df_empresas = pd.read_csv(EMPRESAS_CSV, dtype={"cnpj": str, "cgf": str})
    print(f"Carregadas {len(df_empresas)} empresas do arquivo de cadastro.")
    
    registros = []
    total = len(df_empresas)
    
    for idx, row in df_empresas.iterrows():
        cnpj = str(row["cnpj"]).zfill(14)
        razao_social = row["razaoSocial"]
        
        print(f"[{idx+1}/{total}] Consultando NFC-e para: {cnpj} - {razao_social}...")
        
        url = f"https://siga.sefaz.ce.gov.br/api/v1/unidades/{cnpj}/documentos-fiscais/nfc-e/resumos/processamentos"
        params = {
            "dat-referencia": dat_referencia,
            "tipo-operacao": "SAIDA"
        }
        
        try:
            r = requests.get(url, headers=headers, params=params, timeout=15)
            r.raise_for_status()
            res = r.json()
            data_list = res.get("data", [])
            
            for item in data_list:
                registros.append({
                    "cnpj": cnpj,
                    "razaoSocial": razao_social,
                    "datReferencia": item.get("datReferencia", ""),
                    "resultadoProcessamento": item.get("resultadoProcessamento", ""),
                    "qtdDocumentos": item.get("qtdDocumentos", 0),
                    "vlrDocumentos": item.get("vlrDocumentos", 0.0)
                })
                
        except Exception as e:
            print(f"      [AVISO] Falha ao consultar {cnpj}: {e}")
            
        # Pequena pausa para evitar sobrecarregar o servidor
        time.sleep(0.1)
        
    if registros:
        df_final = pd.DataFrame(registros)
    else:
        df_final = pd.DataFrame(columns=["cnpj", "razaoSocial", "datReferencia", "resultadoProcessamento", "qtdDocumentos", "vlrDocumentos"])
    
    # Salvar resultado
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df_final.to_csv(OUTPUT_CSV, index=False)
    print(f"\nExtração concluída! Arquivo salvo em: {OUTPUT_CSV}")
    print(f"Total de registros de NFC-e salvos: {len(df_final)}")
    return df_final

def main() -> None:
    try:
        api_token = obter_token_valido()
        extrair_resumo_nfce(api_token)
    except Exception as exc:
        print(f"Execução interrompida: {exc}")

if __name__ == "__main__":
    main()
