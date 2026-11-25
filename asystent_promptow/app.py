"""Asystent przygotowywania i ulepszania promptów – aplikacja Streamlit.

Uruchomienie:  streamlit run app.py
Kod wygenerowany przy pomocy AI (Claude) – zespół odpowiada za jego przetestowanie.
"""
import os

import pandas as pd
import streamlit as st

import pipeline as pl

st.set_page_config(page_title="Asystent promptów", page_icon="✏️", layout="wide")

# ---------------------------------------------------------------- panel boczny

with st.sidebar:
    st.header("Ustawienia")
    secret_keys = []
    try:
        secret_keys = list(st.secrets.get("GEMINI_API_KEYS", [])) or [st.secrets.get("GEMINI_API_KEY", "")]
    except Exception:  # brak pliku secrets.toml
        pass
    secret_keys = [k for k in secret_keys if k] or [os.environ.get("GEMINI_API_KEY", "")]
    secret_keys += [""] * (3 - len(secret_keys))
    st.caption("Klucze API – najlepiej z **różnych kont Google** (limit dzienny liczy się na konto/projekt, "
               "nie na klucz). Po wyczerpaniu limitu aplikacja sama przechodzi na kolejny klucz.")
    api_keys = [st.text_input(f"Klucz {i + 1}", value=secret_keys[i], type="password") for i in range(3)]
    MODELS = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "inny…"]
    model = st.selectbox("Model asystenta (fazy A i B)", MODELS, index=0)
    if model == "inny…":
        model = st.text_input("Nazwa modelu asystenta", "gemini-3-flash-preview")
    helper = st.selectbox("Model pomocniczy (wyniki promptów i sędzia)", MODELS, index=2,
                          help="Każdy model ma osobny limit dzienny, więc podział pracy na dwa modele "
                               "podwaja liczbę dostępnych zapytań.")
    if helper == "inny…":
        helper = st.text_input("Nazwa modelu pomocniczego", "gemini-3.1-flash-lite")
    delay = st.slider("Przerwa między zapytaniami (s)", 0.0, 20.0, 6.0, 0.5,
                      help="Darmowy tier ma też limit zapytań na minutę. Zwiększ, jeśli często widzisz „limit na minutę”.")
    temperature = st.slider("Temperatura generowania wyników", 0.0, 1.5, 0.7, 0.1,
                            help="Dotyczy uruchamiania promptu oryginalnego i poprawionego. "
                                 "Asystent działa na 0.3, sędzia na 0.0.")
    versions = pl.metaprompt_versions()
    version = st.selectbox("Wersja metapromptu", list(versions), index=len(versions) - 1)
    st.caption(f"Plik: prompts/{versions[version].name}")
    st.divider()
    dev = st.toggle("Tryb dla zespołu", value=False,
                    help="Pokazuje w zakładce Asystent analizę, surowy JSON i porównanie z oceną sędziego.")


def get_llm(log=None):
    keys = [k for k in api_keys if k.strip()]
    if not keys:
        st.error("Wpisz co najmniej jeden klucz API w panelu po lewej.")
        st.stop()
    return pl.LLM(keys, model, helper, delay=delay, log=log)


system_prompt = versions[version].read_text(encoding="utf-8")

tab_ui, tab_eval, tab_cmp = st.tabs(["✏️ Asystent", "🧪 Ewaluacja", "📊 Porównanie wersji"])

# ---------------------------------------------------------------- 1. tryb interaktywny

