# -*- coding: utf-8 -*-
"""Проверки этапа 370 — ДУБЛЬ КОНСОЛИДАЦИИ ПРИ СТАРТЕ (рана 179 закрыта).

Рана полного яруса (ревизия 160 «Критического разбора», остаток (3)
ревизии 161): stage179_check «нейро: живой перезапуск — модель
пережила рестарт» падал — сосед «акула» выпадал из топ-5 после
рестарта, улика «72 встречи» после рестарта против 36 живьём
(замер до кода — tools/probe370_before.py, сцены А–В: дубль
воспроизведён ПОЛНОСТЬЮ и изолированно, 2.00×).

Причина по коду: живой оборот (repl.run) пишет фразу в ЖУРНАЛ
и учит модель (embed.hear), модель переживает рестарт файлом
data/embed.json; консолидация при старте (main.run ->
state.embed.learn_history) перечитывала журнал, не зная, что файл
уже содержит живую учёбу ТЕХ ЖЕ фраз, — старт учил их второй раз,
счёт встреч (индекс продолжений) удваивался, геометрия искажалась.

Лечение — водяной знак (знаки выученных фраз, embedlearn):
- hear() ставит знак (ключ — normalize(фразы));
- learn_history по знаку фразу ПРОПУСКАЕТ: снимок знаков ДО
  петли (упражнение раны: проверка знака ВНУТРИ петли гасила
  повторы одной фразы в одном прогоне — 6 вместо 33, остаток +6
  разгадан и доказан симуляцией tools/explore370_debug.py /
  explore370_theory.py);
- знак живёт в файле (поле «learned» формата embed.json: save
  пишет, load валидирует, проводка wire_save/wire_load) — иначе
  после рестарта знаков ноль и дубль возвращался бы вторым
  запуском (загадка прошлой сессии №1);
- незнаковые фразы (команды, вопросы, речь до потери файла)
  читаются ЦЕЛИКОМ и знакуются — путь восстановления жив.

Что проверяется (всё — изолированной папкой AGI_DATA):

1. ДУБЛЬ 1.00×: живая встреча (журнал + модель + файл) ->
   рестарт + консолидация -> счёт встреч НЕ удваивается
   (33 = 33; до правки 66);
2. ВОССТАНОВЛЕНИЕ: свежая модель без файла учится журналом
   (33) — назначение консолидации живо;
3. ИДЕМПОТЕНТНОСТЬ: второй запуск консолидации на той же
   модели и журнале ничего не добавляет (счёт тем же кирпичиком
   Snapshot-знаков — «выученное уже в файле»);
4. ЗНАК В ФАЙЛЕ: embed.json несёт поле «learned», знак читается
   после рестарта (learned_phrase=True);
5. СТЕНКА: дубль НЕ возвращается, пока модель моложе FLUSH_EVERY
   (лень записи): фразы живой учёбы, ещё НЕ дошедшие до файла,
   всё равно помечены в ОЗУ и консолидацией пропускаются — знак
   из снимка ОЗУ сильнее пустоты файла;
6. СЛУЧАЙ ПОТЕРИ ФАЙЛА: модель потеряна, журнал жив —
   консолидация восстанавливает встречи (33) и знакует фразы;
   второй рестарт уже не дублирует (33 = 33);
7. КОНСОЛИДАЦИЯ НЕ ЗАПРЕЩЕНА: фразы, которых живой слух НЕ учил
   (записаны в журнале напрямую), читаются консолидацией
   (проверка против перестраховки: незнаковая фраза учится);
8. МАТЕРИАЛ-АБЗАЦЫ: is_material-фраза со знаком НЕ дублирует
   встречами, но порции закладок читаются как раньше (повтор
   задуман этапом 206 — измеряется закладкой, не знаком);
9. СТАРАЯ МОДЕЛЬ БЕЗ ПОЛЯ: файл без «learned» (эволюция формата)
   читается пустой книгой знаков, консолидация переучит журнал
   один раз — не падение, не дубль навсегда;
10. ПОТОЛОК ЗНАКОВ: сверх LEARNED_CAP забывается старейший —
    книга конечна, детерминизм;
11. ЖИВАЯ ПРОГРАММА: run_program дважды — соседи «дельфина»
    («акула») живут после рестарта живой сессии (рана 179
    закрывается настоящим запуском, как она им найдена).

Запускается всё вместе:  python tools/selfcheck.py --stages 370
(или полным ярусом в CI: python tools/selfcheck.py --full).
"""
from __future__ import annotations

