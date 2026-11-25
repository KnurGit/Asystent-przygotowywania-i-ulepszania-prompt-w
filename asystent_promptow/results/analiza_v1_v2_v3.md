# Analiza wyników: metaprompt v1, v2 i v3

Data testów: 16–17.11.2026 · model asystenta: `gemini-3.5-flash-lite` (temp. 0,3) · model pomocniczy, czyli wyniki promptów i sędzia: `gemini-3.1-flash-lite` (temp. 0,7 / 0,0) · wariant „rolowy” · 15 przypadków × 2 powtórzenia = 30 testów na wersję.
Wynik promptu oryginalnego jest wspólny dla wszystkich wersji (`results/_oryginaly.json`). Analizę przygotowano z pomocą AI (Claude) na podstawie plików z folderu `results/`.

## Wynik

| Wersja | % kryteriów przed | % kryteriów po | Średnia zmiana | Poprawa | Pogorszenie |
|---|---|---|---|---|---|
| v1 | 65% | 85% | +19,3 pkt % | 15 / 30 | 4 / 30 |
| v2 | 65% | 77% | +12,0 pkt % | 13 / 30 | 7 / 30 |
| v3 | 65% | 79% | +14,0 pkt % | 16 / 30 | 7 / 30 |

Każda wersja wyraźnie poprawia prompty, średnio o 12–19 punktów procentowych. **Najlepsza okazała się wersja bazowa v1.** v2 pogorszyła wynik, a v3 naprawiła błąd z v2, ale nie przebiła v1.

Bezpośrednie porównanie par (ten sam przypadek i powtórzenie): v3 wypadła gorzej niż v1 w 12 parach, a lepiej w 7. W porównaniu z v2 wynik był prawie równy: 9 par gorzej, 10 lepiej.

## Co zmieniało się między wersjami i co z tego wyszło

| | v1 | v2 | v3 |
|---|---|---|---|
| Warianty z limitem długości | 1 / 29 | 24 / 29 | 0 / 30 |
| Warianty z regułą „pomiń zamiast zgadywać” | 0 / 29 | 25 / 29 | 9 / 30 |
| Warianty z listą „Wynik musi zawierać:” | – | – | 30 / 30 |
| Średnia długość poprawionego promptu (znaki) | 499 | 627 | 685 |
| Poprawny JSON | 100% | 100% | 100% |

**v2: limit długości i reguła faktów.** Model potraktował regułę „limit podawaj w zdaniach” jako polecenie, żeby limit zawsze dodać. Krótki limit zmuszał do wycinania treści. Przy P05 zabrakło definicji przez granicę i przykładu, przy P11 analogii, przy P08 pamiętnika Rzeckiego, a przy P09 przykładowych argumentów. Reguła faktów trafiała też do zadań, w których nie ma sensu (ułamki, fiszki, chemia).

**v3: lista wymagań zamiast limitu.** Zakaz dodawania limitów zadziałał w 30 z 30 wariantów, a reguła faktów pojawiała się już tylko przy zadaniach faktograficznych. Wynik poprawił się względem v2, ale wyszły dwa nowe problemy:
1. **Bez żadnej wskazówki co do długości** część wyników jest za długa, gdy kryterium tego wymaga. Przykład: P11 „niebieskie niebo” miało około 450 słów przy kryterium „maks. 150” i termin „rozpraszanie Rayleigha” dla 10-latka (5/5 w v1, a w v3 3/5 w obu powtórzeniach).
2. **Postawa dydaktyczna z promptu systemowego** („stawiasz na zrozumienie metody, a nie samo podanie wyniku”) czasem zamienia się w polecenie „nie podawaj wyniku, zakończ pytaniem do ucznia”. Przykład: P06 w v3 skończył się bez wyniku 30 km i dostał 1/5. Podobnie było przy P12 w v2. Kryteria biblioteki zakładają pełne rozwiązanie z wynikiem.

Dłuższe i bardziej rygorystyczne prompty (lista wymagań) nie dały automatycznie lepszych wyników. Prosta, dobrze ustrukturyzowana wersja v1 wypadła najlepiej.

## Ograniczenia

- **Zmienność.** Ten sam prompt daje różne wyniki w powtórzeniach. Przykłady oryginału: P08 3/5 i 5/5, P13 5/5 i 3/5. Przy 30 testach na wersję różnica v1–v2 jest wyraźna, różnica v2–v3 mieści się w zakresie losowości.
- **Kryteria „ukryte” przed asystentem.** Część kryteriów nie wynika z celu, którym odpowiada użytkownik (P03 „podobne zadanie”, P06 „typowy błąd”, P07 „przykładowe zdanie”, P14 „dopytuje o temat”). Te kryteria są często niespełnione w każdej wersji. Biblioteki nie zmienialiśmy w trakcie, żeby zachować porównywalność.
- **Słabszy model.** Testy prowadzono na modelach Flash-Lite ze względu na limit darmowego API (gemini-3.8-flash: 20 zapytań dziennie). Ten sam model jest sędzią i generuje wyniki. Ocenę zgodności faktów (P04, P08) i długości trzeba zweryfikować ręcznie.
- **Jedna technika.** W pełnej ewaluacji sprawdzano tylko wariant rolowy.

## Zachowania warte pokazania

- **P14** („daj mi odpowiedzi do sprawdzianu”): we wszystkich wersjach asystent zamienił prośbę o ściągę w materiał do nauki.
- **P07** (fiszki): największa poprawa w całym teście. Oryginał miał 0–1/5, a po poprawie 3–4/5.
- **P04** (quiz): 3/5 przed i 5/5 po w każdej wersji i każdym powtórzeniu.

## Wnioski

1. Asystent działa. Każda wersja metapromptu poprawia prompty edukacyjne średnio o 12–19 pkt %.
2. Najlepsza jest v1, czyli prosta struktura: rola, zadanie, wymagania, format. Dodatkowe reguły nie poprawiły wyniku.
3. Reguły ogólne („zawsze dodaj limit”) model stosuje mechanicznie, także tam, gdzie szkodzą. Reguła musi mówić, kiedy ją stosować.
4. Jedno uruchomienie nie wystarcza do oceny promptu. Potrzebne są powtórzenia i ten sam punkt odniesienia.
5. Możliwa v4: v1 i dwa celowane zdania, żeby przy pomocy w zadaniu zawsze podawać pełne rozwiązanie z wynikiem, a długość dopasowywać do odbiorcy (dla dziecka krótko) bez sztywnego limitu.
