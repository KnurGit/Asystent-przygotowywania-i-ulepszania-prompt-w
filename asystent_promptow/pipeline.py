"""Logika asystenta: wywołania modelu, fazy A/B, sędzia, ewaluacja.

Kod wygenerowany przy pomocy AI (Claude) – zespół odpowiada za jego przetestowanie.

Oszczędzanie zapytań (darmowy tier Gemini ma ok. 20 zapytań dziennie na model i projekt Google):
- dwa modele: „asystent” (fazy A i B) i „pomocniczy” (uruchamianie promptów + sędzia) – każdy ma osobny limit,
- kilka kluczy z RÓŻNYCH kont Google – po wyczerpaniu limitu aplikacja przechodzi na następny klucz,
- na pytania asystenta w ewaluacji odpowiada od razu „rzeczywisty cel” z biblioteki (bez osobnego zapytania),
- wynik promptu ORYGINALNEGO i jego ocena są liczone raz i używane dla wszystkich wersji metapromptu
  (wspólny punkt odniesienia = uczciwsze porównanie v1/v2/v3),
- przerwany test można wznowić – przypadki już zrobione są pomijane.
"""
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).parent
PROMPTS = ROOT / "prompts"
RESULTS = ROOT / "results"
CACHE = RESULTS / "_oryginaly.json"


class DailyQuotaExhausted(RuntimeError):
    """Wszystkie klucze wyczerpały dzienny limit dla danego modelu."""


# ---------------------------------------------------------------- model

class LLM:
    """Cienka warstwa nad Gemini API. Żeby zmienić dostawcę, wystarczy podmienić metodę `_call`."""

    def __init__(self, api_keys, model_assistant, model_helper=None, delay=6.0, log=None):
        from google import genai  # import tutaj, żeby reszta kodu działała bez biblioteki
        from google.genai import types
        self._types = types
        keys = [k.strip() for k in (api_keys if isinstance(api_keys, list) else [api_keys]) if k and k.strip()]
        if not keys:
            raise ValueError("Brak klucza API.")
        self.clients = [genai.Client(api_key=k) for k in keys]
        self.model = model_assistant                    # fazy A i B
        self.helper = model_helper or model_assistant   # wyniki promptów + sędzia
        self.delay = delay
        self.calls = 0
        self.calls_by_model = {}
        self.exhausted = set()                          # (nr klucza, model) z wyczerpanym limitem dziennym
        self.log = log or (lambda msg: None)

    def _client_for(self, model):
        for i, c in enumerate(self.clients):
            if (i, model) not in self.exhausted:
                return i, c
        raise DailyQuotaExhausted(
            f"Dzienny limit darmowego tieru dla modelu {model} wyczerpany na wszystkich kluczach "
            f"({len(self.clients)}). Limit odnawia się o północy czasu pacyficznego (ok. 9:00 w Polsce). "
            "Dodaj klucz z innego konta Google albo wybierz inny model.")

    def ask(self, user, system=None, temperature=0.7, json_mode=False, helper=False):
        model = self.helper if helper else self.model
        cfg = self._types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            response_mime_type="application/json" if json_mode else None,
        )
        attempt = 0
        while True:
            idx, client = self._client_for(model)
            try:
                if self.calls:
                    time.sleep(self.delay)
                self.calls += 1
                self.calls_by_model[model] = self.calls_by_model.get(model, 0) + 1
                resp = client.models.generate_content(model=model, contents=user, config=cfg)
                return resp.text or ""
            except Exception as e:  # noqa: BLE001
                msg = str(e)
                if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                    if "PerDay" in msg or "per day" in msg.lower():
                        self.exhausted.add((idx, model))
                        self.log(f"Klucz {idx + 1}: dzienny limit dla {model} wyczerpany – przechodzę na kolejny klucz.")
                        continue  # _client_for rzuci DailyQuotaExhausted, gdy kluczy zabraknie
                    if attempt < 3:
                        attempt += 1
                        wait = 30 * attempt
                        self.log(f"Limit na minutę – czekam {wait} s…")
                        time.sleep(wait)
                        continue
                if ("503" in msg or "UNAVAILABLE" in msg or "500" in msg or "INTERNAL" in msg) and attempt < 3:
                    attempt += 1
                    wait = 10 * 2 ** (attempt - 1)
                    self.log(f"Model {model} chwilowo przeciążony – czekam {wait} s…")
                    time.sleep(wait)
                    continue
                if "503" in msg or "UNAVAILABLE" in msg:
                    raise RuntimeError(
                        f"Model {model} jest przeciążony po stronie Google (błąd 503). "
                        "Spróbuj za kilka minut albo wybierz inny model w panelu po lewej.") from e
                raise


