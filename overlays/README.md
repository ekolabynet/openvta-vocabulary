# Nakładki (tier local)

Jedna nakładka = jeden zespół albo projekt: `overlays/<nazwa>/entries.tsv`, schemat jak `vocabulary/entries.tsv`,
`tier` = `local`, `entry_id` = `<nazwa>0001…`. Nazwa: małe litery, cyfry, `_`.

Zakłada ją i uzupełnia `tools/apply_decisions.py` (decyzja `accept_local:<nazwa>`). Słownik zespołu:
`python3 tools/build_outputs.py --out dist --overlay overlays/<nazwa>/entries.tsv --name openvta_dictionary_<nazwa>`.

Wpisy prywatne (tier private) nie trafiają do repozytorium — zostają w `openvta_dictionary` na telefonie wykonawcy.
