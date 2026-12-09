# -*- coding: utf-8 -*-
"""Проверки этапа 171 (сюрприз как цель любопытства) после слияния 185.

Разрыв 7 разбора (docs/Критический разбор.md): собственные цели Агни
росли только из СПРОСА пользователя — автономности без
человека-спрашивателя не было. Этап 171 замкнул петлю: удивление
предсказателя опыта стало материалом СОБСТВЕННОЙ цели. Этап 182 дал
голосу любопытства обучаемый субстрат (WHY_EMBED — ошибка нейро-
модели смысла), этап 185 (шаг 6 столпа «Обучаемая основа») убрал
табличный голос: ОДИН ученик порядка — ОДИН голос любопытства.

Что проверяется (живые пробы одного ученика):

1. УДИВЛЕНИЕ КОПИТСЯ: слова непредвиденной реплики (прогноз был,
   но не угадал) получают по счёту; порог отделяет интерес от шума;
2. ЧЕСТНОСТЬ УДИВЛЕНИЯ: попадание и молчание не считаются;
3. ПРИЧИНА ЦЕЛИ: «спрос» и «интерес модели» живут в файле и честно
   называются баннером; причина не меняется повторной постановкой
   (старая причина «интерес» в файлах доживает свой век честно);
4. СПРОС ГЛАВНЕЕ: цель из карты незнания имеет право первого хода;
5. ЦЕЛЬ ИЗ ЛЮБОПЫТСТВА: без спроса сюрприз становится целью,
   строка честная, факт закрывает её событием в живом обороте;
6. ИЗВЕСТНОЕ НЕ ЦЕЛЬ: слово с фактом пропускается;
7. ФОРМАТ ФАЙЛА: новый формат с причиной читается, прежний
   {слово: спрос} читается как спрос (совместимость без слома),
   чужой формат отбрасывается, цель переживает перезапуск;
8. ЖИВАЯ ПРОГРАММА: непредсказуемая речь первой встречи рождает
   цель любопытства в баннере второй, научение закрывает её
   в третьей — петля «удивление → цель → знание» живой программой.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path

from checklib import expect, isolated_data_dir, repl_turn, run_program


def check_surprise_counts() -> None:
    """Удивление копится на промахах и молчит на угаданном/молчании."""
    from agi.core.embed import Embed

    one = Embed()
    one.hear("москва это столица россии")       # молчание: опыта нет
    one.hear("зуквуф кланд ристо")              # промах: прогноз был
    ok = one.curious() == []                     # все слова — по одному разу
    one.hear("зуквуф шорпо дан")                # снова промах с тем же словом
    curious = dict(one.curious())
    ok = ok and curious.get("зуквуф") == 2      # порог пройден
    ok = ok and "шорпо" not in curious and "дан" not in curious
    # Попадание не удивляет: повтор предсказуемой реплики.
    two = Embed()
    two.hear("москва это столица россии")
    two.hear("москва это столица россии")       # попадание
    ok = ok and two.curious() == []
    expect("любопытство: удивление копится на промахах", ok,
           "дважды непредвиденное слово — кандидат; угаданное — нет")


def check_goal_reason() -> None:
    """Причина цели живёт в строке баннера и не меняется повтором."""
    from agi.core.state import AppState
    from agi.core.owngoals import WHY_ASK, WHY_INTEREST

    state = AppState(ram=True)
    ok = state.owngoals.set_goal("коралл", 2, why=WHY_ASK)
    line = state.owngoals.line(state)
    ok = ok and "спрашивали в 2 зонах" in line
    ok = ok and "интересно самой" not in line
    fresh = AppState(ram=True)
    ok = ok and fresh.owngoals.set_goal("риф", 3, why=WHY_INTEREST)
    free_line = fresh.owngoals.line(fresh)
    ok = ok and "3 раза удивлялась" in free_line
    ok = ok and "стало интересно самой" in free_line
    # Причина одна и не меняется: интерес не переименован спросом.
    fresh.owngoals.set_goal("риф", 5, why=WHY_ASK)
    ok = ok and "удивлялась" in fresh.owngoals.line(fresh)
    # Чужая причина не принимается.
    odd = AppState(ram=True)
    ok = ok and not odd.owngoals.set_goal("риф", 3, why="прихоть")
    expect("любопытство: причина цели честна", ok,
           "спрос и интерес называются своими словами")


def check_ask_first() -> None:
    """Спрос главнее: цель из карты — первый ход, любопытство ждёт."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("что такое зуквуф", state)     # зона спроса
    repl_turn("что такое зуквуф", state)     # спрос вырос
    repl_turn("москва это столица россии", state)
    repl_turn("зуквуф кланд ристо", state)  # и сюрприз копится
    repl_turn("зуквуф шорпо дан", state)
    asked = state.owngoals.set_from_map(state)
    ok = asked is not None                   # спрос-цель поставлена
    ok = ok and state.owngoals.count() == 1
    quiet = state.owngoals.set_from_curiosity(state)
    ok = ok and quiet is None                # цель уже есть — любопытство молчит
    # Спрос главнее ВО ВСЕХ ФОРМАХ: цели нет, но спрашиваемый пробел
    # жив (его строка зовёт узнать) — любопытство всё равно молчит.
    fresh = AppState(ram=True)
    repl_turn("что такое зуквуф", fresh)     # зона есть, спрос мал
    repl_turn("москва это столица россии", fresh)
    repl_turn("зуквуф кланд ристо", fresh)
    repl_turn("зуквуф шорпо дан", fresh)    # сюрприз с порогом готов
    ok = ok and fresh.owngoals.set_from_curiosity(fresh) is None
    expect("любопытство: спрос главнее интереса", ok,
           "и цель, и пробел спрашиваются раньше интереса")


