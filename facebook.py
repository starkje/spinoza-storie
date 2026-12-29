"""Pubblica una storia video sulla Pagina Facebook (serve FB_TOKEN, altrimenti è spento)."""
import json, os, pathlib, sys, time, urllib.error, urllib.request

from instagram import EsitoIncerto, chiama


def attivo():
    return bool(os.environ.get("FB_TOKEN"))


def token_pagina():
    """Il token della Pagina si ricava ogni volta da quello dell'utente di sistema."""
    return chiama("GET", os.environ["FB_PAGE_ID"], token=os.environ["FB_TOKEN"], fields="access_token")["access_token"]


def pubblica_storia(file, attesa=5):
    pagina, token = os.environ["FB_PAGE_ID"], token_pagina()
    inizio = chiama("POST", f"{pagina}/video_stories", token=token, upload_phase="start")
    dati = pathlib.Path(file).read_bytes()
    r = urllib.request.Request(inizio["upload_url"], data=dati, method="POST", headers={
        "Authorization": "OAuth " + token, "offset": "0", "file_size": str(len(dati)),
        "Content-Type": "application/octet-stream"})
    try:
        with urllib.request.urlopen(r, timeout=120) as risposta:
            if not json.load(risposta).get("success"):
                raise RuntimeError("Facebook non ha ricevuto il video")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Caricamento su Facebook rifiutato ({e.code})") from None
    try:
        return chiama("POST", f"{pagina}/video_stories", token=token, video_id=inizio["video_id"], upload_phase="finish")["post_id"]
    except Exception as e:
        raise EsitoIncerto(str(e)) from e


def verifica():
    if not attivo():
        print("::notice::Facebook spento: FB_TOKEN non impostato")
        return
    try:
        token = token_pagina()
        nome = chiama("GET", os.environ["FB_PAGE_ID"], token=token, fields="name")["name"]
        storie = chiama("GET", os.environ["FB_PAGE_ID"] + "/stories", token=token)["data"]
    except Exception as e:
        sys.exit(f"::error::Il token di Facebook non funziona. {e}")
    print(f"::notice::Token valido per la Pagina {nome}. Storie:", [(s.get("status"), s.get("media_type"), s.get("url")) for s in storie[:6]])


if __name__ == "__main__":
    verifica()
