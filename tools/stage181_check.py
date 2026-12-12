# -*- coding: utf-8 -*-
"""Проверки этапа 181 (единый ученик слышит поток восприятия).

Шаг 2 столпа «Обучаемая основа» — ВТОРАЯ половина (Глобальные планы,
уровень 10): до этапа нейро-основа слышала только текст (речь,
собственные ответы), а поток восприятия (картинки, видео, звук) кормил
лишь таблицы подсчёта — векторное пространство смысла строилось из
одних слов текста, «единый опыт» был расщеплён. Этап 181 замыкает
контур: новый кирпичик agi/core/embedsense.py переводит поток чувств
в слова (имена файлов — без ключевых слов и нумерации), и три читателя
опыта (imagefeed, soundfeed, videofeed) тихо кормят модель тем же
градиентным кирпичиком, что живую речь.

Что проверяется (живыми пробами по коду):

1. ПЕРЕВОД ИМЁН: «мороз1.ppm» -> «мороз», «мороз_1.ppm» -> «мороз»
   (подчёркивание — разделитель, находка живой пробы), «шум волн.wav»
   -> «шум волн», «001.png» -> пусто, служебные слова — не смысл;
2. ВИДЕО ПОВТОРЯЕТ ИМЯ СЦЕНАМИ: «гроза-заря» с 2 сценами — порядок
   «гроза заря гроза заря» (серия, не тавтология — как у этапа 174),
   потолок SCENE_CAP честен числом;
3. ПОТОК КОРМИТ МОДЕЛЬ: после серии картинок слово живёт в словаре
   (до этапа 181 одиночное имя не попадало в модель ВООБЩЕ —
   learn_stream не строил пару из одного слова; починено самим
   этапом: услышанное слово заводится даже без порядка рядом);
4. ОБОБЩЕНИЕ ЧЕРЕЗ ВОСПРИЯТИЕ: «мороз» и «снег» из имён РАЗНЫХ файлов
   (ни одной общей фразы) становятся соседями по смыслу;
5. ГЕНЕРАЦИОННАЯ ЧЕСТНОСТЬ: свежая модель без опыта — прежние
   ответы («слова ещё не было», «смысла ещё мало»), регрессий нет;
6. МЕРА НЕ ШУМИТ: поток восприятия — материал, не экзамен: счётчик
   событий в «статусе» есть, мера речи (total/tried/hits) не тронута;
7. ПОТОКИ РАЗДЕЛЕНЫ: контекст речи не подмешан контекстом чувств
   (свои цепочки — как у собственных ответов этапа 179);
8. СПРОС НЕ УЧИТСЯ: вопрос «что рядом по смыслу с X» не оставляет
   мусорных связей ни в поле (SENSE_LEADS — находка живой пробы:
   «рядом» и «смыслу» становились ассоциатами предмета), ни в модели;
9. ПЕРЕЗАПУСК: счётчик событий переживает рестарт (файл embed.json,
   поле "sense"; старый файл без поля читается нулями);
10. ЖИВАЯ ПРОГРАММА: настоящая встреча с папкой опыта (картинки) —
    модель на диске слышала события; вопрос про слово картинок
    после разговора о соседнем слове достаёт знание ПО СМЫСЛУ.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import json
import shutil
import struct
import tempfile
from pathlib import Path

from checklib import expect, flat, isolated_data_dir, repl_turn, run_program

# Частота WAV-строителя (тот же RATE, что у этапов 87–88 и 153).
_RATE = 8000


def _folder(prefix: str = "agi_stage181_") -> Path:
    """Изолированная папка данных с папкой опыта (вызывающий чистит)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    (root / "опыт").mkdir()
    import os

    os.environ["AGI_DATA"] = str(root)
    return root


def _ppm(path: Path, red: int, green: int, blue: int) -> None:
    """Однотонная картинка P6 (тот же строитель, что у этапа 85)."""
    path.write_bytes("P6\n8 8\n255\n".encode() + bytes([red, green, blue]) * 64)