def parse_json(text):
    """Wyciąga JSON z odpowiedzi modelu. Zwraca (dane, czy_format_byl_czysty)."""
    try:
        return json.loads(text), True
    except (json.JSONDecodeError, TypeError):
        pass
    cleaned = re.sub(r"^```(?:json)?|```$", "", (text or "").strip(), flags=re.M).strip()
    m = re.search(r"\{.*\}", cleaned, re.S)
    if m:
        try:
            return json.loads(m.group(0)), False
        except json.JSONDecodeError:
            pass
    raise ValueError(f"Model nie zwrócił poprawnego JSON-a:\n{(text or '')[:500]}")


# ---------------------------------------------------------------- pliki

def metaprompt_versions():
    files = sorted(PROMPTS.glob("metaprompt_v*.txt"), key=lambda p: int(re.findall(r"\d+", p.stem)[0]))
    return {p.stem.replace("metaprompt_", ""): p for p in files}


def load_prompt(name):
    return (PROMPTS / name).read_text(encoding="utf-8")


def load_cases():
    return json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))


def fill(template, **kw):
    for k, v in kw.items():
        template = template.replace("{" + k + "}", v)
    return template


# ---------------------------------------------------------------- kroki asystenta

def phase_a(llm, system, prompt):
    raw = llm.ask(f'FAZA A\nPrompt użytkownika:\n"""\n{prompt}\n"""', system=system, temperature=0.3, json_mode=True)
    data, clean = parse_json(raw)
    data.setdefault("pytania", [])
    data.setdefault("zalozenia", [])
    return data, raw, clean


def phase_b(llm, system, prompt, questions, answers, assumptions, qa_text=None):
    qa = qa_text or "\n".join(f"{i}. {q} – {a}" for i, (q, a) in enumerate(zip(questions, answers), 1)) or "(brak pytań)"
    zal = "\n".join(f"- {z}" for z in assumptions) or "(brak)"
    msg = (f'FAZA B\nPrompt użytkownika:\n"""\n{prompt}\n"""\n'
           f"Odpowiedzi na pytania:\n{qa}\nPrzyjęte założenia:\n{zal}")
    raw = llm.ask(msg, system=system, temperature=0.3, json_mode=True)
    data, clean = parse_json(raw)
    return data, raw, clean


def answers_from_goal(case, questions):
    """Zamiast osobnego zapytania do „symulowanego użytkownika”: użytkownik odpowiada swoim celem."""
    if not questions:
        return "(brak pytań)"
    listed = "\n".join(f"{i}. {q}" for i, q in enumerate(questions, 1))
    return (f"Pytania asystenta:\n{listed}\n"
            f"Odpowiedź użytkownika (jedna na wszystkie pytania): {case['cel']}. "
            "Na pytania, na które to nie odpowiada – wybierz rozsądnie.")


def run_prompt(llm, prompt, temperature=0.7):
    """Uruchamia prompt w „czystej” rozmowie – bez kontekstu asystenta."""
    return llm.ask(prompt, temperature=temperature, helper=True)


def judge(llm, criteria, output):
    """Sędzia nie wie, czy ocenia oryginał czy wersję poprawioną."""
    tpl = load_prompt("judge.txt")
    msg = fill(tpl, KRYTERIA="\n".join(f"{i}. {c}" for i, c in enumerate(criteria, 1)), WYNIK=output)
    data, _ = parse_json(llm.ask(msg, temperature=0.0, json_mode=True, helper=True))
    oceny = data.get("oceny", [])
    score = sum(1 for o in oceny if o.get("spelnione") is True)  # liczymy sami, nie ufamy polu modelu
    return score, oceny


# ---------------------------------------------------------------- pamięć wyników oryginałów

def _load_cache():
    return json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}


def _cache_key(case, rep, model, temperature):
    return f"{case['id']}|{rep}|{model}|{temperature}|{'; '.join(case['kryteria'])}"


