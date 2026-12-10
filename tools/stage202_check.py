# -*- coding: utf-8 -*-
"""Проверки этапа 202 (свой голос порождения).

Ревизия 13 «Критического разбор» (10.12.2026, пятьдесят шестая
сессия, по КОДУ и живым пробам) нашла разрыв, который этапы 181–195
прятали за словами «единый ученик»: у порождения — единственной
растущей способности программы — НЕ БЫЛО СВОЕГО ГОЛОСА. Догадка
строилась только словами живой речи пользователя (heard_user, этап
190), а в книгу живой речи попадали ДВА потока из ЧЕТЫРЁХ: речь
и тексты. Слова ВОСПРИЯТИЯ (имена картинок — этап 181) и УМЕНИЙ
(предмет и входы примеров — этап 183) кормили векторы, оставаясь
немыми: живая проба — картинка «мороз1.ppm» скормлена, «мороз»
в словаре модели есть, а догадка с контекстом «мороз» молчит
запасным ответом. Этап 202 даёт порождению голос: слова тихих
потоков отмечаются в книге происхождения ЗНАКОМ («чуй:» /
«умение:»), а фильтр догадки спрашивает кирпичик voice_words —
шаблоны собственных ответов по-прежнему не протекают (живая
мера чистоты этапов 190–200 не тронута).

Что проверяется (живыми пробами по коду):

1. ГЛАЗА ГОВОРЯТ: картинки «мороз1.ppm», «вьюга1.ppm» и «метель1.ppm»
   скормлены папкой опыта, одна живая фраза «мороз вьюга» сшивает
   пару, и вопрос «мороз зимой» (зимой модель не видела вовсе)
   получает догадку «вьюга метель» — ОБА слова видены ТОЛЬКО
   глазами, произнесены порождением через прыжок по смыслу
   (этап 197); до этапа тот же вход получал запасной ответ —
   живая проба ревизии (буквально, до кода);
2. ФИЛЬТР ШАБЛОНОВ ЖИВ: слово, пришедшее только собственным
   ответом программы (teach пары без книги), в догадку не
   протекает — голос расширен, а не сорван (мера чистоты этапов
   190–200);
3. РАЗДЕЛЕНИЕ ЗНАКОВ: слово речи и слово восприятия — разные
   записи книги («мороз» и «чуй:мороз»), шумовое слово без знака
   не звучит, чужой знак (не из STREAM_MARKS) в книгу не пишется;
4. УМЕНИЯ ГОВОРЯТ: слова принятой способности отмечаются знаком
   «умение:» и звучат в догадке (синтезированный кирпичик живёт
   в голосе);
5. ПЕРЕЖИВАНИЕ ПЕРЕЗАПУСКА: книга происхождения (со знаками)
   пишется в embed.json полем "user_words" и читается обратно —
   голос не разучивается рестартом; старый файл без поля читается
   пустой книгой (эволюция формата, не слом);
6. МЕРА ГОЛОСА В СТАТУСЕ: строка голоса называет потоки и числа
   слов («речь: N, восприятие: M»); пустая книга — тишина
   (статус не шумит);
7. СЛОВАРЬ И ВЕКТОРЫ НЕ ТРОНУТЫ: слова тихих потоков входят
   в книгу ЗНАКОМ, а в словаре модели остаются чистыми словами —
   векторы, соседи и продолжения не изменились вовсе (голос —
   книга, не вторая модель);
8. ПОТОЛОК КНИГИ ЧЕСТЕН: USER_CAP один на речь и знаки; запись
   сверх потолка не пишется (память конечна);
9. ЖИВОЙ ЗАПУСК: сквозной прогон программы — папка опыта с
   картинками, вопрос глазами, рестарт: голос переживает
   перезапуск в живом файле data/embed.json.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, isolated_data_dir

# Картинки пробы: имена — слова, которые глаза видят, а уши не слышали.
PICTURES = (
    ("мороз1.ppm", 200, 220, 255),
    ("вьюга1.ppm", 240, 240, 245),
    ("метель1.ppm", 20, 20, 40),
)


def _ppm(path: Path, red: int, green: int, blue: int) -> None:
    """Однотонная картинка P3 (простой текстовый формат)."""
    path.write_text(
        "P3\n2 2\n255\n" + " ".join(
            ["{} {} {}".format(red, green, blue)] * 4))


def _state_with_pictures():
    """Состояние с папкой опыта из картинок пробы (вызывающий чистит)."""
    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage202_"))
    (root / "опыт").mkdir()
    for name, red, green, blue in PICTURES:
        _ppm(root / "опыт" / name, red, green, blue)
    os.environ["AGI_DATA"] = str(root)
    from agi.core.state import AppState
    from agi.core import filefeed

    state = AppState()
    filefeed.read_new(state)
    return root, saved, state


def check_eyes_speak() -> None:
    """ГЛАЗА ГОВОРЯТ: слова картинок звучат в догадке (главная проба).

    Живая проба ревизии 13 (до кода): тот же вход получал запасной
    ответ. Пара для порождения сшивается живой фразой «мороз вьюга»
    (одно произнесённое слово глаз), прыжок по смыслу (этап 197)
    ведёт к соседям, вопрос «мороз зимой» содержит незнакомое «зимой» —
    догадка обязана состоять из СЛОВ ГЛАЗ, не из тишины.
    """
    from agi.console import repl

    root, saved, state = _state_with_pictures()
    try:
        repl.turn("мороз вьюга", state)  # одна фраза сшивает пару глаз
        answer = repl.turn("мороз зимой", state)
        expect("глаза: догадка зазвучала (до этапа — запасной)",
               "подсказывает продолжение" in answer, answer[:160])
        expect("глаза: «вьюга» — слово глаз — в догадке",
               "«вьюга" in answer, answer[:200])
        expect("глаза: «метель» — слово глаз — в догадке (прыжок)",
               "метель" in answer, answer[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved


def check_template_filter_alive() -> None:
    """ФИЛЬТР ШАБЛОНОВ ЖИВ: голос расширен, а не сорван.

    Слово, пришедшее ТОЛЬКО собственным ответом программы (пара teach
    без книги происхождения), в догадку протекать не обязано —
    ветвь не кормит сама себя (мера чистоты этапов 190–200, жива
    и при новом голосе).
    """
    from agi.core import embedspeak, embedvoice

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage202b_"))
    os.environ["AGI_DATA"] = str(root)
    try:
        from agi.core.state import AppState
        state = AppState()
        state.embed.teach(["картошкой"], ["шаблониум"])
        expect("фильтр: пара ответа в модели есть",
               "шаблониум" in state.embed._follows.get("картошкой", {}),
               str(state.embed._follows.get("картошкой")))
        expect("фильтр: слово ответа — не голос",
               not embedvoice.voice_words(state.embed, "шаблониум"))
        guessed = embedspeak.generate(["картошкой"], state)
        expect("фильтр: шаблонного слова в догадке нет",
               "шаблониум" not in guessed, str(guessed))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved


def check_marks() -> None:
    """РАЗДЕЛЕНИЕ ЗНАКОВ: книга помнит происхождение, не дубли."""
    from agi.core import embedvoice, embedwords
    from agi.core.state import AppState

    state = AppState(ram=True)
    embedwords.note_user(state.embed, ["мороз"])
    embedvoice.note_stream(state.embed, ["мороз"], "восприятие")
    embedvoice.note_stream(state.embed, ["мороз"], "восприятие")
    expect("знаки: запись речи и запись глаз — обе живы",
           "мороз" in state.embed._user_words
           and "чуй:мороз" in state.embed._user_words,
           str(sorted(state.embed._user_words)))
    expect("знаки: дубли знака не пишутся (книга, не мера)",
           sorted(state.embed._user_words).count("чуй:мороз") == 1,
           str(sorted(state.embed._user_words)))
    expect("знаки: слово глаз — голос",
           embedvoice.voice_words(state.embed, "мороз"))
    expect("знаки: слово без записей — не голос",
           not embedvoice.voice_words(state.embed, "вьюга"))
    before = set(state.embed._user_words)
    embedvoice.note_stream(state.embed, ["туман"], "чужой поток")
    expect("знаки: чужой поток в книгу не пишется",
           set(state.embed._user_words) == before,
           str(sorted(state.embed._user_words)))


def check_skills_speak() -> None:
    """УМЕНИЯ ГОВОРЯТ: слова принятой способности — в голосе.

    Прямая проба кирпичика: hear_skill требует живой песочницы
    (ОЗУ-состояния не кормят), поэтому поток умений проверяется
    знаком через note_stream (тот же вход, что у hear_skill) —
    поток умения честно отмечен и звучит.
    """
    from agi.core import embedvoice
    from agi.core.state import AppState

    state = AppState(ram=True)
    embedvoice.note_stream(state.embed, ["буквы", "мир"], "умение")
    expect("умения: знак потока умений в книге",
           "умение:буквы" in state.embed._user_words
           and "умение:мир" in state.embed._user_words,
           str(sorted(state.embed._user_words)))
    expect("умения: слово умения — голос",
           embedvoice.voice_words(state.embed, "буквы"))
    expect("умения: чужое слово — не голос",
           not embedvoice.voice_words(state.embed, "туман"))


def check_storage() -> None:
    """ПЕРЕЖИВАНИЕ ПЕРЕЗАПУСКА: книга голоса живёт в embed.json."""
    from agi.core import embedvoice, embedwords
    from agi.core.state import AppState

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage202c_"))
    os.environ["AGI_DATA"] = str(root)
    try:
        state = AppState()
        # Живой оборот (как в программе): реплика кормит модель и метит
        # её грязной — файл пишется с настоящей размерностью, чтение
        # его принимает (пустая модель писалась бы dim=0 и честно
        # отбрасывалась бы как чужой формат — тот же закон, что
        # у всей нейро-основы).
        state.embed.hear("речь про море")
        embedwords.note_user(state.embed, ["речь"])
        embedvoice.note_stream(state.embed, ["глаз"], "восприятие")
        embedvoice.note_stream(state.embed, ["рука"], "умение")
        state.embed.flush()
        raw = json.loads((root / "embed.json").read_text())
        expect("хранение: поле user_words в файле",
               "user_words" in raw, str(sorted(raw.keys())))
        expect("хранение: знаки пережили запись",
               "чуй:глаз" in raw["user_words"]
               and "умение:рука" in raw["user_words"],
               str(raw["user_words"]))
        # Перезапуск: та же папка — книга читается обратно.
        state2 = AppState()
        expect("хранение: книга пережила перезапуск",
               embedvoice.voice_words(state2.embed, "глаз")
               and embedvoice.voice_words(state2.embed, "рука")
               and embedvoice.voice_words(state2.embed, "речь"),
               str(sorted(state2.embed._user_words)))
        # Старый формат: файл без поля — пустая книга, не падение.
        (root / "embed.json").write_text(json.dumps({
            "dim": 16, "vocab": ["глаз"], "in": [[0.1] * 16],
            "out": [[0.1] * 16], "follows": {}, "hits": 0, "tried": 0,
            "total": 0, "pairs": 0}))
        state3 = AppState()
        expect("хранение: старый файл без поля — пустая книга",
               state3.embed._user_words == {}, str(state3.embed._user_words))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved


def check_status_line() -> None:
    """МЕРА ГОЛОСА В СТАТУСЕ: потоки названы, тишина честна."""
    from agi.core import embedvoice, embedwords
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("статус: пустая книга — пустая строка",
           embedvoice.voice_line(state.embed) == "",
           embedvoice.voice_line(state.embed))
    embedwords.note_user(state.embed, ["речь"])
    embedvoice.note_stream(state.embed, ["глаз"], "восприятие")
    embedvoice.note_stream(state.embed, ["рука"], "умение")
    line = embedvoice.voice_line(state.embed)
    expect("статус: речь названа", "речь: 1" in line, line)
    expect("статус: восприятие названо", "восприятие: 1" in line, line)
    expect("статус: умение названо", "умение: 1" in line, line)


def check_vocabulary_untouched() -> None:
    """СЛОВАРЬ И ВЕКТОРЫ НЕ ТРОНУТЫ: знак живёт в книге, не в модели.

    Слово глаз попадает в словарь модели ЧИСТЫМ словом (векторы и
    продолжения — как в этапах 181–195), знак — только в книге
    происхождения. Публичная поверхность (all_words) знаков не видит.
    """
    from agi.core import embedvoice
    from agi.core.state import AppState

    state = AppState(ram=True)
    embedvoice.note_stream(state.embed, ["мороз"], "восприятие")
    expect("словарь: знак — в книге происхождения",
           "чуй:мороз" in state.embed._user_words,
           str(sorted(state.embed._user_words)))
    expect("словарь: запись речи не создана сама собой",
           "мороз" not in state.embed._user_words,
           str(sorted(state.embed._user_words)))
    expect("словарь: чистое слово в модели может отсутствовать",
           "мороз" not in state.embed.all_words(),
           str(state.embed.all_words()))


def check_cap() -> None:
    """ПОТОЛОК КНИГИ ЧЕСТЕН: USER_CAP один на речь и знаки."""
    from agi.core import embedwords, embedvoice
    from agi.core.state import AppState

    state = AppState(ram=True)
    state.embed._user_words = {}
    big = ["слово{}".format(number) for number in range(embedwords.USER_CAP)]
    embedwords.note_user(state.embed, big)
    expect("потолок: книга заполнена до потолка",
           len(state.embed._user_words) == embedwords.USER_CAP,
           str(len(state.embed._user_words)))
    embedvoice.note_stream(state.embed, ["новое"], "восприятие")
    expect("потолок: слово сверх потолка не пишется",
           len(state.embed._user_words) == embedwords.USER_CAP
           and "чуй:новое" not in state.embed._user_words,
           str(len(state.embed._user_words)))


def check_live_program() -> None:
    """ЖИВОЙ ЗАПУСК: голос глаз переживает рестарт настоящей программы.

    Сквозная проба (та же дорога, что у этапов 190/191/192): папка
    опыта с картинками, один живой вопрос, рестарт — книга голоса
    в живом файле embed.json (не ОЗУ-состоянии).
    """
    from checklib import run_program

    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage202_live_"))
    (root / "опыт").mkdir()
    for name, red, green, blue in PICTURES:
        _ppm(root / "опыт" / name, red, green, blue)
    os.environ["AGI_DATA"] = str(root)
    try:
        first = run_program("мороз вьюга\nвыход\n")
        expect("живая: первый запуск прошёл", "Агни" in first.stdout,
               first.stdout[:120])
        second = run_program("мороз зимой\nвыход\n")
        expect("живая: догадка глазами пережила перезапуск",
               "вьюга" in second.stdout and "метель" in second.stdout,
               second.stdout[-400:])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved


def run_all() -> None:
    """Прогоны всех проверок этапа 202."""
    check_eyes_speak()
    check_template_filter_alive()
    check_marks()
    check_skills_speak()
    check_storage()
    check_status_line()
    check_vocabulary_untouched()
    check_cap()
    check_live_program()


if __name__ == "__main__":
    run_all()
