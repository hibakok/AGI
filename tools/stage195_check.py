# -*- coding: utf-8 -*-
"""Проверки этапа 195 (тексты кормят ученика).

Ревизия 8 «Критического разбора» (10.12.2026, пятьдесят первая сессия,
по КОДУ и семи честным пробам) нашла разрыв: единственный ученик
(нейро-основа опыта) был ФАКТИЧЕСКИ глух к текстам — главному потоку
знания со ступеней R5/R6:

- ВСТАВЛЕННЫЙ АБЗАЦ слышался как ОДНА реплика: embed.hear берёт
  первые WORD_CAP=12 смысловых слов — выкладка из двадцати предложений
  учила модель смыслом двенадцати слов, хвост пропадал (факты
  писались, векторы — нет);
- ФАЙЛ ОПЫТА (.txt) не кормил модель ВООБЩЕ: текст шёл только в разбор
  фактов, нейро-основа получала один токен события «текст».

Этап 195 закрывает разрыв кирпичиком embedtext: предложения текста
(разрез — passage.sentences, та же логика, что у живой речи) кормят
модель тихой учёбой hear_words (материал, не экзамен — мера живой
речи не считается), слова текста отмечаются живой речью пользователя
(порождение может продолжать мысль его словами). Переживает
перезапуск: векторы — embed.json, вставленный абзац — консолидацией
журнала learn_history тем же кирпичиком.

Почему это стратегический шаг (мотив ревизии): семь честных проб
этой же сессии (кандидаты из геометрии, счёт встреч в ранге, свежесть
позиции, гибрид, скидка границы фраз, размерность DIM) показали ПЛАТО
меры предсказания — корпус данных, а не ручки ученика, держит
способность. Тексты — самый богатый корм, который пользователь уже
даёт; «единый ученик» становится единым и для него.

Что проверяется (живыми пробами по коду):

1. РАЗРЫВ ПОКАЗАН: вставленный абзац из шести предложений учит
   модель словами ХВОСТА (за пределами первых 12 смысловых слов) —
   прежде всего для векторов не существовало;
2. ПРОТОКОЛ ЧЕСТЕН: мера живой речи не считается на тексте (тихая
   учёба), события копятся по предложениям, слова текста — живая
   речь (heard_user);
3. ФАЙЛ ОПЫТА КОРМИТ: .txt из папки опыта учит модель словами
   последнего предложения файла;
4. ПЕРЕЗАПУСК: журнал с абзацем перечитывается консолидацией —
   хвостовые слова живы и после рестарта (та же тихая учёба БЕЗ
   счётчика событий: перечитывание прошлого не притворяется новыми
   встречами — тот же принцип, что у речи в learn_history); слова
   текста — живая речь и после рестарта; НЕ-материал (болтовня без
   определений) предложениями не кормится (is_material — та же
   граница, что у живого разбора);
5. ПОТОЛОК ЧЕСТЕН: текст длиннее SENTENCE_CAP съедается потолком,
   число названо;
6. ДЕТЕРМИНИЗМ: один текст — одна модель (словарь и счётчики двух
   прогонов равны);
7. ЖИВАЯ ПРОГРАММА: настоящий оборот реплики (repl.turn — тот же
   путь, что у пользователя) кормит ученика текстом из диалога.

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import shutil

from checklib import expect, isolated_data_dir, repl_turn

# Вставленный абзац: шесть предложений с определениями (is_material
# истинен — есть «X это Y»), слова хвоста («океане», «песни», «плавает»,
# «льдом») лежат за пределами первых WORD_CAP=12 смысловых слов —
# прежний ученик их не слышал В ПРИНЦИПЕ (hear берёт words[:12]).
PARAGRAPH = (
    "Москва это столица россии. Москва это огромный город. "
    "Река течёт спокойно через город. Зимой река покрывается льдом. "
    "Кит огромное животное живёт в океане. Кит плавает медленно "
    "и поёт песни."
)
# Хвостовые слова абзаца — за пределами первых 12 смысловых слов.
TAIL_WORDS = ("океане", "песни", "плавает", "льдом")

# НЕ-материал: два предложения без определений — болтовня не кормится
# предложениями (is_material ложен), как и в живом разборе.
BABBLE = "Просто болтовня ни о чём. Ещё одна пустая фраза."

# Файл опыта: восемь предложений, у последнего — своё слово.
FILE_TEXT = (
    "Париж это столица франции. Париж это огромный город. "
    "Сена течёт спокойно через город. Летом сена полна лодок. "
    "Тюлень северное животное живёт в арктике. Тюлень плавает "
    "медленно и ловит рыбу. Льдина это плавучий остров льда. "
    "Тюлень отдыхает на льдине."
)
# Слово последнего предложения файла.
FILE_TAIL_WORD = "льдине"


def _fresh_state():
    """Живое состояние в изолированной папке данных (файлы не трогаем)."""
    from agi.core.state import AppState

    return AppState()


def check_starvation_gap() -> None:
    """Разрыв показан: хвост абзаца учит модель (прежде — не мог)."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        state.embed.hear(PARAGRAPH)  # живая дорога слышит реплику
        from agi.core import mind
        mind.think(PARAGRAPH, state)  # passage.reply кормит текстом
        words = state.embed.all_words()
        missed = [word for word in TAIL_WORDS if word not in words]
        expect("разрыв показан: хвостовые слова текста в модели",
               not missed,
               "нет слов: {}".format(", ".join(missed)) if missed
               else "{} слов в словаре".format(len(words)))
        # Паритет честности: прежняя дорога (одна hear) видела только
        # начало — двенадцать слов не покрывают шесть предложений.
        head = state.embed.content(PARAGRAPH)[:12]
        expect("паритет: хвост за пределами окна реплики",
               all(word in head for word in TAIL_WORDS) is False,
               "окно реплики: {} слов".format(len(head)))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def check_quiet_protocol() -> None:
    """Протокол честен: мера не считается, события и речь названы."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        from agi.core import embedtext, passage
        fed = embedtext.feed(state.embed, PARAGRAPH)
        expect("корм: предложения съедены все",
               fed == len(passage.sentences(PARAGRAPH)),
               "{} предложений".format(fed))
        expect("мера живой речи на тексте не считается",
               state.embed.total() == 0 and state.embed.tried() == 0,
               "реплик-меры: {}, прогнозов: {}".format(
                   state.embed.total(), state.embed.tried()))
        expect("события копятся по предложениям",
               state.embed.sense_count() == fed,
               "событий: {} из {}".format(
                   state.embed.sense_count(), fed))
        from agi.core import embedwords
        expect("слова текста — живая речь пользователя",
               all(embedwords.heard_user(state.embed, word)
                   for word in TAIL_WORDS),
               "хвостовые слова в книге живой речи")
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def check_file_feed() -> None:
    """Файл опыта (.txt) кормит ученика словами последнего предложения."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        from agi.system import files, paths
        folder = paths.experience_dir()
        files.ensure_dir(folder)
        (folder / "тюлени.txt").write_text(FILE_TEXT, encoding="utf-8")
        from agi.core import filefeed
        report = filefeed.read_new(state)
        expect("файл опыта: прочитан", "тюлени.txt" in report, report)
        expect("файл опыта: слово последнего предложения в модели",
               FILE_TAIL_WORD in state.embed.all_words(),
               "слов в модели: {}".format(len(state.embed.all_words())))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def check_restart_replay() -> None:
    """Перезапуск: журнал перечитывает абзац; не-материал не кормится."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        state.journal.write_user(PARAGRAPH)
        state.journal.write_user(BABBLE)
        from agi.core.embed import Embed
        from agi.system import paths
        replay = Embed(path=paths.embed_path())
        replay.learn_history(state.journal)
        expect("перезапуск: хвостовые слова живут после консолидации",
               all(word in replay.all_words() for word in TAIL_WORDS),
               "слов в модели: {}".format(len(replay.all_words())))
        expect("перезапуск: консолидация НЕ надувает счётчик событий",
               replay.sense_count() == 0,
               "событий: {} (перечитывание — не новые встречи)".format(
                   replay.sense_count()))
        from agi.core import embedwords
        expect("перезапуск: слова текста — живая речь и после рестарта",
               all(embedwords.heard_user(replay, word)
                   for word in TAIL_WORDS),
               "книга происхождения пережила консолидацию")
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def check_cap_and_determinism() -> None:
    """Потолок честен и детерминизм: один текст — одна модель."""
    from agi.core import embedtext
    from agi.core.embed import Embed

    long_text = ". ".join(
        "предложение номер {} про тему{}".format(number, number % 7)
        for number in range(300)) + "."
    one = Embed()
    fed = embedtext.feed(one, long_text)
    expect("потолок честен: длинный текст съеден до SENTENCE_CAP",
           fed == embedtext.SENTENCE_CAP, "{} предложений".format(fed))
    two = Embed()
    two_again = Embed()
    embedtext.feed(two, PARAGRAPH)
    embedtext.feed(two_again, PARAGRAPH)
    expect("детерминизм: один текст — один словарь",
           two.all_words() == two_again.all_words()
           and two.sense_count() == two_again.sense_count(),
           "{} и {} слов".format(len(two.all_words()),
                                 len(two_again.all_words())))


def check_live_dialog() -> None:
    """Живая программа: настоящий оборот реплики кормит ученика текстом."""
    import os

    saved = os.environ.get("AGI_DATA")
    data = isolated_data_dir()
    try:
        state = _fresh_state()
        answer = repl_turn(PARAGRAPH, state)
        expect("живой оборот: текст прочитан живой программой",
               "прочитал ваш текст" in answer.lower(), answer)
        expect("живой оборот: хвостовые слова в модели",
               all(word in state.embed.all_words() for word in TAIL_WORDS),
               "слов в модели: {}".format(len(state.embed.all_words())))
        expect("живой оборот: фраза услышана один раз (мера реплик)",
               state.embed.total() == 1,
               "реплик-меры: {}".format(state.embed.total()))
    finally:
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved
        shutil.rmtree(data, ignore_errors=True)


def run_all() -> None:
    """Все проверки этапа 195 (тексты кормят ученика)."""
    check_starvation_gap()
    check_quiet_protocol()
    check_file_feed()
    check_restart_replay()
    check_cap_and_determinism()
    check_live_dialog()


if __name__ == "__main__":
    run_all()
    print("Проверки этапа 195 пройдены.")
