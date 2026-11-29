# Einrichtung: automatisches Posten auf Instagram

Einmalig, etwa 30 Minuten. Danach läuft alles von selbst: GitHub postet nach Zeitplan und erneuert den Instagram-Token jede Woche. Geht etwas schief, bekommst du eine Mail von GitHub.

Was du brauchst: das Instagram-Konto, ein Facebook-Konto (nur für den Entwicklerzugang bei Meta) und dein GitHub-Konto.

---

## Teil A: Instagram-Konto (5 Min.)

1. Instagram-Konto **@boatsync** anlegen (oder ein vorhandenes nehmen).
2. In der Instagram-App: **Einstellungen › Kontoart und Tools › Zu professionellem Konto wechseln**.
3. **Business** wählen, Kategorie z. B. „App-Seite“ oder „Software“. Eine Facebook-Seite brauchst du nicht, den Schritt kannst du überspringen.
4. Profil füllen: Profilbild = App-Symbol, Bio z. B. *„Apps for sailors and boat owners. Built on board, tested at sea.“*, Link: `https://boatsync.cloud`.

## Teil B: Meta-App und Token (15 Min.)

5. Öffne **developers.facebook.com**, melde dich mit Facebook an und bestätige beim ersten Mal das Entwicklerkonto (Telefonnummer).
6. **Meine Apps › App erstellen**.
   - Name: `boatsync poster`
   - Anwendungsfall: **„Nachrichten und Inhalte auf Instagram verwalten“** (englisch: *Manage messaging & content on Instagram*)
   - Business-Portfolio: keins nötig, überspringen
7. In der App links: **Instagram › API-Einrichtung mit Instagram-Login** (*API setup with Instagram login*).
8. Schritt **„Zugriffsschlüssel generieren“** (*Generate access tokens*): **Konto hinzufügen**, mit @boatsync anmelden, alle Berechtigungen erlauben.
   - Fragt Meta nach einer Tester-Rolle: unter **App-Rollen › Rollen › Personen hinzufügen › Instagram-Tester** @boatsync eintragen. Dann in Instagram (Web) unter **Einstellungen › Apps und Websites › Tester-Einladungen** annehmen und Schritt 8 wiederholen.
9. Neben dem Konto auf **Token generieren** klicken und den langen Token kopieren. **Nirgends speichern außer in Schritt 13**, er ist wie ein Passwort.

Die App bleibt im Entwicklungsmodus. Das reicht, weil sie nur auf dein eigenes Konto postet. Eine App-Prüfung durch Meta ist nicht nötig.

## Teil C: GitHub (10 Min.)

10. Auf github.com ein neues Repository anlegen: Name **`boatsync-social`** (angelegt als yachttechnik-pinck/boatsync-social), **Public** (nötig, damit Instagram die Bilder abrufen kann; Tokens liegen nie im Repo), ohne README. **Dann mir Bescheid geben**, ich lade alles hoch.
11. Nach meinem Upload: **Settings › Pages** › Source „Deploy from a branch“ › Branch **main**, Ordner **/docs** › Save.
12. Persönlichen Token für die Token-Erneuerung anlegen: **github.com/settings/personal-access-tokens/new**
    - Name: `boatsync-social secrets`
    - Ablauf: längste mögliche Laufzeit (Kalendererinnerung für die Verlängerung setzen)
    - Repository access: **Only select repositories › boatsync-social**
    - Permissions › Repository › **Secrets: Read and write**
    - Generate, Token kopieren
13. Im Repo: **Settings › Secrets and variables › Actions › New repository secret**, viermal:
    - `IG_ACCESS_TOKEN` = Token aus Schritt 9
    - `GH_SECRETS_TOKEN` = Token aus Schritt 12
    - `META_APP_ID` = App-ID (Meta-App › **App-Einstellungen › Allgemein**)
    - `META_APP_SECRET` = App-Geheimcode, ebenda (auf **Anzeigen** klicken)
14. Test im Tab **Actions**:
    - **„Token prüfen“ › Run workflow**. Zeigt, ob das Instagram-Konto gefunden wird und wann der Token abläuft. Danach mir Bescheid geben, ich lese das Ergebnis.
    - **„Instagram posten“ › Run workflow**, Haken bei *Nur testen*, Start. Muss grün werden.
    - **„Instagram-Token erneuern“ › Run workflow**. Muss grün werden.

Fertig. Der erste Beitrag geht laut Zeitplan am **Di, 08.12.2026, 19 Uhr** raus.

---

## Gut zu wissen

- **Zeitplan:** `schedule.json`. Gepostete Beiträge stehen in `posted.json`, nichts wird doppelt gepostet. GitHub startet geplante Läufe manchmal bis zu 30 Minuten später.
- **Sofort posten:** Actions › „Instagram posten“ › Run workflow › ID eintragen (z. B. `p01-intro`).
- **Mail bei Fehler:** kommt von GitHub. Häufigste Ursache: Token ungültig, etwa nach einer Passwortänderung bei Instagram. Dann Schritt 9 und 13 (`IG_ACCESS_TOKEN`) wiederholen.
- **Neue Beiträge:** sag mir Bescheid, ich erzeuge sie und lade sie hoch.
