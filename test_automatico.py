from datetime import datetime, timezone
import pytest
import automatico, facebook, instagram, leggi_bluesky

ORA = datetime(2026, 12, 29, 12, tzinfo=timezone.utc)

def b(i, testo, data="2026-12-29T11:00:00.000Z"):
    return {"id": i, "testo": testo, "data": data, "media": False}

def stato(**k):
    return {"visti": ["1"], "coda": [], "storie_oggi": [], "coda_fb": [], "storie_fb": [], **k}

@pytest.fixture
def bsky(monkeypatch):
    post = []
    monkeypatch.setattr(leggi_bluesky, "leggi", lambda: post)
    return post

def test_solo_le_nuove_e_una_volta_sola(bsky):
    bsky += [b("1", "Una battuta già vista ieri."), b("10", "Una battuta qualsiasi. [xanax]")]
    s = stato()
    assert [v["id"] for v in automatico.prepara(s)] == ["10"]
    assert automatico.prepara(s) == []

def test_primo_giro_non_ripesca_arretrati(bsky):
    bsky += [b("10", "Una battuta vecchia di ieri.")]
    s = stato(visti=[])
    assert automatico.prepara(s) == [] and s["visti"] == ["10"]

def coda(**k): return [{**b("10", "Una battuta qualsiasi. [xanax]"), "tentativi": 0, **k}]

def test_prova_non_chiama_instagram(monkeypatch):
    monkeypatch.setattr(instagram, "chiama", lambda *a, **k: pytest.fail("chiamata a Instagram"))
    automatico.pubblica(stato(coda=coda()), ORA, False, "https://e")

def finta(monkeypatch, rotta=None):
    monkeypatch.setenv("IG_USER_ID", "77")
    monkeypatch.setattr(instagram.time, "sleep", lambda s: None)
    chiamate = []
    def f(metodo, percorso, **p):
        chiamate.append((metodo, percorso, p))
        if rotta and percorso.endswith(rotta): raise OSError("rete")
        return {"id": "c1", "status_code": "FINISHED"}
    monkeypatch.setattr(instagram, "chiama", f)
    return chiamate

def test_pubblica_storia(monkeypatch):
    c = finta(monkeypatch); s = stato(coda=coda())
    automatico.pubblica(s, ORA, True, "https://e")
    assert c[0] == ("POST", "77/media", {"video_url": "https://e/10-storia.mp4", "media_type": "STORIES"})
    assert c[-1] == ("POST", "77/media_publish", {"creation_id": "c1"}) and s["coda"] == []

def test_esito_incerto_non_si_ripete_errore_prima_si(monkeypatch):
    finta(monkeypatch, "media_publish"); s = stato(coda=coda())
    assert automatico.pubblica(s, ORA, True, "https://e") == ["10-storia"] and s["coda"] == []
    finta(monkeypatch, "77/media"); s = stato(coda=coda())
    automatico.pubblica(s, ORA, True, "https://e"); assert s["coda"][0]["tentativi"] == 1

def test_storia_vecchia_scade(monkeypatch):
    c = finta(monkeypatch); s = stato(coda=coda(data="2026-12-28T10:00:00.000Z"))
    automatico.pubblica(s, ORA, True, "https://e"); assert not c and s["coda"] == []

def test_tetto_di_sei_storie_al_giorno(monkeypatch):
    c = finta(monkeypatch)
    tante = [{**coda()[0], "id": str(i)} for i in range(20, 30)]
    s = stato(coda=tante)
    for _ in range(3):
        automatico.pubblica(s, ORA, True, "https://e")
    uscite = [p["video_url"] for _, percorso, p in c if percorso == "77/media"]
    assert len(uscite) == 6 and all(u.endswith("-storia.mp4") for u in uscite)
    assert s["coda"] == [] and s["storie_oggi"] == ["2026-12-29", 6]
    s["coda"] = coda(data="2026-12-30T08:00:00Z")
    automatico.pubblica(s, ORA.replace(day=30), True, "https://e")
    assert s["storie_oggi"] == ["2026-12-30", 1]

def test_solo_una_battuta_ad_automazione_spenta(monkeypatch):
    c = finta(monkeypatch); s = stato(coda=coda() + coda(id="11"))
    automatico.pubblica(s, ORA, False, "https://e", "11")
    assert [p["video_url"] for _, x, p in c if x == "77/media"] == ["https://e/11-storia.mp4"]

def test_facebook_ha_una_coda_sua(monkeypatch):
    usciti = []
    monkeypatch.setattr(facebook, "pubblica_storia", lambda f: usciti.append(f.name))
    s = stato(coda=coda(), coda_fb=coda())
    assert automatico.pubblica(s, ORA, True, "", fb=True) == []
    assert usciti == ["10-storia.mp4"] and s["coda_fb"] == [] and len(s["coda"]) == 1
    assert s["storie_fb"] == ["2026-12-29", 1] and s["storie_oggi"] == []

def test_facebook_fallito_non_blocca_e_riprova(monkeypatch):
    def rotta(f): raise RuntimeError("no")
    monkeypatch.setattr(facebook, "pubblica_storia", rotta)
    s = stato(coda_fb=coda())
    automatico.pubblica(s, ORA, True, "", fb=True)
    assert s["coda_fb"][0]["tentativi"] == 1