def original_result(llm, case, rep, temperature, log):
    """Wynik i ocena promptu oryginalnego – liczone raz, wspólne dla wszystkich wersji metapromptu."""
    cache = _load_cache()
    key = _cache_key(case, rep, llm.helper, temperature)
    if key in cache:
        log(f"{case['id']}: oryginał z pamięci (bez zapytań)")
        c = cache[key]
        return c["wynik"], c["score"], c["oceny"]
    log(f"{case['id']}: oryginał + ocena")
    out = run_prompt(llm, case["prompt"], temperature)
    score, oceny = judge(llm, case["kryteria"], out)
    cache[key] = {"wynik": out, "score": score, "oceny": oceny}
    RESULTS.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    return out, score, oceny


def is_cached(case, rep, model, temperature):
    return _cache_key(case, rep, model, temperature) in _load_cache()


# ---------------------------------------------------------------- ewaluacja

def evaluate_case(llm, case, version, system, techniques, repetition, temperature, log):
    """Jeden przypadek: A → odpowiedź z celu → B → oryginał (z pamięci) + warianty → sędzia."""
    log(f"{case['id']} · {version} · powtórzenie {repetition}: faza A")
    a, _, a_clean = phase_a(llm, system, case["prompt"])
    questions = a["pytania"]
    qa_text = answers_from_goal(case, questions)
    log(f"{case['id']}: faza B ({len(questions)} pytań)")
    b, _, b_clean = phase_b(llm, system, case["prompt"], questions, [], a["zalozenia"], qa_text=qa_text)
    variants = {v.get("technika", f"wariant{i}").lower(): v.get("prompt", "") for i, v in enumerate(b.get("warianty", []), 1)}

    out_orig, s_orig, j_orig = original_result(llm, case, repetition, temperature, log)

    rows = []
    for tech in techniques:
        vprompt = next((p for k, p in variants.items() if tech in k), None)
        if not vprompt:
            log(f"{case['id']}: brak wariantu „{tech}” w odpowiedzi modelu")
            continue
        log(f"{case['id']}: wariant {tech} + ocena")
        out_new = run_prompt(llm, vprompt, temperature)
        s_new, j_new = judge(llm, case["kryteria"], out_new)
        n = len(case["kryteria"])
        rows.append({
            "id": case["id"], "wersja": version, "technika": tech, "powtorzenie": repetition,
            "model_asystenta": llm.model, "model_pomocniczy": llm.helper, "temperatura": temperature,
            "liczba_pytan": len(questions), "json_czysty": a_clean and b_clean,
            "przed": s_orig, "po": s_new, "kryteria": n,
            "proc_przed": round(s_orig / n, 3), "proc_po": round(s_new / n, 3),
            "zmiana_pkt_proc": round((s_new - s_orig) / n * 100, 1),
            # pełne dane do analizy błędów w raporcie
            "prompt_oryginalny": case["prompt"], "pytania": questions, "odpowiedzi": [case["cel"]],
            "zalozenia": a["zalozenia"], "prompt_poprawiony": vprompt,
            "wynik_przed": out_orig, "wynik_po": out_new,
            "oceny_przed": j_orig, "oceny_po": j_new,
        })
    return rows


def calls_needed(case, rep, techniques, model_helper, temperature):
    """(zapytania do modelu asystenta, zapytania do modelu pomocniczego) dla jednego przypadku."""
    helper = 2 * len(techniques) + (0 if is_cached(case, rep, model_helper, temperature) else 2)
    return 2, helper


def save_results(rows, version):
    RESULTS.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    path, n = RESULTS / f"{stamp}_{version}.json", 2
    while path.exists():  # dwa zapisy w tej samej sekundzie nie mogą się nadpisać
        path, n = RESULTS / f"{stamp}_{version}_{n}.json", n + 1
    path.write_text(json.dumps({"wersja": version, "czas": stamp, "wyniki": rows},
                               ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_all_results():
    rows = []
    if not RESULTS.exists():
        return rows
    for p in sorted(RESULTS.glob("*.json")):
        if p.name.startswith("_"):
            continue  # pamięć oryginałów
        d = json.loads(p.read_text(encoding="utf-8"))
        for r in d["wyniki"]:
            r.setdefault("model_asystenta", d.get("model"))   # pliki ze starszej wersji aplikacji
            r.setdefault("model_pomocniczy", d.get("model"))
            rows.append({**r, "plik": p.name})
    return rows


def done_keys(version, model_assistant, model_helper):
    """Przypadki już przetestowane z tymi samymi ustawieniami – do wznawiania przerwanego testu."""
    return {(r["id"], r["powtorzenie"], r["technika"]) for r in load_all_results()
            if r["wersja"] == version and r.get("model_asystenta") == model_assistant
            and r.get("model_pomocniczy") == model_helper}
