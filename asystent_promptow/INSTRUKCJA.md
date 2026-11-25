# Asystent promptów – instrukcja uruchomienia

Aplikacja ma trzy zakładki:

- **✏️ Asystent** – sam produkt: wpisujesz prompt, odpowiadasz na pytania i dostajesz ulepszoną wersję (3 warianty do wyboru). Przełącznik **„Tryb dla zespołu”** w panelu bocznym dodatkowo pokazuje analizę asystenta, surowy JSON i porównanie „przed i po” z oceną sędziego.
- **🧪 Ewaluacja** – automatyczny test całej biblioteki przypadków (`cases.json`). Na pytania asystenta odpowiada „rzeczywisty cel” z biblioteki (bez dodatkowego zapytania).
- **📊 Porównanie wersji** – tabela i wykres v1 vs v2 vs v3 ze wszystkich zapisanych testów, podgląd każdego przypadku (do ręcznej weryfikacji) i eksport do CSV.

## 1. Instalacja (raz)

1. Zainstaluj **Python 3.12** ze strony python.org. Na Windowsie w instalatorze **zaznacz „Add Python to PATH”**.
2. Rozpakuj folder `asystent_promptow` w wygodnym miejscu.
3. Otwórz terminal w tym folderze. Na Windowsie: wejdź do folderu w Eksploratorze, kliknij pasek adresu, wpisz `cmd` i naciśnij Enter.
4. Zainstaluj biblioteki:
   ```
   pip install -r requirements.txt
   ```

## 2. Klucze API i limity

Darmowy tier Gemini daje ok. **20 zapytań dziennie na jeden model i jedno konto (projekt) Google**. Limit odnawia się o północy czasu pacyficznego, czyli ok. **9:00 w Polsce**. Aktualne limity widać na aistudio.google.com/rate-limit.

Dlatego aplikacja:
- przyjmuje do **3 kluczy** – niech każda osoba z zespołu założy klucz na **swoim** koncie Google (dwa klucze z jednego konta dzielą ten sam limit),
- dzieli pracę na **dwa modele** (asystent + model pomocniczy do wyników i sędziego) – każdy model ma osobny limit,
- po wyczerpaniu limitu sama przechodzi na kolejny klucz, a gdy skończą się wszystkie – zapisuje to, co zrobiła, i kończy.

Klucze wklejasz w pola po lewej stronie aplikacji. Żeby nie wklejać ich za każdym razem: w folderze `.streamlit` skopiuj plik `secrets.toml.example` jako `secrets.toml` i wpisz w nim klucze.

⚠️ **Nigdy nie wrzucajcie `secrets.toml` na GitHuba.** Plik `.gitignore` już go wyklucza, ale sprawdźcie przed pierwszym commitem.

## 3. Uruchomienie

```
streamlit run app.py
```

Jeśli komenda nie działa: `python -m streamlit run app.py`. Aplikacja otworzy się w przeglądarce. Zamykasz ją przez Ctrl+C w terminalu.

## 4. Jak prowadzić testy

1. **Ustawienia (takie same dla wszystkich testów):** model asystenta `gemini-3.8-flash`, model pomocniczy `gemini-3.1-flash-lite`, temperatura 0.7, wariant „rolowy”, **1 powtórzenie**.
2. **Pełny test v1:** wszystkie 15 przypadków. Przy 3 kluczach mieści się w jednym dniu. Jeśli limit się skończy w trakcie – nic nie ginie: następnego dnia kliknij „Uruchom ewaluację” jeszcze raz, a aplikacja zrobi tylko brakujące przypadki (opcja „Pomiń przypadki już przetestowane”).
3. **Analiza:** w zakładce Porównanie przejrzyj przypadki z pogorszeniem i ręcznie sprawdź część ocen sędziego. Wnioski wpisz do `dziennik_iteracji.xlsx`.
4. **Nowa wersja metapromptu:** skopiuj `prompts/metaprompt_v1.txt` jako `prompts/metaprompt_v2.txt` i wprowadź zmiany. Po odświeżeniu strony v2 pojawi się w liście „Wersja metapromptu”. Wpisz zmianę do arkusza „Wersje metapromptu”.
5. **Porównanie:** uruchom ten sam test dla v2 (te same przypadki, modele i ustawienia). Wynik promptu oryginalnego jest zapamiętany z testu v1 (`results/_oryginaly.json`), więc v2 i v3 zużywają mniej zapytań, a wszystkie wersje porównujecie z tym samym punktem odniesienia. Zakładka Porównanie zestawi wersje automatycznie.

