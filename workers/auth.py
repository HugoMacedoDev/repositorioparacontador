import os
import time
import json
import base64
from pathlib import Path
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
TOKEN_FILE = ROOT_DIR / "input" / "token.txt"
REFRESH_TOKEN_FILE = ROOT_DIR / "input" / "refresh_token.txt"
REQUEST_URL = "https://sso.sefaz.ce.gov.br/auth/realms/sefaz-ad-realm/protocol/openid-connect/token"
REFRESH_INTERVAL_SECONDS = 300

def obter_exp_token(token: str) -> int:
    """Decodifica a expiração (exp) do JWT de forma segura."""
    try:
        parts = token.split('.')
        if len(parts) != 3:
            return 0
        payload = parts[1]
        # Adiciona padding necessário para base64
        payload += '=' * (4 - len(payload) % 4)
        data = json.loads(base64.b64decode(payload).decode('utf-8'))
        return int(data.get("exp", 0))
    except Exception:
        return 0

def token_valido(token: str, margem_segundos: int = 60) -> bool:
    """Verifica se o token ainda é válido com uma margem de segurança."""
    exp = obter_exp_token(token)
    if not exp:
        return False
    # Retorna True se o tempo restante for maior que a margem
    return (exp - time.time()) > margem_segundos

def carregar_refresh_token() -> str:
    """Carrega o refresh token das variáveis de ambiente ou do arquivo."""
    refresh_token = os.getenv("SIGA_REFRESH_TOKEN", "").strip()
    if refresh_token:
        return refresh_token.strip().strip('"').strip("'").strip(',').strip()

    if REFRESH_TOKEN_FILE.exists():
        raw_token = REFRESH_TOKEN_FILE.read_text(encoding="utf-8")
        return raw_token.strip().strip('"').strip("'").strip(',').strip()

    raise RuntimeError(
        f"Refresh token não encontrado. Salve o token em {REFRESH_TOKEN_FILE} ou defina SIGA_REFRESH_TOKEN."
    )

def realizar_refresh(refresh_token: str) -> tuple[str, str]:
    """Faz a requisição de renovação de token na API da SEFAZ."""
    payload = {
        "grant_type": "refresh_token",
        "client_id": "painelind-frontend",
        "refresh_token": refresh_token,
    }

    response = requests.post(
        REQUEST_URL,
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=30,
    )
    response.raise_for_status()

    data = response.json()
    token = data.get("access_token")
    novo_refresh_token = data.get("refresh_token", refresh_token)

    if not token:
        raise ValueError("A API não retornou o access_token na renovação.")

    return token, novo_refresh_token

def obter_token_valido() -> str:
    """Retorna um token válido. Se necessário, renova-o automaticamente."""
    # 1. Tentar ler o access_token atual
    token = ""
    if TOKEN_FILE.exists():
        raw_token = TOKEN_FILE.read_text(encoding="utf-8")
        token = raw_token.strip().strip('"').strip("'").strip(',').strip()

    # 2. Se o token for válido, retorna imediatamente
    if token and token_valido(token):
        return token

    print("Token de acesso expirado ou inexistente. Renovando com o Refresh Token...")

    # 3. Tentar renovar
    try:
        refresh_token = carregar_refresh_token()
        novo_token, novo_refresh_token = realizar_refresh(refresh_token)

        # Salvar os novos tokens em arquivo
        TOKEN_FILE.write_text(novo_token, encoding="utf-8")
        REFRESH_TOKEN_FILE.write_text(novo_refresh_token, encoding="utf-8")
        print("Tokens atualizados com sucesso!")
        return novo_token

    except requests.exceptions.HTTPError as exc:
        if exc.response is not None and exc.response.status_code == 400:
            try:
                data = exc.response.json()
                if data.get("error") == "invalid_grant":
                    print(
                        f"\n[ERRO FATAL] O Refresh Token expirou ou é inválido.\n"
                        f"Detalhes da API: {data.get('error_description', '')}\n"
                        f"Por favor, faça login manual no portal SIGA (https://siga.sefaz.ce.gov.br) e salve o novo refresh token em:\n"
                        f"  {REFRESH_TOKEN_FILE}\n"
                    )
            except Exception:
                pass
        raise
