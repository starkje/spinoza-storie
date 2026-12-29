from genera import pulisci, pubblicabile, seleziona, separa_autore, tipografia

def b(t, **k): return {"id": "1", "testo": t, **k}

def test_filtri():
    assert pubblicabile(b("Una battuta abbastanza lunga."))
    assert not pubblicabile(b("@tizio una risposta abbastanza lunga"))
    assert not pubblicabile(b("RT @tizio: una battuta abbastanza lunga"))
    assert not pubblicabile(b("Leggi il nuovo post del blog https://t.co/abc"))
    assert not pubblicabile(b("Una battuta con la sua foto.", media=True))

def test_pulisci():
    assert pulisci("Tizio  e Caio\n\n\n\n") == "Tizio e Caio"

def test_doppioni():
    assert len(seleziona([b("Governo, è caduto il vaso."), b("Governo: è caduto il vaso")])) == 1

def test_tipografia():
    assert tipografia("""L'ha detto: "Perche' no?" """) == "L’ha detto: “Perche’ no?” "

def test_autore():
    assert separa_autore("Una battuta. \n\n[Xanax]") == ("Una battuta.", "xanax")
    assert separa_autore("Una battuta. ['lfoda]") == ("Una battuta.", "'lfoda")
    assert separa_autore("Una battuta. [autore: ibico]")[1] == "ibico"
    assert separa_autore("Una battuta senza firma.") == ("Una battuta senza firma.", "")
    assert separa_autore("Prima parte. [1/5]")[1] == ""
    assert not pubblicabile(b("Prima parte di un thread. [1/5]"))

def test_doppione_con_e_senza_firma():
    assert len(seleziona([b("Una battuta qualsiasi. [xanax]"), b("Una battuta qualsiasi.")])) == 1
