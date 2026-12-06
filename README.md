# Asystent przygotowywania i ulepszania promptów

Aplikacja, która zamienia krótkie, niejasne prompty edukacyjne w precyzyjne instrukcje dla modelu językowego, wraz z ewaluacją pokazującą, o ile poprawia to wyniki.

Projekt zaliczeniowy z przedmiotu **Prompt Engineering – laboratorium** (prowadzący: Rafał Żyla), temat nr 19, poziom średniozaawansowany.

> Wersja końcowa asystenta (metaprompt **v4**) podnosi spełnienie kryteriów jakości z **65% do 83%** na bibliotece 15 przypadków (120 testów).

## Jak to działa

Uczeń, nauczyciel albo rodzic wpisuje prompt w rodzaju „wytłumacz fotosyntezę” albo „fiszki angielski”. Asystent działa w dwóch fazach:

1. **Faza A – analiza:** ustala rzeczywisty cel, wykrywa, czego brakuje (odbiorca, format, zakres, długość) i zadaje 1–4 pytania uzupełniające.
2. **Faza B – warianty:** na podstawie odpowiedzi tworzy 3 ulepszone wersje promptu: **rolową**, **few-shot** i **krokową**.

Przykład (przypadek P07): oryginalny prompt „fiszki angielski” model zrozumiał jako pytanie o aplikacje do nauki i nie dał ani jednej fiszki (0/5 kryteriów). Po poprawie („Jesteś doświadczonym lektorem języka angielskiego… 15 fiszek… temat „jedzenie”… poziom A2”) dostaliśmy 15 fiszek w formacie słowo – tłumaczenie (4/5).

### Zakładki aplikacji

| Zakładka | Dla kogo | Co robi |
|---|---|---|
| ✏️ **Asystent** | użytkownik | prompt → pytania → 3 ulepszone wersje; przełącznik „Tryb dla zespołu” pokazuje analizę, surowy JSON i porównanie przed/po z oceną sędziego |
| 🧪 **Ewaluacja** | zespół | automatyczny test całej biblioteki przypadków |
| 📊 **Porównanie wersji** | zespół | tabela i wykres v1–v4, podgląd każdego przypadku, eksport CSV |

## Ewaluacja

- **Biblioteka 15 przypadków** (`cases.json`): słaby prompt, rzeczywisty cel użytkownika i 5 sprawdzalnych kryteriów (np. „Dokładnie 8 zadań”, „Poprawny wynik 30 km”).
- Dla każdego przypadku: faza A → odpowiedź z celu → faza B → uruchomienie oryginału i wariantu „rolowego” w osobnych zapytaniach → **sędzia AI (LLM-as-judge)** ocenia każdy wynik na ślepo (TAK/NIE dla każdego kryterium).
- **2 powtórzenia** każdego przypadku, czyli 30 testów na wersję i 120 łącznie. Wynik oryginału jest wspólny dla wszystkich wersji.
- **Ręczna weryfikacja** 20 ocen sędziego.

## Wyniki

| Wersja | Co zmieniono | % kryteriów przed | % kryteriów po | Średnia zmiana |
|---|---|---|---|---|
| v1 | wersja bazowa: rola, fazy A i B, 3 warianty, JSON | 65% | 85% | +19,3 pkt % |
| v2 | limity długości w zdaniach + reguła faktów | 65% | 77% | +12,0 pkt % |
| v3 | zakaz limitów + lista „Wynik musi zawierać:” | 65% | 79% | +14,0 pkt % |
| **v4** | v1 + pełne rozwiązanie z wynikiem + długość wg odbiorcy | 65% | 83% | +18,0 pkt % |

- **v4 jest wersją końcową:** średnia praktycznie równa v1 (różnica w granicach losowości), ale najlepsza na przypadkach problemowych (43/50 wobec 37/50 w v1 po przeliczeniu długości licznikiem), bez wyników 1–2/5 i z najmniejszym rozrzutem.
- **v2 była porażką:** model potraktował regułę o zapisie limitu jako polecenie, żeby limit zawsze dodać (24 z 29 wariantów), a krótki limit wycinał treść.
- **Sędzia AI zgadza się z ręczną oceną w 75%** (15 z 20 ocen). Kryteria jednoznaczne ocenia bezbłędnie (7/7), ale myli się przy długości tekstu i kryteriach wymagających interpretacji. Wszystkie jego błędy były zbyt łagodne.

