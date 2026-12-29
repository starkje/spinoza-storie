"""Controlli di sola lettura sul token e sull'account. Non stampa mai il token."""
import os
from instagram import chiama

IG = os.environ["IG_USER_ID"]


def prova(nome, f):
    try:
        print(nome, "->", f())
    except Exception as e:
        print(nome, "-> ERRORE", e)


def token():
    d = chiama("GET", "debug_token", input_token=os.environ["IG_TOKEN"])["data"]
    return {k: d.get(k) for k in ("type", "application", "is_valid", "expires_at", "data_access_expires_at", "scopes")} | {
        "account": [(g["scope"], IG in g.get("target_ids", [IG])) for g in d.get("granular_scopes", [])]}


prova("token", token)
prova("chi è", lambda: chiama("GET", "me", fields="id,name"))
prova("account", lambda: chiama("GET", IG, fields="username,name,media_count"))
prova("tipo", lambda: chiama("GET", IG, fields="account_type"))
prova("limite", lambda: chiama("GET", IG + "/content_publishing_limit", fields="quota_usage,config"))
prova("ultimo post", lambda: [(m["media_type"], m["timestamp"]) for m in chiama("GET", IG + "/media", fields="media_type,timestamp", limit=5)["data"]])
