# Spinoza Storie

Legge le battute di [spinozait.bsky.social](https://bsky.app/profile/spinozait.bsky.social) e le pubblica come storie su Instagram (@spinozait).

- Gira ogni mezz'ora circa, da `.github/workflows/spinoza.yml`.
- **Per sospendere:** Settings > Secrets and variables > Actions > Variables, crea `PUBBLICA` con valore `no`. Per riprendere, cancellala. Le battute uscite durante la pausa non vengono recuperate.
- Ogni storia è un video fermo e muto di 15 secondi: Instagram non fa scegliere la durata delle storie immagine.
- Il token di Instagram sta nel secret `IG_TOKEN`. Non va mai scritto in un file.
- Durata, tetto giornaliero e scadenza delle storie: `config.json`.
- `immagini/` contiene ogni battuta in formato storia e in formato post, da pubblicare a mano.

Il carattere in `tema/` è Gelasio, con la licenza in `tema/LICENSE`.

`follower.yml` legge una volta al giorno il numero di follower e lo registra in `follower.csv`, sul ramo `dati-follower`. Non pubblica nulla.
