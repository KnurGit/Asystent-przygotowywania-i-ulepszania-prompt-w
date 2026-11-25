# Analiza wyników: metaprompt v1–v4 (wersja końcowa)

Testy: 16–19.11.2026 · model asystenta: `gemini-3.5-flash-lite` (temp. 0,3) · model pomocniczy (wyniki promptów i sędzia): `gemini-3.1-flash-lite` (temp. 0,7 / 0,0) · wariant „rolowy” · 15 przypadków × 2 powtórzenia = 30 testów na wersję, łącznie 120.
Wynik promptu oryginalnego jest wspólny dla wszystkich wersji. Analizę przygotowano z pomocą AI (Claude) na podstawie plików z folderu `results/`.

## Wynik

| Wersja | Co zmieniono | % kryteriów przed | % kryteriów po | Średnia zmiana | Poprawa | Pogorszenie |
|---|---|---|---|---|---|---|
| v1 | wersja bazowa | 65% | 85% | **+19,3 pkt %** | 15 / 30 | 4 / 30 |
| v2 | limit długości w zdaniach + reguła faktów | 65% | 77% | +12,0 pkt % | 13 / 30 | 7 / 30 |
| v3 | zakaz limitów + lista „Wynik musi zawierać:” | 65% | 79% | +14,0 pkt % | 16 / 30 | 7 / 30 |
| v4 | v1 + pełne rozwiązanie z wynikiem + długość wg odbiorcy | 65% | 83% | +18,0 pkt % | 16 / 30 | 4 / 30 |

Każda wersja wyraźnie poprawia prompty. **v1 i v4 są najlepsze i praktycznie równe.** Różnica 1,3 pkt % to 2 kryteria na 150 i mieści się w losowości wyników (v4 lepsza od v1 w 6 parach, gorsza w 10).

## Dlaczego v4 jest wersją końcową

| Miara | v1 | v2 | v3 | v4 |
|---|---|---|---|---|
| Przypadki, w które celowały zmiany v4: P02, P05, P06, P11, P12 (max 50 pkt) | 40 | 35 | 34 | **45** |
| Pozostałe 10 przypadków (max 100 pkt) | **87** | 81 | 85 | 80 |
| Wyniki ≤ 2/5 po poprawie | 1 | 1 | 1 | **0** |
| Rozrzut wyników po poprawie (odch. std) | 0,92 | 0,85 | 0,87 | **0,64** |
| Średnia długość poprawionego promptu (znaki) | 499 | 627 | 685 | **426** |

- **Celowane zmiany zadziałały.** Na przypadkach, które v1–v3 zawalały (brak wyniku w zadaniach, za długie wyjaśnienia), v4 zdobyła 45/50 punktów wobec 40 w v1. P02 (fotosynteza) uzyskała pierwszy raz 5/5 w obu powtórzeniach, P06 (fizyka) ani razu nie skończyła bez wyniku.
- **v4 jest najbardziej przewidywalna:** brak katastrofalnych wyników i najmniejszy rozrzut. Dla użytkownika, który dostaje jeden wynik, to ważniejsze niż ułamek punktu średniej.
- **Najkrótsze prompty:** v4 osiąga wynik v1 przy promptach krótszych o 15%.

## Co nie wyszło (analiza porażek)

1. **v2: model stosuje ogólne reguły mechanicznie.** Reguła „limit podawaj w zdaniach” zamieniła się w „zawsze dodaj limit” (24/29 wariantów, w v1 1/29). Krótki limit wycinał treść: P05 bez definicji, P11 bez analogii, P08 bez pamiętnika Rzeckiego.
2. **v3: więcej reguł to dłuższy prompt, a nie lepszy wynik.** Zakaz limitów zadziałał (0/30), ale teksty bez wskazówki co do długości bywały za długie (P11 około 450 słów dla 10-latka). Postawa „zrozumienie zamiast wyniku” zamieniała się w „nie podawaj wyniku” (P06 1/5).
3. **v4: reguła warunkowa też ma skutki uboczne.** „Zwięźle na szybką powtórkę” przy „Lalce” (P08) sprawiła, że plan pominął pamiętnik Rzeckiego (3/5 w obu powtórzeniach, w v1 5/5).
4. **Halucynacje faktów nie znikają w żadnej wersji.** P08: „metal lżejszy od wody”, „Stawski” zamiast Starski, sugestia samobójstwa Wokulskiego przy otwartym zakończeniu. Poprawa promptu porządkuje formę, ale nie gwarantuje poprawności faktów.

## Ograniczenia

- **Zmienność:** ten sam prompt daje różne wyniki w powtórzeniach (oryginał P08: 3/5 i 5/5). Różnice poniżej około 3 pkt % między wersjami należy traktować jako remis.
- **Kryteria spoza celu:** część kryteriów nie wynika z odpowiedzi użytkownika (P03, P06 „typowy błąd”, P07, P14), więc żadna wersja ich nie spełnia stabilnie. Biblioteki nie zmienialiśmy, żeby zachować porównywalność.
- **Modele Flash-Lite** ze względu na limity darmowego API. Ten sam model generuje wyniki i ocenia je. Oceny faktów i długości wymagają ręcznej weryfikacji.
- **Jedna technika w pełnej ewaluacji** (wariant rolowy).

## Wnioski

1. Asystent działa: każda wersja metapromptu poprawia prompty edukacyjne średnio o 12–19 pkt %, a najbardziej te, którym brakuje informacji (P07: 0–1/5 → 3–4/5, P04: 3/5 → 5/5).
2. Prosta struktura (rola, zadanie, wymagania, format) daje większość efektu. Dokładanie ogólnych reguł pogarszało wyniki (v2, v3).
3. Skuteczne okazały się wąskie, warunkowe reguły celujące w konkretne porażki (v4). Każda reguła może jednak mieć skutki uboczne w innych przypadkach (P08), dlatego każdą zmianę trzeba mierzyć na całej bibliotece.
4. Do oceny promptu potrzebne są powtórzenia, wspólny punkt odniesienia i ręczna weryfikacja sędziego AI.