Zasada: między wersjami zmieniajcie tylko metaprompt. Model, temperatura i przypadki zostają te same, inaczej porównanie nie jest uczciwe.

Wszystkie wyniki (pełne teksty, pytania, oceny sędziego) zapisują się w folderze `results/` jako pliki JSON. To materiał do raportu i do repozytorium.

## 5. Co edytować

| Plik | Co zawiera |
|---|---|
| `prompts/metaprompt_vN.txt` | Prompt systemowy asystenta (fazy A i B) |
| `prompts/judge.txt` | Prompt sędziego (`{KRYTERIA}` i `{WYNIK}` muszą zostać) |
| `cases.json` | Biblioteka przypadków: prompt, cel, kryteria |

## 6. Problemy

- **„Limit na minutę – czekam…”** – za dużo zapytań naraz. Aplikacja sama czeka; jeśli zdarza się często, zwiększ „Przerwę między zapytaniami”.
- **„Dzienny limit … wyczerpany”** – skończył się dzienny limit (ok. 20 zapytań na model i konto). Dodaj klucz z innego konta Google albo wróć po 9:00. Zrobione przypadki są zapisane, test wznowi się od miejsca przerwania.
- **Błąd 503 / UNAVAILABLE („high demand”)** – serwery Google są chwilowo przeciążone; to nie wasz błąd ani limit. Aplikacja sama ponawia 3 razy (10, 20, 40 s). Jeśli dalej nie działa, wybierz w panelu inny model (np. gemini-3.6-flash lub gemini-3.1-flash-lite) albo spróbuj później. Do ewaluacji używajcie jednego modelu dla wszystkich wersji – zmianę modelu zapiszcie w dzienniku.
- **„Model nie zwrócił poprawnego JSON-a”** – model złamał format. Zapisz to jako obserwację do raportu. Przypadek jest pomijany, reszta testu leci dalej.
- **Błąd „model not found”** – nazwa modelu się zmieniła. Wybierz „inny…” i wpisz aktualną nazwę z Google AI Studio.
- **`pip` lub `python` nie jest rozpoznawane** – Python nie jest w PATH. Zainstaluj go ponownie z zaznaczonym „Add Python to PATH”.

## Uwagi do raportu

- Kod aplikacji wygenerowano przy pomocy AI (Claude). Zgodnie z zasadami przedmiotu trzeba go uruchomić, przetestować i opisać w raporcie.
- Dane wysyłane do darmowego API Gemini mogą być wykorzystywane przez Google. W przypadkach testowych nie ma danych osobowych.
- Sędzia (LLM-as-judge) nie wie, czy ocenia oryginał, czy wersję poprawioną: każdy wynik oceniany jest w osobnym zapytaniu. Liczbę spełnionych kryteriów aplikacja liczy sama z ocen TAK/NIE, zamiast ufać polu `liczba_spelnionych` od modelu.
- Ewaluacja oszczędza zapytania: na pytania asystenta odpowiada rzeczywisty cel z biblioteki, a wynik promptu oryginalnego liczony jest raz dla wszystkich wersji metapromptu (wspólny punkt odniesienia). To ograniczenie i decyzja projektowa wynikające z limitów darmowego API – warto je opisać w raporcie.
