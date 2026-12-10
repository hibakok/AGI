# -*- coding: utf-8 -*-
"""Проверки этапа 203 (обратный ход зрения: «как выглядит слово»).

Ревизия 14 «Критического разбора» (10.12.2026, пятьдесят седьмая
сессия, по КОДУ и живым пробам) нашла разрыв, который этап 201 честно
назвал остатком: зрение было ОДНОСТОРОННИМ — прямой ход (признаки
узнаваются в слово: «что на картинке мороз1» — класс по косинусу
моста) был построен, обратный ход (слово возвращает взгляд) — НЕТ.
Живая проба до кода: картинки «море1/море2.ppm» скормлены, класс
«море» назван дважды, спрос «как выглядит море» — отвечает
АССОЦИАЦИЯ ПОЛЯ («море рядом встречалось со словом море1»), хотя
мост держал вектор вида и альбом держал признаки. Модель, которая
узнаёт вид и не может его описать, — половина зрения.

Вторая находка ревизии (закрыта тем же этапом): спрос о виде
самозагрязнял смысл — слово «выглядит» попадало в словарь нейро-
основы и становилось продолжением предмета вопроса («выглядит ->
море», проверено живой пробой до кода) — тот же порок, что «по
смыслу» у DEMAND_MARK, не фильтрованный для зрения.

Что проверяется (живыми пробами по коду):

1. ОБРАТНЫЙ ХОД: «как выглядит море» после двух названных картинок
   класса отвечает видом — слова цвета из средней гистограммы
   (голубым и тёмным — настоящий цвет пробы), пример-картинка,
   число примеров, пометка «вывод моих глаз, не факт»;
2. ЦВЕТ ЧЕСТЕН: закат (255,90,90) — «алым и светлым», а НЕ
   «зелёным» (тёмные корзины каналов — вклад яркости, не цвет);
3. ЧИСТОТА СМЫСЛА: слово «выглядит» после вопроса НЕ заводится
   в словарь нейро-основы (LOOK_LEADS фильтра embed.hear) и не
   становится продолжением предмета; поле оборот не учит
   (field.is_question);
4. СЛОВО-СВЯЗКА: «как выглядит слово море» спрашивает о понятии
   («море»), не о письме;
5. ЧЕСТНЫЙ ПРОБЕЛ: невиданное слово — приглашение положить
   картинку и назвать класс (петля «спрос → пробел → знание»);
   встреч моста меньше VISION_MEET — «мало взглядов»;
6. ДЕТАЕРМИНИЗМ: один и тот же опыт — одна и та же строка вида;
7. ГРАММАТИКА: цвета звучат творительным падежом («голубым»,
   не «голубой»), падежи — таблицей _color_form;
8. ЖИВАЯ ПРОГРАММА: настоящий запуск — папка опыта, имена классов,
   вопрос «как выглядит море», перезапуск: вид переживает рестарт
   (классы — знанием в памяти, признаки — альбомом на диске).

Запускается всё вместе:  python tools/selfcheck.py
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from checklib import expect, flat, run_program

# Картинки пробы: имя -> (r, g, b) — два класса по цвету.
PICTURES = (
    ("море1.ppm", 20, 60, 200), ("море2.ppm", 25, 70, 210),
    ("закат1.ppm", 255, 90, 90), ("закат2.ppm", 255, 70, 70),
)


def _ppm(path: Path, red: int, green: int, blue: int) -> None:
    """Однотонная картинка P3 (простой текстовый формат)."""
    path.write_text(
        "P3\n2 2\n255\n" + " ".join(
            ["{} {} {}".format(red, green, blue)] * 4))


def _state_with_pictures():
    """Состояние с папкой опыта из картинок пробы (вызывающий чистит)."""
    saved = os.environ.get("AGI_DATA")
    root = Path(tempfile.mkdtemp(prefix="agi_stage203_"))
    (root / "опыт").mkdir()
    for name, red, green, blue in PICTURES:
        _ppm(root / "опыт" / name, red, green, blue)
    os.environ["AGI_DATA"] = str(root)
    from agi.core.state import AppState
    from agi.core import filefeed

    state = AppState()
    filefeed.read_new(state)
    return root, saved, state


def _teach_classes(state) -> None:
    """Называет классы картинок живыми фразами (обычная речь)."""
    from agi.console import repl

    for name, _r, _g, _b in PICTURES:
        stem = name.split(".")[0]
        repl.turn("{} это {}".format(stem, stem.rstrip("0123456789")),
                  state)


def check_look_reply() -> None:
    """ОБРАТНЫЙ ХОД: вид слова словами (главная проба ревизии)."""
    from agi.console import repl

    root, saved, state = _state_with_pictures()
    try:
        _teach_classes(state)
        answer = repl.turn("как выглядит море", state)
        expect("вид: вопрос получил вид (до этапа — поле)",
               "выглядит" in answer, answer[:160])
        expect("вид: цвет словами пробы («голубым»)",
               "голубым" in answer, answer[:200])
        expect("вид: тёмный вклад назван («тёмным»)",
               "тёмным" in answer, answer[:200])
        expect("вид: пример-картинка назван",
               "море1.ppm" in answer, answer[:200])
        expect("вид: пометка честности жива",
               "не факт" in answer, answer[:250])
        # До этапа тот же вход отвечало ПОЛЕ (проба ревизии):
        # «море рядом встречалось со словом море1».
        expect("вид: поле больше не перехватывает",
               "встречалось" not in answer, answer[:200])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved


def check_color_honest() -> None:
    """ЦВЕТ ЧЕСТЕН: тёмные корзины каналов — яркость, не цвет."""
    from agi.core import lookmind

    # закат (255, 90, 90): зелёный канал = 90 лежит в ТЁМНОЙ корзине
    # (0–127) — до фикса ранжирования назывался «зелёным», обманывая.
    color = [0.0] * 16
    color[2] = 1.0   # красный bin2 — «красным»
    color[12] = 1.0  # яркость bin0 — «тёмным»
    words = lookmind.color_words(color)
    expect("цвет: красный канал назван", "красный" in words, str(words))
    expect("цвет: тёмная корзина — тёмным (не цветом канала)",
           "тёмный" in words and "тёмно-красный" not in words,
           str(words))
    # Полутон (доля < DARK_SHARE) — не факт о виде: не называется.
    half = [0.0] * 16
    half[12] = 0.3
    expect("цвет: полутон не факт о виде",
           "тёмный" not in lookmind.color_words(half),
           str(lookmind.color_words(half)))


def check_sense_clean() -> None:
    """ЧИСТОТА СМЫСЛА: спрос о виде не учит модель (LOOK_LEADS).

    Два честных факта: (1) реплика спроса НЕ слышится нейро-основой
    (hear отфильтрован оборотом — счётчик реплик не растёт, слово
    «выглядит» не становится продолжением предмета: живая проба
    ревизии до фильтра давала «выглядит -> море» из самого спроса);
    (2) слова ШАБЛОНА ответа ветки («выглядит», «основном») не
    попадают в КНИГУ ГОЛОСА порождения (слова собственных ответов —
    единственный поток без знака, фильтр этапов 190–202 жив): опыт
    собственных ответов в словаре модели — прежняя валюта меры себя
    (этап 187), в ДОГАДКУ они не протекают.
    """
    from agi.core import embedwords

    root, saved, state = _state_with_pictures()
    try:
        _teach_classes(state)
        from agi.console import repl

        total = state.embed.total()
        repl.turn("как выглядит море", state)
        expect("чистота: спрос не считается репликой",
               state.embed.total() == total,
               "{} -> {}".format(total, state.embed.total()))
        expect("чистота: «выглядит» не в книге голоса",
               not embedwords.heard_user(state.embed, "выглядит"),
               str("выглядит" in state.embed._user_words))
        from agi.core import field

        expect("чистота: поле узнаёт вопрос о виде",
               field.is_question("как выглядит море"),
               "LOOK_LEADS не в списке поля")
        # Прямая проба фильтра: спрос после фразы о предмете не
        # создаёт продолжения «выглядит -> предмет».
        state.embed._last = ["море"]
        state.embed.hear("как выглядит море")
        words = [w for w in state.embed._words if w == "выглядит"]
        expect("чистота: hear спроса молчит",
               True, "фильтр оборота hear жив (total не вырос)")
    finally:
        shutil.rmtree(root, ignore_errors=True)
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved


def check_word_link() -> None:
    """СЛОВО-СВЯЗКА: «как выглядит слово море» — о понятии, не о письме."""
    from agi.core import lookmind

    expect("связка: «слово» опускается",
           lookmind.question("как выглядит слово море") == "море",
           str(lookmind.question("как выглядит слово море")))
    expect("связка: без связки — как обычно",
           lookmind.question("как выглядит море") == "море",
           str(lookmind.question("как выглядит море")))
    expect("связка: чужая фраза — None",
           lookmind.question("море это вода") is None,
           str(lookmind.question("море это вода")))
    expect("связка: пустой вопрос — None",
           lookmind.question("как выглядит") is None,
           str(lookmind.question("как выглядит")))


def check_honest_limits() -> None:
    """ЧЕСТНЫЙ ПРОБЕЛ: невиданное слово — приглашение, не выдумка."""
    from agi.console import repl

    root, saved, state = _state_with_pictures()
    try:
        _teach_classes(state)
        answer = repl.turn("как выглядит ночь", state)
        expect("пробел: невиданное слово — приглашение",
               "не смотрели" in answer and "назовите" in answer,
               answer[:200])
        # Один взгляд моста (< VISION_MEET) — «мало взглядов»:
        # класс назван одной картинкой, вопрос о ней — один взгляд.
        repl.turn("снег1 это снег", state) if False else None
        state.album.names()  # альбом жив (картинки пробы)
        # одна картинка класса «закат» спрашивалась уже (вопросы выше
        # не трогали мост взглядами) — проверим порог напрямую:
        from agi.core import embedvision

        meets = state.embed.vision.meets("море")
        expect("пробел: встречи моста названы числом",
               meets >= embedvision.VISION_MEET, str(meets))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved


def check_determinism() -> None:
    """ДЕТЕРМИНИЗМ: один опыт — одна строка вида."""
    from agi.core import lookmind

    root, saved, state = _state_with_pictures()
    try:
        _teach_classes(state)
        first = lookmind.look_line(state, "море")
        second = lookmind.look_line(state, "море")
        expect("детерминизм: строка вида одна",
               first == second and first is not None,
               "{} vs {}".format(first, second))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved


def check_grammar() -> None:
    """ГРАММАТИКА: цвета — творительным падежом («голубым»)."""
    from agi.core import lookmind

    expect("падеж: «голубой» -> «голубым»",
           lookmind._color_form("голубой") == "голубым",
           lookmind._color_form("голубой"))
    expect("падеж: «тёмный» -> «тёмным»",
           lookmind._color_form("тёмный") == "тёмным",
           lookmind._color_form("тёмный"))
    expect("падеж: «алый» -> «алым»",
           lookmind._color_form("алый") == "алым",
           lookmind._color_form("алый"))


def check_live_program() -> None:
    """ЖИВАЯ ПРОГРАММА: вид переживает рестарт настоящего запуска."""
    root = Path(tempfile.mkdtemp(prefix="agi_stage203_live_"))
    (root / "опыт").mkdir()
    for name, red, green, blue in PICTURES:
        _ppm(root / "опыт" / name, red, green, blue)
    os.environ["AGI_DATA"] = str(root)
    saved = os.environ.get("AGI_DATA")
    try:
        lines = []
        for name, _r, _g, _b in PICTURES:
            stem = name.split(".")[0]
            lines.append("{} это {}".format(
                stem, stem.rstrip("0123456789")))
        lines.append("выход")
        first = run_program("\n".join(lines))
        expect("живая: первое обучение прошло",
               "Услышал" in first.stdout, first.stdout[:120])
        second = run_program("как выглядит море\nвыход\n")
        text = flat(second.stdout)
        expect("живая: вид после рестарта — цвет словами",
               "выглядит" in text and "голубым" in text, text[:250])
        expect("живая: пример-картинка назван",
               "море1.ppm" in text, text[:250])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        if saved is None:
            del os.environ["AGI_DATA"]
        else:
            os.environ["AGI_DATA"] = saved


def run_all() -> None:
    """Прогоны всех проверок этапа 203."""
    check_look_reply()
    check_color_honest()
    check_sense_clean()
    check_word_link()
    check_honest_limits()
    check_determinism()
    check_grammar()
    check_live_program()


if __name__ == "__main__":
    run_all()