with tab_ui:
    st.subheader("Popraw swój prompt")
    ss = st.session_state
    ss.setdefault("stage", "start")

    prompt = st.text_area("Twój prompt", key="user_prompt", height=100,
                          placeholder="np. wytłumacz fotosyntezę")
    c1, c2 = st.columns([1, 5])
    if c1.button("Analizuj", type="primary", disabled=not prompt.strip()):
        with st.spinner("Faza A: analiza promptu…"):
            try:
                ss.a, ss.a_raw, _ = pl.phase_a(get_llm(), system_prompt, prompt)
                ss.stage, ss.prompt_used = "questions", prompt
                ss.pop("b", None); ss.pop("cmp", None)
            except Exception as e:
                st.error(f"Błąd: {e}")
    if c2.button("Zacznij od nowa"):
        for k in ["a", "b", "cmp", "stage"]:
            ss.pop(k, None)
        st.rerun()

    if ss.get("stage") in ("questions", "variants"):
        a = ss.a
        if dev:
            with st.expander("Analiza asystenta (faza A)"):
                st.markdown(f"**Cel:** {a.get('cel', '–')}")
                st.markdown("**Czego brakuje:**\n" + "\n".join(f"- {x}" for x in a.get("braki", [])))
                st.markdown("**Założenia:**\n" + "\n".join(f"- {x}" for x in a.get("zalozenia", [])))
                st.code(ss.a_raw, language="json")

        st.markdown("#### Kilka pytań, żeby lepiej dopasować prompt")
        if not a["pytania"]:
            st.caption("Asystent nie ma pytań – możesz od razu wygenerować ulepszony prompt.")
        answers = [st.text_input(q, key=f"ans_{i}") for i, q in enumerate(a["pytania"])]
        if st.button("Ulepsz prompt", type="primary"):
            with st.spinner("Faza B: generowanie wariantów…"):
                try:
                    ss.b, ss.b_raw, _ = pl.phase_b(get_llm(), system_prompt, ss.prompt_used, a["pytania"],
                                                   [x or "Bez znaczenia, wybierz rozsądnie" for x in answers],
                                                   a["zalozenia"])
                    ss.stage = "variants"; ss.pop("cmp", None)
                except Exception as e:
                    st.error(f"Błąd: {e}")

    if ss.get("stage") == "variants":
        b = ss.b
        st.markdown("#### Ulepszony prompt")
        st.caption("Trzy wersje przygotowane różnymi technikami – skopiuj tę, która najbardziej Ci pasuje "
                   "(ikona kopiowania w prawym górnym rogu).")
        warianty = b.get("warianty", [])
        for tab, v in zip(st.tabs([v.get("technika", "?").capitalize() for v in warianty]), warianty):
            with tab:
                st.code(v.get("prompt", ""), language=None, wrap_lines=True)
                if v.get("dlaczego"):
                    st.caption(v["dlaczego"])
        kryteria = b.get("kryteria_sukcesu", [])

        if dev:  # zwykły użytkownik widzi tylko prompt, pytania i ulepszone wersje
            st.divider()
            st.markdown("#### Dla zespołu: sprawdź jakość")
            if kryteria:
                st.markdown("**Kryteria sukcesu (od asystenta):**\n" + "\n".join(f"- {k}" for k in kryteria))
            with st.expander("Surowa odpowiedź modelu (JSON, faza B)"):
                st.code(ss.b_raw, language="json")
            idx = st.selectbox("Wariant do porównania", range(len(warianty)),
                               format_func=lambda i: warianty[i].get("technika", str(i)))
            if st.button("Uruchom oba prompty i oceń"):
                with st.spinner("Uruchamianie i ocena (4 zapytania)…"):
                    try:
                        llm = get_llm()
                        o1 = pl.run_prompt(llm, ss.prompt_used, temperature)
                        o2 = pl.run_prompt(llm, warianty[idx]["prompt"], temperature)
                        s1, j1 = pl.judge(llm, kryteria, o1) if kryteria else (None, [])
                        s2, j2 = pl.judge(llm, kryteria, o2) if kryteria else (None, [])
                        ss.cmp = (o1, o2, s1, s2, j1, j2, len(kryteria))
                    except Exception as e:
                        st.error(f"Błąd: {e}")
            if ss.get("cmp"):
                o1, o2, s1, s2, j1, j2, n = ss.cmp
                left, right = st.columns(2)
                for col, title, out, s, j in [(left, "Przed (oryginał)", o1, s1, j1), (right, "Po (wariant)", o2, s2, j2)]:
                    with col:
                        st.markdown(f"##### {title}" + (f" · {s}/{n} kryteriów" if s is not None else ""))
                        with st.container(height=420):
                            st.markdown(out)
                        with st.expander("Ocena sędziego"):
                            for o in j:
                                st.markdown(f"{'✅' if o.get('spelnione') else '❌'} **{o.get('kryterium')}** – {o.get('uzasadnienie')}")