Pełna analiza: `results/analiza_v1_v4.md` oraz raport końcowy.

## Struktura repozytorium

| Ścieżka | Zawartość |
|---|---|
| `app.py` | Aplikacja Streamlit (interfejs) |
| `pipeline.py` | Logika: fazy A i B, sędzia, ewaluacja, obsługa limitów API |
| `prompts/metaprompt_v1.txt` – `metaprompt_v4.txt` | Wszystkie wersje kluczowego promptu |
| `prompts/judge.txt` | Prompt sędziego |
| `cases.json` | Biblioteka 15 przypadków testowych |
| `results/*.json` | Pełne wyniki 120 testów (pytania, poprawione prompty, odpowiedzi modeli, oceny z uzasadnieniami) |
| `results/_oryginaly.json` | Wyniki promptów oryginalnych, wspólne dla v1–v4 |
| `results/analiza_*.md` | Analizy wyników kolejnych wersji |
| `dziennik_iteracji.xlsx` | Wersje metapromptu, wyniki, podsumowanie, ręczna weryfikacja, dziennik decyzji |
| `weryfikacja_reczna.html` | Karta ręcznej weryfikacji ocen sędziego |
| `INSTRUKCJA.md` | Szczegółowa instrukcja uruchomienia |
| `PROMPTY.md` | Historia promptów zespołu do AI użytych przy tworzeniu projektu |

## Uruchomienie

Wymagany Python 3.12 i klucz API Gemini z [Google AI Studio](https://aistudio.google.com) (darmowy tier).

```bash
pip install -r requirements.txt
streamlit run app.py
```

Klucz wpisuje się w panelu po lewej stronie aplikacji albo w pliku `.streamlit/secrets.toml`:

```toml
GEMINI_API_KEYS = ["klucz-1", "klucz-2"]
```

Plik `secrets.toml` jest wykluczony z repozytorium przez `.gitignore` – nie publikujcie kluczy.

**Ustawienia użyte w ewaluacji:** model asystenta `gemini-3.5-flash-lite` (temperatura 0,3), model pomocniczy do wyników i sędziego `gemini-3.1-flash-lite` (temperatura 0,7 / 0,0), wariant „rolowy”, 2 powtórzenia. Darmowy limit `gemini-3.8-flash` to tylko 20 zapytań dziennie, dlatego testy prowadziliśmy na modelach Flash-Lite. Aplikacja obsługuje do 3 kluczy, przełącza się na kolejny po wyczerpaniu limitu i wznawia przerwany test. Szczegóły w `INSTRUKCJA.md`.

## Ograniczenia

- Modele są niedeterministyczne: ten sam prompt daje różne wyniki, dlatego różnice poniżej ok. 3 pkt % traktujemy jako remis.
- Lepszy prompt nie usuwa halucynacji: błędy faktów (np. w streszczeniu „Lalki”) pojawiały się we wszystkich wersjach.
- Ten sam model generuje wyniki i je ocenia; sędzia nie liczy słów i bywa zbyt łagodny.
- Część kryteriów w bibliotece nie wynika z celu użytkownika, więc żadna wersja ich stabilnie nie spełnia.
- Pełną ewaluację przeprowadziliśmy tylko dla wariantu rolowego i na modelach Flash-Lite.
- Dane wysyłane do darmowego tieru Gemini mogą być wykorzystywane przez Google – w przypadkach testowych nie ma danych osobowych.

## Użycie AI

- Kod aplikacji (`app.py`, `pipeline.py`) wygenerował **Claude** (Anthropic) na podstawie naszych wymagań; zespół go uruchamiał, testował i zgłaszał błędy do poprawy.
- Metaprompty, prompt sędziego, biblioteka przypadków, analizy i raport powstały we współpracy z Claude i zostały zweryfikowane przez zespół.
- Wszystkie odpowiedzi w testach wygenerowały modele **Gemini** i nie były poprawiane ręcznie.
- Nasze prompty do AI z całego procesu są w [`PROMPTY.md`](PROMPTY.md).

## Zespół

- Michał Bujas
- Rafał Duszkiewicz
- Karolina Działowska
