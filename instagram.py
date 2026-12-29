"""Pubblica un'immagine su Instagram (servono IG_TOKEN e IG_USER_ID)."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

API = "https://graph.facebook.com/v25.0/"


class EsitoIncerto(Exception):
    """La pubblicazione è partita ma non se ne conosce l'esito: non va ripetuta."""


def chiama(metodo, percorso, **parametri):
    dati = urllib.parse.urlencode({**parametri, "access_token": os.environ["IG_TOKEN"]})
    if metodo == "GET":
        r = urllib.request.Request(API + percorso + "?" + dati)
    else:
        r = urllib.request.Request(API + percorso, data=dati.encode(), method="POST")
    try:
        with urllib.request.urlopen(r, timeout=60) as risposta:
            return json.load(risposta)
    except urllib.error.HTTPError as e:
        try:
            motivo = json.load(e)["error"]["message"]
        except Exception:
            motivo = "nessun dettaglio"
        raise RuntimeError(f"Meta risponde {e.code}: {motivo}") from None


def verifica():
    """Controlla che il token funzioni, senza pubblicare nulla."""
    if not os.environ.get("IG_TOKEN"):
        print("::notice::IG_TOKEN non ancora impostato")
        return
    try:
        nome = chiama("GET", os.environ["IG_USER_ID"], fields="username")["username"]
    except Exception as e:
        sys.exit(f"::error::Il token non funziona. {e}")
    print(f"::notice::Token valido per @{nome}")


def pubblica(url_immagine, formato, testo, attesa=10):
    utente = os.environ["IG_USER_ID"]
    # alt_text non è ammesso nelle storie
    extra = {"media_type": "STORIES"} if formato == "storia" else {"alt_text": testo}
    contenitore = chiama("POST", f"{utente}/media", image_url=url_immagine, **extra)["id"]
    for _ in range(30):
        stato = chiama("GET", contenitore, fields="status_code")["status_code"]
        if stato == "FINISHED":
            break
        if stato in ("ERROR", "EXPIRED"):
            raise RuntimeError("Instagram ha rifiutato l'immagine: " + stato)
        time.sleep(attesa)
    else:
        raise RuntimeError("Instagram non ha finito di elaborare l'immagine")
    try:
        return chiama("POST", f"{utente}/media_publish", creation_id=contenitore)["id"]
    except Exception as e:
        raise EsitoIncerto(str(e)) from e


if __name__ == "__main__":
    verifica()
