# Spinoza Storie

Legge le battute di [spinozait.bsky.social](https://bsky.app/profile/spinozait.bsky.social) e le pubblica come storie su Instagram (@spinozait).

- Gira ogni mezz'ora circa, da `.github/workflows/spinoza.yml`.
- Pubblica solo se la variabile `PUBBLICA` vale `si` (Settings > Secrets and variables > Actions > Variables). Altrimenti fa una prova.
- Il token di Instagram sta nel secret `IG_TOKEN`. Non va mai scritto in un file.
- Tetto giornaliero e scadenza delle storie: `config.json`.
- `immagini/` contiene ogni battuta in formato storia e in formato post, da pubblicare a mano.

Il carattere in `tema/` è Gelasio, con la licenza in `tema/LICENSE`.
