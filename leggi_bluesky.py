"""Legge le battute dal profilo Bluesky di Spinoza (pubblico: gratis e senza chiavi).

Uso a mano: python leggi_bluesky.py battute.json [quanti]
"""
import json, sys, urllib.parse, urllib.request

API = "https://public.api.bsky.app/xrpc/app.bsky.feed."
PROFILO = "spinozait.bsky.social"


def chiama(metodo, **parametri):
    url = API + metodo + "?" + urllib.parse.urlencode(parametri)
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


def ha_link(record):
    return any(f["$type"].endswith("#link") for x in record.get("facets", []) for f in x["features"])


def leggi(quanti=50):
    """Ultimi post del profilo, dal più vecchio, senza risposte e repost."""
    feed = chiama("getAuthorFeed", actor=PROFILO, filter="posts_no_replies", limit=quanti)["feed"]
    return [{
        "id": x["post"]["uri"].rsplit("/", 1)[-1],
        "testo": x["post"]["record"]["text"],
        "data": x["post"]["record"]["createdAt"],
        "media": "embed" in x["post"] or ha_link(x["post"]["record"]),
    } for x in reversed(feed) if "reason" not in x]


if __name__ == "__main__":
    battute = leggi(int(sys.argv[2]) if len(sys.argv) > 2 else 50)
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(battute, f, ensure_ascii=False, indent=1)
    print(len(battute), "post letti")