# ---------------------------------------------------------------- 2. ewaluacja na bibliotece

with tab_eval:
    st.subheader("Ewaluacja na bibliotece przypadków")
    st.caption("Dla każdego przypadku: faza A → na pytania odpowiada „rzeczywisty cel” z biblioteki → faza B → "
               "uruchomienie wariantu i ocena sędziego. Wynik promptu oryginalnego liczony jest raz i używany "
               "dla wszystkich wersji metapromptu.")
    cases = pl.load_cases()
    ids = st.multiselect("Przypadki", [c["id"] for c in cases], default=[c["id"] for c in cases])
    c1, c2 = st.columns(2)
    techniques = c1.multiselect("Warianty do testu", ["rolowy", "few-shot", "krokowy"], default=["rolowy"])
    reps = c2.number_input("Powtórzenia każdego przypadku", 1, 5, 1,
                           help="Wyniki modelu się różnią między uruchomieniami – 2–3 powtórzenia dają pewniejszą średnią.")
    skip_done = st.checkbox("Pomiń przypadki już przetestowane z tymi ustawieniami (wznawianie przerwanego testu)",
                            value=True)
    done = pl.done_keys(version, model, helper) if skip_done else set()
    todo = [(c, r) for c in cases if c["id"] in ids for r in range(1, reps + 1)
            if not all((c["id"], r, t) in done for t in techniques)]
    n_asst = sum(pl.calls_needed(c, r, techniques, helper, temperature)[0] for c, r in todo)
    n_help = sum(pl.calls_needed(c, r, techniques, helper, temperature)[1] for c, r in todo)
    n_keys = max(1, sum(1 for k in api_keys if k.strip()))
    st.info(f"Do zrobienia: **{len(todo)}** przypadków → **{n_asst}** zapytań do `{model}` i **{n_help}** do `{helper}` "
            f"(≈ {(n_asst + n_help) * (delay + 4) / 60:.0f} min).\n\n"
            f"Darmowy limit to ok. **20 zapytań dziennie na model i konto Google** – przy {n_keys} kluczu/kluczach "
            f"to ok. {20 * n_keys} na każdy model. Aktualne limity: aistudio.google.com/rate-limit. "
            "Gdy limit się skończy, wyniki zrobione do tej pory zostaną zapisane, a następnym razem test wznowi się od miejsca przerwania.")

    if st.button("Uruchom ewaluację", type="primary", disabled=not todo or not techniques):
        log_box = st.empty()
        logs = []

        def log(msg):
            logs.append(msg)
            log_box.code("\n".join(logs[-12:]))

        llm = get_llm(log)
        bar = st.progress(0.0)
        rows, errors, stopped = [], 0, None
        for i, (case, rep) in enumerate(todo, 1):
            try:
                rows += pl.evaluate_case(llm, case, version, system_prompt, techniques, rep, temperature, log)
            except pl.DailyQuotaExhausted as e:
                stopped = str(e)
                log(f"⛔ {e}")
                break
            except Exception as e:
                errors += 1
                log(f"❗ {case['id']}: {e}")
            bar.progress(i / len(todo))
        if stopped:
            st.warning(f"Test zatrzymany: {stopped}")
        if rows:
            path = pl.save_results(rows, version)
            st.success(f"Zapisano {len(rows)} wyników ({errors} błędów, {llm.calls} zapytań: "
                       + ", ".join(f"{m}: {n}" for m, n in llm.calls_by_model.items())
                       + f") w results/{path.name}")
            df = pd.DataFrame(rows)
            st.dataframe(df[["id", "technika", "powtorzenie", "liczba_pytan", "przed", "po", "kryteria",
                             "zmiana_pkt_proc", "json_czysty"]], hide_index=True)
            st.metric("Średnia zmiana (pkt %)", f"{df['zmiana_pkt_proc'].mean():+.1f}")
        else:
            st.error("Brak nowych wyników – sprawdź klucz API i log powyżej.")

