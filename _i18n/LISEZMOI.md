# Versions anglaise et espagnole

Les pages françaises sont la source. Les dossiers `en/` et `es/` et les fichiers `assets/croquis.en.js` / `assets/croquis.es.js` sont générés : ne pas les modifier à la main.

Après une modification du français :
1. `python3 _i18n/extract.py` (met à jour la liste des phrases)
2. ajouter les nouvelles phrases dans `tr_en.py` et `tr_es.py`
3. `python3 _i18n/build.py` (le script liste les phrases sans traduction)
