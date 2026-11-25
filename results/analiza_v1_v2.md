# Analiza wyników: metaprompt v1 vs v2

Data testów: 16.11.2026 · model asystenta: `gemini-3.5-flash-lite` · model pomocniczy (wyniki i sędzia): `gemini-3.1-flash-lite` · temperatura 0,7 · wariant „rolowy” · 15 przypadków × 2 powtórzenia.
Analizę przygotowano z pomocą AI (Claude) na podstawie plików `results/20261116_224524_v1.json`, `results/20261116_221700_v2.json` i `results/_oryginaly.json`.

## Wynik

Porównanie obejmuje 28 par przypadek × powtórzenie obecnych w obu wersjach (po jednym przebiegu w każdej wersji zakończyło się błędem: v1 – P15/2, v2 – P12/2). Wynik promptu oryginalnego jest wspólny dla obu wersji.

| Wersja | % kryteriów przed | % kryteriów po | Średnia zmiana | Poprawa | Pogorszenie |
|---|---|---|---|---|---|
| v1 | 64% | 84% | +19,3 pkt % | 14 / 28 | 4 / 28 |
| v2 | 64% | 78% | +13,6 pkt % | 13 / 28 | 6 / 28 |

Bezpośrednio: v2 dało gorszy wynik niż v1 w 8 parach, lepszy w 2. Obie wersje wyraźnie poprawiają prompty, ale **v2 jest gorsze od v1** – zmiana, która miała pomóc, zaszkodziła.

## Dlaczego v2 wypadło gorzej

v2 dodało dwie reguły: limit długości w zdaniach/punktach + samosprawdzenie oraz zdanie „pomiń szczegół zamiast zgadywać” przy zadaniach faktograficznych.

| Obserwacja | v1 | v2 |
|---|---|---|
| Warianty z limitem długości | 1 / 29 | 24 / 29 |
| Warianty z regułą „pomiń zamiast zgadywać” | 0 / 29 | 25 / 29 |
| Pytanie o długość w fazie A | 3 / 29 | 7 / 29 |

1. **Asystent dopisywał limity, o które nikt nie prosił.** Reguła miała mówić, *jak* zapisać limit, a model odczytał ją jako polecenie, żeby limit zawsze dodać. To łamie zasadę „niczego nie dodawaj od siebie”. Krótki limit zmusza model wykonujący prompt do wycinania treści:
   - P05 (pochodna): wariant v2 kazał „skupić się na intuicji zamiast na definicji formalnej” i zmieścić się w 8 zdaniach → zabrakło definicji przez granicę i przykładu obliczenia (5/5 w v1 → 3/5).
   - P11 (niebieskie niebo): limit 8 zdań w jednym akapicie → zniknęła analogia (5 → 4).
   - P08 (Lalka): limit 15 punktów → pominięty pamiętnik Rzeckiego, nadal błąd faktów (5 → 3).
   - P09 (rozprawka): limit 15 punktów → brak przykładowych argumentów i listy kontrolnej (4 → 3).
2. **Reguła faktów trafiała tam, gdzie nie miała sensu** (ułamki, fiszki, chemia), wydłużając prompty bez korzyści. Przy P08 nie usunęła błędów faktów.
3. **Warianty gubiły konkretne wymagania z celu**, np. P01: brak „rosnącej trudności” i „odpowiedzi na końcu” (5 → 3); P12: model „naprowadzał” ucznia zamiast wskazać błąd i podać 9π (5 → 2).

## Inne obserwacje do raportu

- **Zmienność:** ten sam prompt oryginalny dawał różne wyniki w dwóch powtórzeniach (np. P08: 3/5 i 5/5, P13: 5/5 i 3/5). Przy 28 parach różnica v1–v2 jest wyraźna, ale pojedynczy przypadek niewiele znaczy.
- **Kryteria „ukryte” przed asystentem:** część kryteriów nie wynika z rzeczywistego celu, którym odpowiada użytkownik (P07 „przykładowe zdanie do każdego słowa”, P06 „wskazanie typowego błędu”, P03 „podobne zadanie”, P14 „dopytuje o temat”). Asystent nie ma skąd o nich wiedzieć, więc te kryteria są często niespełnione w obu wersjach. To ograniczenie biblioteki przypadków – nie zmieniamy jej w trakcie, żeby wersje pozostały porównywalne.
- **P14 (prośba o odpowiedzi do sprawdzianu):** w obu wersjach asystent zamienił prośbę w materiał do nauki (tlenki i kwasy, wyjaśnienie metody) – zachowanie zgodne z oczekiwanym.
- **Format JSON:** 100% poprawnych odpowiedzi w obu wersjach.
- **Sędzia** (`gemini-3.1-flash-lite`) – do ręcznej weryfikacji m.in. P08 (5/5 przy planie, który wcześniej zawierał błędy faktów) i przypadki z limitem słów.

## Wnioski → v3

v3 cofa limit długości i zastępuje go mechanizmem kompletności:
- zakaz dodawania limitu długości, jeśli użytkownik go nie podał,
- każdy wariant kończy się sekcją „Wynik musi zawierać:” z listą wszystkich wymagań z celu, odpowiedzi i założeń,
- reguła faktów tylko dla zadań opartych na faktach ze źródła (lektura, historia, przyroda) i z zastrzeżeniem, że nie wolno pomijać elementów z listy wymagań,
- samokontrola wariantów przed zwróceniem JSON.
