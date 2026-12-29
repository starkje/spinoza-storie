"""Trasforma le battute di Spinoza in post (JPEG) e storie (video fermi e muti).

Uso: python genera.py battute.json cartella_uscita
battute.json: [{"id": "...", "testo": "...", "data": "2026-12-28", "media": false}]
"""
import json, os, pathlib, re, subprocess, sys, unicodedata
import imageio_ffmpeg
from playwright.sync_api import sync_playwright

QUI = pathlib.Path(__file__).parent
CONFIG = json.loads((QUI / "config.json").read_text())
FORMATI = {"post": (1080, 1350), "storia": (1080, 1920)}


def pulisci(testo):
    """Toglie gli spazi superflui, conserva gli a capo."""
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", testo)).strip()


def separa_autore(testo):
    """Divide "battuta [autore]" in (battuta, autore minuscolo).

    La firma sta tra quadre in fondo al post; [1/5] numera i thread e non lo è.
    """
    m = re.search(r"\s*\[([^\[\]\n]+)\]$", testo)
    if not m or re.fullmatch(r"\d+/\d*", m[1].strip()):
        return testo, ""
    autore = re.sub(r"^autore:\s*", "", m[1].strip().lower())
    return testo[:m.start()].rstrip(), autore


def tipografia(testo):
    """Apostrofi e virgolette curvi, come sul blog."""
    testo = re.sub(r'"([^"\n]+)"', r"“\1”", testo)
    return re.sub(r"(?<=\w)'", "’", testo)


def pubblicabile(b):
    """Solo battute autonome: niente risposte, retweet, thread, link o post con foto."""
    t = b["testo"]
    if b.get("media") or t.startswith(("@", "RT @")):
        return False
    if re.search(r"https?://", t) or re.search(r"\[\d+/\d*\]\s*$", t):
        return False
    return 15 <= len(separa_autore(pulisci(t))[0]) <= 400


def impronta(testo):
    """Chiave per riconoscere la stessa battuta ripubblicata."""
    t = unicodedata.normalize("NFKD", separa_autore(pulisci(testo))[0].lower())
    return re.sub(r"[^a-z0-9]", "", t)


def seleziona(battute):
    viste, scelte = set(), []
    for b in battute:
        k = impronta(b["testo"])
        if pubblicabile(b) and k not in viste:
            viste.add(k)
            scelte.append(b)
    return scelte


def video(png, mp4, secondi):
    """Un'immagine ferma per `secondi`: Instagram non fa scegliere la durata delle storie immagine."""
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error",
        "-loop", "1", "-framerate", "30", "-i", str(png),
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", str(secondi),  # audio muto
        "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-c:v", "libx264", "-preset", "slow", "-tune", "stillimage", "-crf", "12",
        "-g", "150", "-bf", "0", "-flags", "+cgop", "-colorspace", "bt709",
        "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709",
        "-use_editlist", "0", "-movflags", "+faststart", str(mp4)], check=True)


def genera(battute, uscita):
    uscita = pathlib.Path(uscita)
    uscita.mkdir(parents=True, exist_ok=True)
    modello = (QUI / "tema" / "modello.html").as_uri()
    fatti = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        for formato, (w, h) in FORMATI.items():
            pagina = browser.new_page(viewport={"width": w, "height": h})
            pagina.goto(modello)
            for b in battute:
                testo, autore = separa_autore(pulisci(b["testo"]))
                ok = pagina.evaluate("d => componi(d)", {**b, "testo": tipografia(testo), "autore": tipografia(autore), "formato": formato})
                if not ok:
                    raise RuntimeError(f"Testo o autore di {b['id']} non entrano nel formato {formato}")
                if formato == "storia":
                    f = uscita / f"{b['id']}-storia.mp4"
                    png = f.with_suffix(".png")
                    pagina.screenshot(path=str(png))
                    video(png, f, CONFIG["secondi_storia"])
                    png.unlink()
                else:
                    f = uscita / f"{b['id']}-post.jpg"
                    pagina.screenshot(path=str(f), type="jpeg", quality=93)
                fatti.append(f)
        browser.close()
    return fatti


if __name__ == "__main__":
    tutte = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    scelte = seleziona(tutte)
    print(f"{len(scelte)} battute su {len(tutte)}")
    for f in genera(scelte, sys.argv[2]):
        print(f)