def check_curiosity_goal() -> None:
    """Тишина спроса: сюрприз становится целью и закрывается фактом."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    # Этап 186 (глубина 3): городские определения («X это столица Y»)
    # предсказываются после ОДНОЙ реплики — коллокация значения
    # («москва -> столица») выучивается из эха собственного ответа
    # («Услышал и запомнил: «москва» — это — «столица россии»»),
    # и «столица» больше не удивляет: модель честно стала умнее.
    # Честный сюрприз глубины 3 — слово при МЕНЯЮЩИХСЯ продолжениях:
    # «люблю» в трёх мнениях всегда стоит в начале фразы (никогда
    # ничьё продолжение — предсказать его неоткуда), а его спутники
    # всё время новые. Мнения отвечены (зон спроса нет), ответ
    # цитирует продолжение («флейту — люблю»), а не коллокацию
    # «X -> люблю» — удивление копится честно.
    repl_turn("я люблю флейту", state)
    repl_turn("я люблю море", state)
    repl_turn("я люблю горы", state)
    word = state.owngoals.set_from_curiosity(state)
    ok = word is not None and word == "люблю"
    ok = ok and state.owngoals.count() == 1
    line = state.owngoals.line(state)
    ok = ok and "стало интересно самой" in line
    # Этап 182 (голос нейро-основы главнее таблиц): тот же сценарий
    # ставит цель причиной «интерес модели» — «моя нейро-модель
    # смысла 2 раза ошибалась».
    ok = ok and ("2 раза удивлялась" in line
                 or "нейро-модель смысла 2 раза ошибалась" in line)
    # Факт закрывает цель событием в живом обороте реплики.
    reply = repl_turn("люблю это сильное чувство", state)
    ok = ok and "Моя цель выполнена" in reply
    ok = ok and state.owngoals.count() == 0
    expect("любопытство: сюрприз — цель, знание — событие", ok,
           "петля «удивление → цель → знание» замкнулась")


def check_known_not_goal() -> None:
    """Известное слово (с фактом) целью не становится — кандидат пропущен."""
    from agi.core.state import AppState

    state = AppState(ram=True)
    repl_turn("москва это столица россии", state)
    repl_turn("париж это столица франции", state)
    repl_turn("берлин это столица германии", state)  # «столица»: 2 удивления
    repl_turn("столица это главный город", state)    # ...и факт у слова
    word = state.owngoals.set_from_curiosity(state)
    ok = word is None                     # единственный кандидат пропущен
    ok = ok and state.owngoals.count() == 0
    ok = ok and not state.owngoals.has("столица")
    expect("любопытство: известное — не цель", ok,
           "факт у слова — кандидат пропущен, цель не поставлена")


def check_file_format() -> None:
    """Формат с причиной читается; прежний — совместим; мусор — пуст."""
    from agi.core.owngoals import OwnGoals

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "owngoals.json"
        one = OwnGoals(path=path)
        from agi.core.owngoals import WHY_INTEREST
        one.set_goal("коралл", 2)
        one.set_goal("риф", 3, why=WHY_INTEREST)
        two = OwnGoals(path=path)
        ok = two.has("коралл") and two.demand("риф") == 3
        line_text = path.read_text(encoding="utf-8")
        ok = ok and '"why"' in line_text      # причина в файле
        # Прежний формат {слово: спрос} читается как спрос.
        path.write_text(json.dumps({"малахит": 3}),
                        encoding="utf-8")
        three = OwnGoals(path=path)
        ok = ok and three.has("малахит") and three.demand("малахит") == 3
        # Чужой формат молча отбрасывается.
        path.write_text('{"коралл": "много"}', encoding="utf-8")
        ok = ok and OwnGoals(path=path).count() == 0
    expect("любопытство: формат целей с причиной", ok,
           "новый и прежний форматы читаются, мусор — пуст")


def check_live_program() -> None:
    """Живая программа: удивление первой встречи — цель второй, знание — третьей."""
    data = isolated_data_dir()
    try:
        # Этап 186: честный сюрприз глубины 3 — «люблю» при меняющихся
        # продолжениях (мнения; обоснование — check_curiosity_goal):
        # первая встреча отвечает мнениями (спроса нет), слово цели
        # дважды непредсказано.
        first = run_program(
            "я люблю флейту\n"
            "я люблю море\n"
            "я люблю горы\n"
            "выход\n").stdout
        ok = "Услышал" in first
        # Вторая встреча: спроса нет — цель любопытства в баннере
        # с честной причиной.
        second = run_program("статус\nвыход\n").stdout
        ok = ok and "Моя цель — узнать, что такое «люблю»" in second
        ok = ok and "стало интересно самой" in second
        # Третья встреча: научение закрывает цель событием.
        third = run_program(
            "люблю это сильное чувство\nвыход\n").stdout
        ok = ok and "Моя цель выполнена: «люблю» — спасибо!" in third
    finally:
        shutil.rmtree(data, ignore_errors=True)
    expect("любопытство: живая петля трёх встреч", ok,
           "удивление → цель → знание живой программой")


def run_all() -> None:
    """Все проверки этапа 171 — одной строкой для tools/selfcheck.py."""
    check_surprise_counts()
    check_goal_reason()
    check_ask_first()
    check_curiosity_goal()
    check_known_not_goal()
    check_file_format()
    check_live_program()
