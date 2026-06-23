from time import sleep
from auth import obter_token_valido, REFRESH_INTERVAL_SECONDS

def main() -> None:
    print("Iniciando daemon de atualização contínua de token...")
    while True:
        try:
            obter_token_valido()
        except Exception as exc:
            print(f"Erro no daemon de token: {exc}")
            # Se ocorrer um erro no refresh token, paramos o loop
            break
        sleep(REFRESH_INTERVAL_SECONDS)

if __name__ == "__main__":
    main()
