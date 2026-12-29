"""Un giro dell'automazione, in due tempi (in mezzo le immagini vanno messe online).

python automatico.py prepara    legge Bluesky, crea le immagini, le mette in coda
python automatico.py pubblica   pubblica la coda; senza PUBBLICA=si si fa solo una prova
"""
import json, os, pathlib, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import facebook, genera, instagram, leggi_bluesky

QUI = pathlib.Path(__file__).parent
STATO = QUI / "stato.json"
CONFIG = json.loads((QUI / "config.json").read_text())


def ore_da(data, adesso):
    return (adesso - datetime.fromisoformat(data.replace("Z", "+00:00"))) / timedelta(hours=1)


def prepara(stato):
    """Aggiorna `stato` e restituisce le battute nuove da disegnare."""
    primo_giro = not stato["visti"]
    letti = [b for b in leggi_bluesky.leggi() if b["id"] not in stato["visti"]]
    stato["visti"] = (stato["visti"] + [b["id"] for b in letti])[-1000:]
    if primo_giro:
        letti = []  # si parte da adesso, senza ripescare l'arretrato
    nuove = genera.seleziona(letti)

    for coda in ("coda", "coda_fb"):
        stato[coda] += [{**b, "tentativi": 0} for b in nuove]
    return nuove


def pubblica(stato, adesso, davvero, base_url, solo="", fb=False):
    """`solo`: id di una battuta da pubblicare anche se l'automazione è spenta. `fb`: la Pagina, con coda e conteggio suoi."""
    coda, conto = ("coda_fb", "storie_fb") if fb else ("coda", "storie_oggi")
    resto, fatte, perse = [], 0, []
    oggi = adesso.astimezone(ZoneInfo("Europe/Rome")).date().isoformat()
    if stato[conto][:1] != [oggi]:
        stato[conto] = [oggi, 0]
    for v in stato[coda]:
        nome = f"{v['id']}-storia" + (" (facebook)" if fb else "")
        if ore_da(v["data"], adesso) > CONFIG["ore_massime_storia"]:
            print("scaduta", nome)
            continue
        if stato[conto][1] >= CONFIG["massimo_storie_al_giorno"]:
            print("oltre il tetto giornaliero", nome)
            continue
        if not davvero and v["id"] != solo:
            print("prova, non pubblicata:", nome)
            continue
        if fatte >= CONFIG["massimo_per_giro"]:
            resto.append(v)
            continue
        fatte += 1
        try:
            if fb:
                facebook.pubblica_storia(QUI / "immagini" / f"{v['id']}-storia.mp4")
            else:
                instagram.pubblica_storia(f"{base_url}/{v['id']}-storia.mp4")
            print("pubblicata", nome)
            stato[conto][1] += 1
        except instagram.EsitoIncerto as e:
            print("::warning::da controllare a mano", nome, e)
            stato[conto][1] += 1
            perse.append(nome)
        except Exception as e:
            v["tentativi"] += 1
            print("::warning::non riuscita", nome, e)
            if v["tentativi"] < 3:
                resto.append(v)
            else:
                perse.append(nome)
    stato[coda] = resto
    return perse


def main(azione):
    stato = json.loads(STATO.read_text()) if STATO.exists() else {}
    for k in ("visti", "coda", "storie_oggi", "coda_fb", "storie_fb"):
        stato.setdefault(k, [])
    adesso, perse = datetime.now(timezone.utc), []
    try:
        if azione == "prepara":
            nuove = prepara(stato)
            if nuove:
                # anche il formato post, pronto da pubblicare a mano
                genera.genera(nuove, QUI / "immagini")
            print(len(nuove), "storie in coda")
        else:
            davvero = os.environ.get("PUBBLICA") == "si"
            perse = pubblica(stato, adesso, davvero, os.environ.get("BASE_URL", ""), os.environ.get("SOLO", ""))
            perse += pubblica(stato, adesso, davvero and facebook.attivo(), "", fb=True)
    except Exception:
        if azione == "prepara":
            raise  # stato non salvato: il prossimo giro rilegge gli stessi post
        STATO.write_text(json.dumps(stato, ensure_ascii=False, indent=1))
        raise
    STATO.write_text(json.dumps(stato, ensure_ascii=False, indent=1))
    if perse:  # il giro risulta fallito, così GitHub avvisa per email
        sys.exit("::error::Storie non uscite: " + ", ".join(perse))


if __name__ == "__main__":
    if sys.argv[1:] not in (["prepara"], ["pubblica"]):
        sys.exit(__doc__)
    main(sys.argv[1])
