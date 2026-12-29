"""Pubblica una storia su Instagram (servono IG_TOKEN e IG_USER_ID)."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

API = "https://graph.facebook.com/v25.0/"


class EsitoIncerto(Exception):
    """La pubblicazione è partita ma non se ne conosce l'esito: non va ripetuta."""


def chiama(metodo, percorso, token=None, **parametri):
    dati = urllib.parse.urlencode({**parametri, "access_token": token or os.environ["IG_TOKEN"]})
    if metodo == "GET":
        r = urllib.request.Request(API + percorso + "?" + dati)
    else:
        r = urllib.request.Request(API + percorso, data=dati.encode(), method="POST")
    try:
        with urllib.request.urlopen(r, timeout=60) as risposta:
            return json.load(risposta)
    except urllib.error.HTTPError as e:
        try:
            errore = json.load(e)["error"]
            motivo = " | ".join(str(errore[k]) for k in ("message", "error_user_title", "error_user_msg", "type", "code", "error_subcode") if k in errore)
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
    try:
        storie = chiama("GET", os.environ["IG_USER_ID"] + "/stories", fields="media_type,timestamp,permalink")["data"]
        print(f"::notice::Storie online: {len(storie)}", *[f"{x['media_type']} {x['timestamp']} {x.get('permalink')}" for x in storie])
    except Exception as e:
        print(f"::warning::Elenco delle storie non disponibile. {e}")


def carica_storia(url_video, attesa=10):
    """Fa elaborare il video a Instagram. Finché non si pubblica, non lo vede nessuno."""
    contenitore = chiama("POST", f"{os.environ['IG_USER_ID']}/media", video_url=url_video, media_type="STORIES")["id"]
    for _ in range(30):
        r = chiama("GET", contenitore, fields="status_code,status")
        if r["status_code"] == "FINISHED":
            return contenitore
        if r["status_code"] in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram ha rifiutato il video: {r.get('status', r['status_code'])}")
        time.sleep(attesa)
    raise RuntimeError("Instagram non ha finito di elaborare il video")


def pubblica_storia(url_video, attese=(30, 45, 0)):
    """Dopo un errore riprova con lo stesso contenitore, ma solo se Meta conferma che non è uscito."""
    contenitore = carica_storia(url_video)
    for attesa in attese:
        try:
            return chiama("POST", f"{os.environ['IG_USER_ID']}/media_publish", creation_id=contenitore)["id"]
        except Exception as e:
            errore = e
        time.sleep(attesa)
        try:
            esito = chiama("GET", contenitore, fields="status_code,status")
        except Exception as e:
            raise EsitoIncerto(f"{errore} (stato non leggibile: {e})") from errore
        if esito["status_code"] == "PUBLISHED":
            return contenitore
        print("::warning::pubblicazione respinta", errore, esito)
        if esito["status_code"] != "FINISHED":
            break
    raise EsitoIncerto(str(errore)) from errore


if __name__ == "__main__":
    verifica()
    if len(sys.argv) > 1 and sys.argv[1]:  # prova di elaborazione, senza pubblicare
        carica_storia(sys.argv[1])
        print("::notice::Instagram ha elaborato il video di prova. Non è stato pubblicato.")
