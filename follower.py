"""Registra il numero di follower di @spinozait. Sola lettura su Instagram: non pubblica nulla.

python follower.py follower.csv    aggiunge (o aggiorna) la riga di oggi
"""
import csv, os, pathlib, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from instagram import chiama

CAMPI = ["data", "ora_utc", "follower", "post"]


def aggiorna(righe, nuova):
    """Una sola riga al giorno: l'ultima lettura sostituisce le precedenti."""
    return sorted([r for r in righe if r["data"] != nuova["data"]] + [nuova], key=lambda r: r["data"])


def dettagli(ig, adesso):
    """Seguiti e persi negli ultimi 3 giorni, se il token ha il permesso per le statistiche."""
    r = chiama("GET", ig + "/insights", metric="follows_and_unfollows", period="day", metric_type="total_value",
               breakdown="follow_type", since=int((adesso - timedelta(days=3)).timestamp()), until=int(adesso.timestamp()))
    return r["data"]


def main(percorso):
    ig, adesso = os.environ["IG_USER_ID"], datetime.now(timezone.utc)
    r = chiama("GET", ig, fields="username,followers_count,media_count")
    nuova = {"data": adesso.astimezone(ZoneInfo("Europe/Rome")).date().isoformat(), "ora_utc": adesso.strftime("%H:%M"),
             "follower": str(r["followers_count"]), "post": str(r["media_count"])}
    print(f"::notice::@{r['username']}", nuova)
    f = pathlib.Path(percorso)
    righe = list(csv.DictReader(f.open())) if f.exists() else []
    with f.open("w", newline="") as out:
        w = csv.DictWriter(out, CAMPI, lineterminator="\n")
        w.writeheader()
        w.writerows(aggiorna(righe, nuova))
    try:
        print("::notice::Seguiti e persi:", dettagli(ig, adesso))
    except Exception as e:
        print("::notice::Seguiti e persi non disponibili.", e)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