# ---------------------------------------------------------------- 3. porównanie wersji

with tab_cmp:
    st.subheader("Porównanie wersji metapromptu")
    all_rows = pl.load_all_results()
    if not all_rows:
        st.info("Brak zapisanych wyników. Uruchom ewaluację w zakładce obok.")
    else:
        df = pd.DataFrame(all_rows)
        df["ustawienia"] = df["model_asystenta"].astype(str) + " / " + df["model_pomocniczy"].astype(str)
        if df["ustawienia"].nunique() > 1:
            ust = st.selectbox("Ustawienia modeli (porównujcie wersje tylko przy tych samych)",
                               sorted(df["ustawienia"].unique()))
            df = df[df["ustawienia"] == ust].reset_index(drop=True)
        summary = (df.groupby(["wersja", "technika"])
                   .agg(testy=("id", "count"),
                        proc_przed=("proc_przed", "mean"), proc_po=("proc_po", "mean"),
                        zmiana_pkt_proc=("zmiana_pkt_proc", "mean"),
                        poprawa=("zmiana_pkt_proc", lambda s: (s > 0).mean()),
                        pogorszenie=("zmiana_pkt_proc", lambda s: (s < 0).mean()),
                        sr_pytan=("liczba_pytan", "mean"),
                        json_czysty=("json_czysty", "mean"))
                   .reset_index())
        st.dataframe(summary.style.format({
            "proc_przed": "{:.0%}", "proc_po": "{:.0%}", "zmiana_pkt_proc": "{:+.1f}",
            "poprawa": "{:.0%}", "pogorszenie": "{:.0%}", "sr_pytan": "{:.1f}", "json_czysty": "{:.0%}"}),
            hide_index=True)
        st.bar_chart(summary.assign(etykieta=summary["wersja"] + " · " + summary["technika"])
                     .set_index("etykieta")[["proc_przed", "proc_po"]], stack=False)

        st.markdown("#### Szczegóły (do analizy błędów i ręcznej weryfikacji)")
        per_case = df.groupby(["id", "wersja"])["zmiana_pkt_proc"].mean().unstack()
        st.dataframe(per_case.style.format("{:+.0f}", na_rep="–"))

        sel = st.selectbox("Pokaż przypadek", range(len(df)),
                           format_func=lambda i: f"{df.at[i, 'id']} · {df.at[i, 'wersja']} · {df.at[i, 'technika']} · "
                                                 f"powt. {df.at[i, 'powtorzenie']} · {df.at[i, 'przed']}→{df.at[i, 'po']} "
                                                 f"({df.at[i, 'plik']})")
        r = df.iloc[sel]
        st.markdown(f"**Oryginał:** {r['prompt_oryginalny']}")
        st.markdown("**Pytania asystenta:**\n" + "\n".join(f"- {q}" for q in r["pytania"]))
        st.markdown(f"**Odpowiedź (rzeczywisty cel):** *{' | '.join(r['odpowiedzi'])}*")
        st.markdown("**Poprawiony prompt:**")
        st.code(r["prompt_poprawiony"], language=None, wrap_lines=True)
        left, right = st.columns(2)
        for col, title, out, oceny in [(left, f"Przed · {r['przed']}/{r['kryteria']}", r["wynik_przed"], r["oceny_przed"]),
                                       (right, f"Po · {r['po']}/{r['kryteria']}", r["wynik_po"], r["oceny_po"])]:
            with col:
                st.markdown(f"##### {title}")
                with st.container(height=380):
                    st.markdown(out)
                for o in oceny:
                    st.markdown(f"{'✅' if o.get('spelnione') else '❌'} **{o.get('kryterium')}** – {o.get('uzasadnienie')}")

        export = df.drop(columns=["wynik_przed", "wynik_po", "oceny_przed", "oceny_po"]).copy()
        for c in ["pytania", "odpowiedzi", "zalozenia"]:
            export[c] = export[c].apply(lambda x: " | ".join(x))
        st.download_button("Pobierz wyniki (CSV do Excela)", export.to_csv(index=False, sep=";").encode("utf-8-sig"),
                           "wyniki.csv", "text/csv")
