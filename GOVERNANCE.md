# Zasady: skąd się biorą wpisy i jak awansują

## Droga wpisu

```
teren (prywatny)  →  zwrot  →  harvest.py  →  ocena (AI + kurator)  →  decyzja  →  PR  →  nowa wersja
   działa od razu      dane.gpkg   klasy mechaniczne   znaczenie, kotwice   apply_decisions.py   CI
```

1. **Prywatny.** Wykonawca dopisuje skrót w wtyczce (zakładka Słownik). Wpis ma status „new”, źródło „teren”,
   identyfikator wykonawcy i od razu się rozwija. Nic więcej nie trzeba.
2. **Zbiórka.** Po zwrocie `tools/harvest.py` czyta skróty z terenu i podpowiedzi zmienione przez wykonawców.
   Klasyfikuje mechanicznie: jest, alias, wariant (ta sama sygnatura), nowa forma pojęcia, takson, opisowe.
   Liczy użycia w opisach drzew i wykonawców.
3. **Ocena znaczenia.** Tylko klasy „opisowe”, „nowa forma” i „takson” wymagają myślenia. AI proponuje: czy to inne
   brzmienie istniejącego pojęcia (z listy najbliższych), a jeśli nowe — organ, rolę w łańcuchu, sprawcę i skutek.
   **AI proponuje, kurator decyduje.** Propozycja AI trafia do `decision_note`, nie do słownictwa.
4. **Decyzja** w kolumnie `decision`: `accept_core`, `propose_core`, `accept_local:<nakładka>`, `keep_private`, `reject`.
   `tools/apply_decisions.py` wpisuje ją do rdzenia albo nakładki; drugi przebieg nic nie dopisuje.
5. **PR**: CI uruchamia kontrolę, test „v1.7 nie zgubiony” i test zbiórki. Scalony PR = nowa wersja (CHANGELOG).

## Kryteria awansu do rdzenia [R — propozycja do przyjęcia]

- pojęcie zakotwiczone: organ/strefa, rola w łańcuchu; sprawca — jeśli jest; skutek — reguła zał. 5 albo „tylko opis”;
- używane przez co najmniej dwóch wykonawców albo w co najmniej dwóch projektach;
- skrót wolny w rdzeniu albo świadomie dzielony (Gboard pokaże wybór);
- takson z dokładnym dopasowaniem w GBIF Backbone (albo uzasadnienie, dlaczego nie).

## Twarde reguły

- **Wpisów się nie kasuje.** Wycofany dostaje `status deprecated` i `replaced_by` (albo `none`) — stare opisy
  w MoDrzew i korpusach używają starych brzmień.
- **Pojęcie, które zmienia grupę zał. 5**, wchodzi razem z regułą w `mappings/` i z testem zgodności silnika wtyczki
  z konwerterem. Bez tego jest tylko opisowe.
- `entry_id` jest stały. Rdzeń: `e0001…`; nakładka: `<nazwa>0001…`.
- Kolumny `engine_tags` i `organ` liczy silnik; ręcznie się ich nie poprawia (`validate.py --fix`).

## Wersje

`MAJOR.MINOR.PATCH`: PATCH — definicje, uwagi, klucze GBIF; MINOR — nowe wpisy, wycofania z następcą;
MAJOR — zmiana pojęć albo profilu, która zmienia wynik konwertera dla istniejących opisów.

## Kurator

Do decyzji: Piotr albo grupa kuratorów. Do ustalenia jest też, czy dla nakładek wystarczy zgoda zespołu, którego dotyczą.