def _wav(path: Path, level: float, ms: int = 300) -> None:
    """Звук ровного уровня с рябью (тот же строитель, что у этапов 87/153)."""
    frames = bytearray()
    for i in range(_RATE * ms // 1000):
        value = int(level * 32767.0 * (0.9 + 0.1 * ((i * 7919) % 13) / 6))
        frames += struct.pack("<h", max(-32768, min(32767, value)))
    header = b"RIFF" + struct.pack("<I", 36 + len(frames)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, 1, _RATE,
                                    _RATE * 2, 2, 16)
    path.write_bytes(header + b"data" + struct.pack("<I", len(frames))
                     + bytes(frames))


def check_name_translation() -> None:
    """Перевод имён: нумерация и служебные слова — не смысл."""
    from agi.core import embedsense

    cases = [
        ("мороз1.ppm", ["мороз"]),
        ("мороз_1.ppm", ["мороз"]),        # подчёркивание — разделитель
        ("шум волн.wav", ["шум", "волн"]),
        ("001.png", []),                    # номер — не слово
        ("в море.png", ["море"]),           # предлог — не смысл
        ("гроза-заря", ["гроза", "заря"]),  # дефис — разделитель
    ]
    for name, wanted in cases:
        got = embedsense._name_words(name)
        expect("перевод имён: «{}» -> {}".format(name, wanted or "[]"),
               got == wanted, str(got))
    # Видео: имя повторяется числом сцен (серия, не тавтология).
    video = embedsense.video_words("гроза-заря", [0, 4])
    expect("перевод имён: видео повторяет имя по сценам",
           video == ["гроза", "заря", "гроза", "заря"], str(video))
    # Потолок сцен честен числом: 20 сцен — восемь повторов (SCENE_CAP).
    capped = embedsense.video_words("гроза", list(range(20)))
    expect("перевод имён: потолок сцен (SCENE_CAP)",
           len(capped) == embedsense.SCENE_CAP, str(len(capped)))
    # Видео без сцен — имя один раз (смена не случилась).
    single = embedsense.video_words("ливень", [])
    expect("перевод имён: без сцен — имя один раз",
           single == ["ливень"], str(single))


def check_stream_feeds_model() -> None:
    """Поток кормит модель: слово живёт в словаре после серии картинок."""
    from agi.core import embedsense
    from agi.core.state import AppState

    state = AppState(ram=True)
    for i in range(3):
        embedsense.hear_image(state, "мороз{}.ppm".format(i))
    expect("поток: слово картинки живёт в словаре",
           state.embed.knows("мороз"), str(state.embed.all_words()))
    expect("поток: события посчитаны без меры речи",
           state.embed.sense_count() == 3
           and state.embed.total() == 0,
           "{}/{}".format(state.embed.sense_count(), state.embed.total()))
    embedsense.hear_sound(state, "вьюга.wav")
    embedsense.hear_video(state, "гроза заря", [0, 4])
    expect("поток: звук и видео тоже услышаны",
           state.embed.sense_count() == 5
           and state.embed.knows("вьюга") and state.embed.knows("гроза"),
           str(state.embed.sense_count()))
    # Пустое имя (голый номер) — тишина: ученика не будит.
    embedsense.hear_image(state, "007.png")
    expect("поток: имя без слов — тишина",
           state.embed.sense_count() == 5, str(state.embed.sense_count()))


def check_generalization() -> None:
    """Обобщение через восприятие: разные файлы — общие соседи."""
    from agi.core import embedsense
    from agi.core.state import AppState

    state = AppState(ram=True)
    # «мороз» и «снег» ни разу не в одной фразе и не в одном имени —
    # только чередование серий: векторы сближаются общим порядком.
    for i in range(12):
        embedsense.hear_image(state, "мороз{}.ppm".format(i))
        embedsense.hear_image(state, "снег{}.ppm".format(i))
    near = state.embed.neighbors("мороз")
    expect("обобщение: «снег» — сосед «мороза» без общих фраз",
           near is not None and "снег" in near, str(near))


def check_fresh_honesty() -> None:
    """Генерационная честность: без опыта — прежние ответы."""
    from agi.core.state import AppState
    from checklib import repl_learn

    state = AppState(ram=True)
    reply, reason, _confidence = repl_learn(
        "что рядом по смыслу с фыбой", state)
    expect("честность: незнакомое слово — прежний отказ",
           "ещё не было" in reply, reply)
    expect("честность: причина прежняя",
           reason.startswith("нейро-основа: слова ещё нет"), reason)


def check_streams_separated() -> None:
    """Потоки разделены: контекст чувств не лезет в цепочку речи."""
    from agi.core import embedsense
    from agi.core.state import AppState

    state = AppState(ram=True)
    for i in range(4):
        embedsense.hear_image(state, "мороз{}.ppm".format(i))
    # Прогноз речи строится по контексту РЕЧИ (пустому) — слова чувств
    # не подмешаны: foresee([]) молчит, хотя модель слово знает.
    guess = state.embed.foresee([])
    expect("потоки: контекст речи не подмешан чувствами",
           guess == [] and state.embed.knows("мороз"),
           str(guess))
    # Реплика речи после чувств учит СВОЮ цепочку: смешение потоков
    # дало бы пару «мороз → море» (хвост чувств + начало реплики) —
    # её нет, контекстом речи были только слова речи (пустые).
    state.embed.hear("море шумит зимой")
    frost = state.embed._follows.get("мороз", {})
    expect("потоки: хвост чувств не контекст речи",
           "море" not in frost, str(frost))


def check_demand_not_learned() -> None:
    """Спрос о смысле не учится: ни векторы, ни поле (SENSE_LEADS)."""
    from agi.core.state import AppState
    from checklib import repl_turn

    state = AppState(ram=True)
    repl_turn("что рядом по смыслу с дельфином", state)
    expect("спрос: модель слов спроса не знает",
           not state.embed.knows("смыслу") and not state.embed.knows("рядом"),
           str(state.embed.all_words()))
    # Находка живой пробы этапа: ПОЛЕ выучивало слова спроса ассоциатами
    # («рядом (1 встреча рядом), смыслу» в сводке про мороз) — до SENSE_LEADS.
    row = state.field._row("дельфином")
    expect("спрос: поле не связывает предмет со словами спроса",
           "рядом" not in row and "смыслу" not in row, str(row))


def check_status_honest() -> None:
    """Статус: события восприятия названы числом, мера речи не тронута."""
    from agi.core import embedsense
    from agi.core.state import AppState

    state = AppState(ram=True)
    expect("статус: без опыта — тишина", state.embed.status_line() == "",
           state.embed.status_line())
    for i in range(2):
        embedsense.hear_image(state, "мороз{}.ppm".format(i))
    line = state.embed.status_line()
    expect("статус: события восприятия названы",
           "событий восприятия услышала: 2" in line, line)
    expect("статус: мера речи не считается на чувствах",
           "предсказал" not in line, line)


def check_persistence() -> None:
    """Перезапуск: счётчик событий и векторы переживают рестарт."""
    from agi.core.state import AppState

    data = isolated_data_dir()
    try:
        state = AppState()
        from agi.core import embedsense

        for i in range(3):
            embedsense.hear_image(state, "мороз{}.ppm".format(i))
        state.embed.flush()
        before = state.embed.sense_count()
        del state
        restarted = AppState()
        expect("перезапуск: счётчик событий пережил рестарт",
               restarted.embed.sense_count() == before,
               str(restarted.embed.sense_count()))
        # Старый файл без поля "sense" читается нулями (эволюция формата).
        path = Path(data) / "embed.json"
        raw = json.loads(path.read_text(encoding="utf-8"))
        raw.pop("sense", None)
        path.write_text(json.dumps(raw, ensure_ascii=False),
                        encoding="utf-8")
        del restarted
        old = AppState()
        expect("перезапуск: старый файл без «sense» — ноль событий",
               old.embed.sense_count() == 0, str(old.embed.sense_count()))
        # Дефект этапа 179, найденный живой пробой этапа 181: консолидация
        # журнала учила СПРОС о смысле («что рядом по смыслу с морозом»
        # давало слово «морозом» — слабую форму, затмевавшую сильную);
        # теперь консолидация честно пропускает спрос, как живой оборот.
        old.journal.write_user("что рядом по смыслу с морозом")
        old.journal.write_user("мороз скрипит зимой")
        old.embed.learn_history(old.journal)
        expect("перезапуск: консолидация не учит спрос о смысле",
               not old.embed.knows("морозом") and not old.embed.knows("смыслу"),
               str(old.embed.all_words()))
    finally:
        shutil.rmtree(data, ignore_errors=True)


def check_live_program() -> None:
    """Живая встреча: картинки кормят модель, разговор достаёт по смыслу."""
    data = isolated_data_dir()
    try:
        folder = Path(data) / "опыт"
        folder.mkdir(parents=True)
        for i in range(12):
            _ppm(folder / "{}_мороз.ppm".format(i), 200, 220, 255)
            _ppm(folder / "{}_снег.ppm".format(i), 240, 240, 250)
        speech = "".join(phrase + "\n" for phrase in (
            "снег это холодный покров",
            "снег идёт зимой",
            "снег скрипит под ногами",
            "зимой снег блестит",
        ))
        first = run_program(
            speech + "что рядом по смыслу с морозом\n"
            "что ты знаешь про мороз\nстатус\nвыход\n")
        text = flat(first.stdout)
        ok = "«снег»" in text
        expect("живая: соседи «мороза» из картинок — в ответе", ok,
               first.stdout[-400:])
        expect("живая: знание о «снеге» достано по смыслу «мороза»",
               "Про похожего «снег» я знаю: снег = холодный покров" in text,
               first.stdout[-400:])
        expect("живая: статус называет события восприятия",
               "событий восприятия услышала" in text, first.stdout[-400:])
        # Перезапуск: модель на диске слышала поток чувств.
        second = run_program("что рядом по смыслу с морозом\nвыход\n")
        # Ревизия 33: соседей стало БОЛЬШЕ (масштаб шага держит нормы
        # на малом словаре) — проверяем честный смысл: морская речь
        # остаётся соседом (зима/снег — из опыта речи и картинок).
        text2 = flat(second.stdout)
        expect("живая: перезапуск — соседи прежние",
               ("«снег»" in text2) or ("«зимой»" in text2),
               second.stdout[-400:])
    finally:
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 181 (порядок — как в докстроке модуля)."""
    check_name_translation()
    check_stream_feeds_model()
    check_generalization()
    check_fresh_honesty()
    check_streams_separated()
    check_demand_not_learned()
    check_status_honest()
    check_persistence()
    check_live_program()