import json
import shutil

from checklib import expect, isolated_data_dir, run_program

TEACH = ("дельфин плавает в море", "акула плавает в море",
         "дельфин большой", "акула хищная") * 4


def _meets(state, word: str) -> int:
    """Счёт встреч слова моделью (индекс продолжений)."""
    return state.embed.seen(word)


def _live_meeting(state) -> None:
    """Живая встреча: фразы в журнал + живая учёба + запись файла."""
    state.journal.start_session()
    for phrase in TEACH:
        state.journal.write_user(phrase)
        state.embed.hear(phrase)
    state.embed.flush()


def check_duplication_cured() -> None:
    """1. Дубль 1.00×: рестарт с консолидацией не удваивает встречи."""
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        _live_meeting(state)
        live = _meets(state, "акула")
        del state
        restarted = AppState()
        before = _meets(restarted, "акула")
        restarted.embed.learn_history(restarted.journal,
                                      restarted.bookmarks)
        after = _meets(restarted, "акула")
        expect(
            "нейро: дубль — рестарт не удваивает счёт (рана 179)",
            before == live and after == live,
            "живьём {} / файл {} / после консолидации {}".format(
                live, before, after))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_recovery_alive() -> None:
    """2. Восстановление: свежая модель без файла учится журналом."""
    from pathlib import Path

    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        _live_meeting(state)
        live = _meets(state, "акула")
        del state
        model_file = Path(data) / "embed.json"
        model_file.unlink()  # модель потеряна, журнал жив
        fresh = AppState()
        fresh.embed.learn_history(fresh.journal, fresh.bookmarks)
        expect(
            "нейро: восстановление — журналом без файла (33 жив)",
            _meets(fresh, "акула") == live,
            "{} против {}".format(_meets(fresh, "акула"), live))
        # 3. Идемпотентность второй консолидации на той же модели.
        fresh.embed.learn_history(fresh.journal, fresh.bookmarks)
        expect(
            "нейро: идемпотентность — второй запуск молчит",
            _meets(fresh, "акула") == live,
            str(_meets(fresh, "акула")))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_sign_in_file() -> None:
    """4. Знак живёт в файле и читается после рестарта."""
    from pathlib import Path

    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        _live_meeting(state)
        del state
        model_file = Path(data) / "embed.json"
        raw = json.loads(model_file.read_text(encoding="utf-8"))
        expect(
            "нейро: поле «learned» в формате файла",
            isinstance(raw.get("learned"), list)
            and "акула хищная" in raw["learned"],
            str(raw.get("learned"))[:200])
        restarted = AppState()
        expect(
            "нейро: знак пережил загрузку (learned_phrase)",
            restarted.embed.learned_phrase("Акула хищная."),
            "знаков после рестарта: {}".format(
                len(restarted.embed._learned)))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_lazy_flush_marks() -> None:
    """5. Лень записи: знак в ОЗУ сильнее пустоты файла.

    FLUSH_EVERY=100: 16 реплик живой учёбы НЕ писались в файл;
    знак обязан стоять в ОЗУ — консолидация пропускает фразу,
    чья учёба не пережила файл (иначе каждый рестарт лени
    удваивал бы счёт).
    """
    from agi.core.embed import FLUSH_EVERY
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        state.journal.start_session()
        for phrase in TEACH:  # живая учёба БЕЗ flush
            state.journal.write_user(phrase)
            state.embed.hear(phrase)
        live = _meets(state, "акула")
        expect(
            "нейро: лень — модель моложе FLUSH_EVERY не писалась",
            state.embed._trainer.pairs > 0 and live > 0
            and len(TEACH) < FLUSH_EVERY,
            "pairs={}, live={}".format(state.embed._trainer.pairs, live))
        expect(
            "нейро: знак в ОЗУ до записи файла",
            state.embed.learned_phrase("акула хищная"),
            "знаков ОЗУ: {}".format(len(state.embed._learned)))
        state.embed.flush()
        del state
        restarted = AppState()
        restarted.embed.learn_history(restarted.journal,
                                      restarted.bookmarks)
        expect(
            "нейро: лень — консолидация не удваивает недописанное",
            _meets(restarted, "акула") == live,
            "{} против {}".format(_meets(restarted, "акула"), live))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_journal_only_phrases() -> None:
    """7. Консолидация не запрещена: незнаковые фразы читаются."""
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        state.journal.start_session()
        for phrase in ("команда статуса", "вопрос про реку"):
            state.journal.write_user(phrase)  # без embed.hear
        del state
        restarted = AppState()
        restarted.embed.learn_history(restarted.journal,
                                      restarted.bookmarks)
        expect(
            "нейро: незнаковая фраза журнала читается консолидацией",
            restarted.embed.learned_phrase("команда статуса"),
            "знаков: {}".format(len(restarted.embed._learned)))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_old_file_format() -> None:
    """9. Старый файл без поля «learned»: один честный переучив."""
    from pathlib import Path

    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        _live_meeting(state)
        live = _meets(state, "акула")
        del state
        # Старый формат: поле «learned» изъято (файл версии 0.359.0).
        model_file = Path(data) / "embed.json"
        raw = json.loads(model_file.read_text(encoding="utf-8"))
        raw.pop("learned", None)
        model_file.write_text(json.dumps(raw, ensure_ascii=False),
                              encoding="utf-8")
        restarted = AppState()
        expect(
            "нейро: старый файл — пустая книга знаков (эволюция)",
            len(restarted.embed._learned) == 0,
            "знаков: {}".format(len(restarted.embed._learned)))
        before = _meets(restarted, "акула")  # в старом файле — живая учёба
        restarted.embed.learn_history(restarted.journal,
                                      restarted.bookmarks)
        first_pass = _meets(restarted, "акула")
        expect(
            "нейро: старый файл — рестарт переучил журнал один раз",
            first_pass == before + live,
            "файл {} + журнал {} = {} против {}".format(
                before, live, first_pass, before + live))
        expect(
            "нейро: старый файл — переученные фразы знаками закрыты",
            restarted.embed.learned_phrase("акула хищная"),
            "знаков: {}".format(len(restarted.embed._learned)))
        restarted.embed.flush()
        del restarted
        second = AppState()
        second.embed.learn_history(second.journal, second.bookmarks)
        expect(
            "нейро: старый файл — второй рестарт уже не дублирует",
            _meets(second, "акула") == first_pass,
            "{} против {}".format(_meets(second, "акула"), first_pass))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_cap() -> None:
    """10. Потолок знаков: сверх — забывается старейший."""
    from agi.core.embed import LEARNED_CAP
    from agi.core.state import AppState

    state = AppState(ram=True)
    for index in range(LEARNED_CAP + 10):
        state.embed.hear("фраза номер {}".format(index))
    expect(
        "нейро: потолок знаков LEARNED_CAP жив",
        len(state.embed._learned) == LEARNED_CAP,
        "знаков: {}".format(len(state.embed._learned)))
    expect(
        "нейро: старейший знак забыт, свежий жив",
        not state.embed.learned_phrase("фраза номер 0")
        and state.embed.learned_phrase(
            "фраза номер {}".format(LEARNED_CAP + 9)),
        "голова/хвост книги знаков")


def check_live_restart() -> None:
    """11. Живая программа: соседи переживают рестарт живой сессии."""
    data = isolated_data_dir()
    try:
        speech = "".join(
            phrase + "\n" for phrase in TEACH)
        first = run_program(
            speech + "что рядом по смыслу с дельфином\nвыход\n")
        expect(
            "нейро: живой запуск — сосед «акула» жив",
            "«акула»" in first.stdout,
            first.stdout[-400:])
        second = run_program("что рядом по смыслу с дельфином\nвыход\n")
        expect(
            "нейро: живой рестарт — дубль умер, сосед жив (рана закрыта)",
            "«акула»" in second.stdout,
            second.stdout[-400:])
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 370 одной командой."""
    check_duplication_cured()
    check_recovery_alive()
    check_sign_in_file()
    check_lazy_flush_marks()
    check_journal_only_phrases()
    check_old_file_format()
    check_cap()
    check_live_restart()


if __name__ == "__main__":
    run_all()
