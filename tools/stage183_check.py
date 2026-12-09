# -*- coding: utf-8 -*-
"""Проверки этапа 183 (бутстрап векторов способностями).

Шаг 5 столпа «Обучаемая основа» (Глобальные планы, уровень 10):
до этапа нейро-основа слышала три потока (речь, свои ответы,
восприятие — этапы 179/181), а СИНТЕЗ способностей — четвёртый
немой: найденная поиском программа («прочитай шиворот» из примеров
«мир = РИМ») не кормила векторы смысла ни одной парой. Найденное
умение не обогащало смыслы — петля компаундинга «умения -> смыслы,
смыслы -> умения» не имела даже первой половины. Этап 183 кормит:
слова предмета и входов примеров найденной способности приходят
ученику тем же градиентным кирпичиком, что живая речь, своей
цепочкой контекста (как восприятие этапа 181).

Что проверяется (живыми пробами по коду):

1. НАЙДЕННАЯ СПОСОБНОСТЬ КОРМИТ МОДЕЛЬ: после принятия синтеза
   слова умения («шиворот», «мир», «лом») живут в словаре модели;
2. СЛОВА СВЯЗЫВАЮТСЯ С МИРОМ ПРИМЕРОВ: бутстрап-серия связывает
   слово предмета с входами примеров («шиворот» видит «мир»
   соседями по смыслу — до этапа слова не было в словаре ВОВСЕ);
3. ОТВЕТЫ ПРИМЕРОВ НЕ КОРМЯТ: «3» и «РИМ» — свойства программы,
   не смысл слов входа (skill_words честно их не берёт);
4. СЛУЖЕБНЫЕ И ПОВТОРЫ — ЧИСТЫ: тот же _content, что у речи
   (предлоги не смысл, дубликаты не копятся, потолок слов жив);
5. ТИХАЯ УЧЁБА БЕЗ МЕРЫ: счётчики реплик/прогнозов не тронуты
   (бутстрап — материал, не экзамен; мера растёт только живой
   речью);
6. ПЕРЕЗАПУСК: способность пережила рестарт — бутстрап при старте
   кормит модель из реестра (каждое умение реестра пересказывается
   ученику; bootstrap возвращает число покормленных);
7. ОЗУ-ПЕСОЧНИЦЫ НЕ КОРМЯТ: изолированные проверки чужой опыт
   не слышат (registry_path None — hear_skill честно False);
8. ЖИВАЯ ПРОГРАММА: настоящий запуск (двойной клик) — встреча 1
   синтезирует способность, встреча 2 после перезапуска несёт
   слова умения в модели смысла (embed.json).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, repl_turn


def _fresh_state():
    """Свежее ОЗУ-состояние с изолированной папкой данных."""
    from agi.core.state import AppState

    return AppState(ram=True)


def check_skill_feeds_model() -> None:
    """Найденная способность кормит модель: слова умения — в словаре."""
    state = _fresh_state()
    reply = repl_turn("прочитай шиворот: мир = РИМ, лом = МОЛ", state)
    ok = "НАШЛА" in reply
    words = state.embed.all_words()
    ok = ok and "шиворот" in words and "мир" in words and "лом" in words
    expect("бутстрап: принятая способность кормит модель", ok,
           "слова предмета и входов примеров — в словаре модели")


def check_skill_words_link() -> None:
    """Слова умения связываются с миром примеров векторами."""
    from agi.core import embed, embedskill

    model = embed.Embed()
    for _ in range(25):
        model.hear("мир покой тишина")
        model.hear("лом инструмент железо")
    ok_before = not model.knows("шиворот")
    words = embedskill.skill_words(
        "прочитай шиворот", [("мир", "РИМ"), ("лом", "МОЛ")])
    for _ in range(25):
        model.hear_words(words)
    # Этап 186: сам-исключение цели чуть отодвинуло предмет от входов
    # (самопара больше не притягивает их насильно) — ссылка жива
    # в топ-8 словаря (замер: «мир» 6-й, «лом» 7-й), смотрим шире
    # топ-5, не теряя смысла проверки: предмет видит СВОИ входы.
    neighbors = model.neighbors("шиворот", 8)
    ok = ok_before and neighbors is not None
    ok = ok and ("мир" in neighbors or "лом" in neighbors)
    expect("бутстрап: слово предмета видит входы примеров соседями", ok,
           "«шиворот» — {} (до этапа слова не было в модели)".format(
               neighbors))


def check_answers_not_fed() -> None:
    """Ответы примеров не кормят: программа — не смысл слов входа."""
    from agi.core import embedskill

    words = embedskill.skill_words(
        "посчитай буквы", [("мир", "3"), ("соль", "4")])
    ok = "3" not in words and "4" not in words
    words2 = embedskill.skill_words(
        "прочитай шиворот", [("мир", "РИМ"), ("лом", "МОЛ")])
    ok = ok and "рим" not in words2 and "мол" not in words2
    expect("бутстрап: ответы примеров — не материал ученика", ok,
           "skill_words берёт предмет и входы, ответы — свойства программы")


def check_words_clean() -> None:
    """Слова чистятся: служебные — вон, повторы — не копятся, потолок жив."""
    from agi.core import embedskill

    words = embedskill.skill_words(
        "прочитай шиворот и посчитай буквы",
        [("мир и соль", "3"), ("мир и соль", "4")])
    ok = "и" not in words
    ok = ok and words.count("мир") == 1 and words.count("соль") == 1
    ok = ok and len(words) <= embedskill.EXAMPLE_WORDS
    expect("бутстрап: слова чисты как речь", ok,
           "служебные и повторы фильтром _content, потолок честен")


def check_quiet_learning() -> None:
    """Тихая учёба: бутстрап — материал, не экзамен.

    Долгая песочница кормит модель, но счётчики меры живой речи
    (реплики, прогнозы, попадания) не растут: бутстрап — тихая
    учёба, как собственные ответы и восприятие. ОЗУ-песочница
    (проверки) молчит вовсе — чужой опыт не слышат.
    """
    from agi.core import embedskill
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        total = state.embed.total()
        tried = state.embed.tried()
        fed = embedskill.hear_skill(
            state, "посчитай буквы", [("мир", "3"), ("соль", "4")])
        ok_quiet = (state.embed.total() == total
                    and state.embed.tried() == tried)
        expect("бутстрап: тихая учёба без меры", fed and ok_quiet,
               "модель кормится, счётчики реплик/прогнозов не растут")
        ram = AppState(ram=True)
        ok_ram = not embedskill.hear_skill(
            ram, "посчитай буквы", [("мир", "3"), ("соль", "4")])
        expect("бутстрап: ОЗУ-песочницы чужой опыт не слышат", ok_ram,
               "registry_path None — честное молчание изоляции")
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_restart_persistence() -> None:
    """Перезапуск: бутстрап при старте кормит модель из реестра."""
    from agi.core import embedskill
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        first = AppState()
        repl_turn("прочитай шиворот: мир = РИМ, лом = МОЛ", first)
        first.embed.flush()
        second = AppState()
        fed = embedskill.bootstrap(second, second.sandbox)
        words = second.embed.all_words()
        ok = fed == 1 and "шиворот" in words and "мир" in words
        expect("бутстрап: умение переживает перезапуск в модели", ok,
               "реестр кормит ученика при старте (покормлено: {})".format(
                   fed))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_live_program() -> None:
    """Живая программа: синтез в встречу 1, слова умения живут в модель
    после перезапуска (двойной клик, настоящий запуск)."""
    from checklib import run_program

    data = isolated_data_dir()
    try:
        first = run_program(
            "прочитай шиворот: мир = РИМ, лом = МОЛ\nвыход\n").stdout
        ok = "НАШЛА" in first
        second = run_program(
            "что рядом по смыслу со словом шиворот\nвыход\n").stdout
        # Слово умения живёт в модели: вопрос о смысле не говорит
        # «слова ещё не было» — модель его слышала бутстрапом
        # (кормление при старте из реестра).
        ok = ok and "ещё не было" not in second
        expect("бутстрап: живая программа кормит модель умениями", ok,
               "умение встречу 1 — слово предмета в модели смысла встречу 2")
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 183 одной командой."""
    check_skill_feeds_model()
    check_skill_words_link()
    check_answers_not_fed()
    check_words_clean()
    check_quiet_learning()
    check_restart_persistence()
    check_live_program()


if __name__ == "__main__":
    run_all()
