# boatsync-social

Automatisches Posten für den Instagram-Account von boatsync.

- `content/posts.json`: Beiträge (Folien, Caption, Termin in UTC)
- `tools/build.js`: erzeugt daraus die Bilder in `docs/m/` und `schedule.json` (`node tools/build.js`, braucht Playwright)
- `docs/`: wird über GitHub Pages öffentlich bereitgestellt, Instagram lädt die Medien von dort
- `scripts/post.py`: postet fällige Beiträge (Instagram API mit Instagram-Login), nur Python-Standardbibliothek
- `scripts/refresh_token.py`: verlängert den Token
- `.github/workflows/post.yml`: stündlich, postet höchstens einen fälligen Beitrag pro Lauf
- `.github/workflows/refresh-token.yml`: montags, erneuert den Token und schreibt ihn ins Secret

Einrichtung: siehe [ANLEITUNG.md](ANLEITUNG.md).
