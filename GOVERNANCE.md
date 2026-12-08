# Zasady

## Cztery założenia

1. **Zespół pracuje według swoich nawyków.** Jego skróty i frazy zostają. W słowniku zespołu jego brzmienie ma
   pierwszeństwo przed brzmieniem rdzenia.
2. **Zespół korzysta z integracji i wiedzy OpenVTA.** Brzmienie zespołu powiązane z pojęciem rdzenia dostaje
   wszystko, co rdzeń o tym pojęciu wie: literę i oś OpenVTAgramu, strefę i rolę w szkielecie, regułę zał. 5,
   takson GBIF, podpowiedzi w WorkField.
3. **Rdzeń korzysta z dopływu od zespołów.** Pojęcia potrzebne w różnych sytuacjach (faza drzewostanu, forma uprawy
   i zagospodarowania, ukształtowanie terenu, dominujące procesy biologiczne i antropogeniczne) trafiają do rdzenia
   jako propozycje. Pojęcie zbieżne u kilku zespołów to kandydat na nowy węzeł szkieletu.
4. **Pojęcia uniwersalne są stabilne** i zakotwiczone w OpenVTAgramie i szkielecie biologicznym. Brzmień przybywa,
   pojęcia zmieniają się rzadko i z wersją MAJOR.

Kolejność wzbogacania jest dowolna: zespół może najpierw mieć własne pojęcie, a dopiero potem zostać powiązany
z rdzeniem; rdzeń może przyjąć pojęcie zespołu, a zespół dalej używa swojego skrótu.

## Droga zespołu

```
słownik zespołu ─► tablica konwersji ─► redundancja i kandydaci ─► decyzje ─► nakładka zespołu / rdzeń
   (bez zmian)      conversion_table.py     systematyka.md             apply_decisions.py
```

## Droga wpisu z terenu

```
teren (prywatny) ─► zwrot ─► harvest.py ─► ocena (AI + kurator) ─► apply_decisions.py ─► PR ─► wersja
```

Silnik klasyfikuje mechanicznie: jest, alias, wariant (ta sama sygnatura), nowa forma pojęcia, takson, opisowe.
**AI proponuje, kurator decyduje**: propozycja AI trafia do `decision_note`, nie do słownictwa.

## Kto zatwierdza — elastycznie

- **Rdzeń:** kuratorzy rdzenia (na start: Piotr; listę można rozszerzać).
- **Nakładka zespołu:** zespół sam decyduje, kto ją zatwierdza — sam zespół, kurator rdzenia albo oba.
- **Wpisy prywatne:** nikt; działają od razu u wykonawcy.

## Kryteria awansu do rdzenia (domyślne, do zmiany)

- pojęcie zakotwiczone: strefa i rola w łańcuchu; sprawca — jeśli jest; litera A–K albo „kontekst” (bez litery);
- używane przez co najmniej dwóch wykonawców albo w dwóch projektach lub zespołach;
- takson z dokładnym dopasowaniem w GBIF Backbone (albo uzasadnienie, dlaczego nie).

## Twarde reguły

- **Wpisów się nie kasuje.** Wycofany dostaje `deprecated` i `replaced_by` — stare opisy używają starych brzmień.
- **Pojęcie, które zmienia grupę zał. 5**, wchodzi z regułą w `mappings/` i testem zgodności silnika wtyczki z konwerterem.
- `entry_id` jest stały. Kolumny `engine_tags` i `organ` liczy silnik (`validate.py --fix`).

## Wersje

PATCH — definicje, uwagi, klucze GBIF; MINOR — nowe wpisy, wycofania z następcą, poprawki nazw;
MAJOR — zmiana pojęć albo profilu, która zmienia wynik konwertera dla istniejących opisów.
