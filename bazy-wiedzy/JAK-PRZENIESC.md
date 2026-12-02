# Jak przenieść ten katalog do repo `bazy-wiedzy`

Ten katalog nie jest częścią strony BPMN/Camunda (Astro go nie buduje). To gotowa zawartość
nowego repo `bazy-wiedzy`, które poda spis baz pod adresem
https://kanthakdominik.github.io/bazy-wiedzy/.

1. Utwórz na GitHubie publiczne repo `kanthakdominik/bazy-wiedzy` (puste, bez README).
2. Skopiuj zawartość tego katalogu i wypchnij:

   ```bash
   git clone https://github.com/kanthakdominik/bazy-wiedzy.git
   cp kanthakdominik.github.io/bazy-wiedzy/index.html kanthakdominik.github.io/bazy-wiedzy/README.md bazy-wiedzy/
   cd bazy-wiedzy
   git add . && git commit -m "Spis baz wiedzy" && git push
   ```

3. W repo `bazy-wiedzy`: Settings → Pages → Source: „Deploy from a branch”, `main`, `/ (root)`.
4. Po pierwszym wdrożeniu usuń ten katalog z `kanthakdominik.github.io`.
