# -*- coding: utf-8 -*-
r"""Проверки этапа 388 — «ДИАЛОГОВЫЙ УРОВЕНЬ СОСТОЯНИЯ: ФРАЗА
ТЕЧЁТ ВО ФРАЗУ» (0.378.0).

Фронт «рекуррентный субстрат» планов части 11, шаг 3 задачи
(живая проба ДО кода — tools/probe388_before.py, сцены А–В):
фраза строилась с НУЛЯ — состояние не переносилось через
границу реплик, ПЕРВОЕ слово фразы даже не было ЦЕЛЬЮ прогноза
(позиция 0 без контекста), шов индекса продолжений («последнее
слово реплики -> первое слово следующей») не записывался вовсе.
Живая речь диалогична: ответ начинается словом, предсказуемым
прошлой репликой.

ЛЕЧЕНИЕ (recurrent.py + recutrain.py): перенос h0 — состояние
последнего слова прошлой реплики становится стартовым состоянием
следей; хвост слов прошлой реплики — контекстом кандидатов
первого слова; шов пишется в индекс продолжений; позиция 0
становится ЦЕЛЬЮ прогноза, когда перенос жив (тавтология шва —
повтор через границу — пропускается). ПОПУТНАЯ РАНА-СОСЕД
(находка живой отладки лечения): рандомные негативы обучения
НЕ ВИДЕЛИ настоящих конкурентов и оставляли каждому слову
собственный порог счёта, топивший сигнал предмета (сигнал
0.002 при разбросе порогов 0.05 — правильное слово могло быть
лучшим по СИГНАЛУ и худшим по порогу); лечение — СОФТМАКС ПО
НАСТОЯЩИМ КАНДИДАТАМ (ранжирование обучается ровно тому, что
меряет прогноз; пороги конкурентов сокращаются каждым шагом).

Проверки:

1. ПЕРЕНОС ЖИВ: признак первого слова ответной фразы предсказан
   из состояния конца фразы-предшественника (чистый замер
   foresee, ≥ 5 из 12 топ-1);
2. РОСТ С ОПЫТОМ: 30 циклов слабее 300 (способность растёт);
3. ПОЗИЦИЯ 0 — ЦЕЛЬ: с переносом первая фраза после переноса
   даёт 3 позиции прогноза (без переноса — 2: первое слово
   честно не цель);
4. ПЕРВЫЙ ВЗГЛЯД РАЗГОВОРА: свежая модель — первая фраза
   без переноса (2 позиции, не 3);
5. ШОВ ИНДЕКСА: переход «последнее слово -> первое слово»
   переживает границу реплик (кандидаты первого слова живут);
6. ТАВТОЛОГИЯ ШВА: повтор слова через границу — не цель;
7. ПЕРЕНОС УМИРАЕТ С ПЕРЕЗАПУСКОМ: файлом не пишется (граница
   честно названа — консолидация переноса, дальний шаг);
8. ДАЛЬНЯЯ ФОРМА ЖИВА (контроль 387 на новом движке);
9. ДЕТЕРМИНИЗМ: один порядок опыта — одна модель;
10. ПОРОГИ КОНКУРЕНТОВ СОКРАЩЕНЫ: правильное слово — лучший
    РАНГ по сигналу (матрица счётов: диагональ сильнее среднего).
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core.recurrent import Recurrent  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import expect, repl_turn  # noqa: E402

# Корпус пробы 388: 12 пар «фраза о предмете -> фраза-ответ,
# начинающаяся признаком предмета».
PAIRS = (("муха", "жужжит"), ("кит", "плывёт"), ("ворона", "каркает"),
         ("ёж", "фыркает"), ("сом", "молчит"), ("бобр", "строит"),
         ("сова", "ухает"), ("рак", "пятится"), ("лещ", "мечет"),
         ("налим", "прячется"), ("цапля", "клюёт"), ("выдра", "ныряет"))
FIRST = "{} говорили долго"
SECOND = "{} звучало часто"


def _feed_pairs(model, cycles) -> None:
    """Кормит модель парами фраз живым протоколом hear."""
    for _ in range(cycles):
        for subject, tail in PAIRS:
            model.hear(FIRST.format(subject))
            model.hear(SECOND.format(tail))


def _clean_measure(model) -> tuple:
    """(hit@1, топ-3) признака из состояния конца фразы-предшественника.

    Чистый замер без обучения: foresee по словам первой фразы
    строит ТО ЖЕ состояние, что живой перенос (обучение замером
    не кормится — находка отладки: замер вживую сам себя портил,
    обучая модель на своих же повторах).
    """
    hit1 = 0
    hit3 = 0
    for subject, tail in PAIRS:
        guess = model.foresee(FIRST.format(subject).split(), limit=3)
        if not guess:
            continue
        if guess[0] == tail:
            hit1 += 1
        if tail in guess:
            hit3 += 1
    return hit1, hit3


def carry_is_alive() -> None:
    """1: признак предсказан из переноса (чистый замер)."""
    model = Recurrent()
    _feed_pairs(model, 300)
    hit1, hit3 = _clean_measure(model)
    expect("388-перенос: признак из переноса (>= 5 из 12 топ-1)",
           hit1 >= 5, "hit@1 {}, топ-3 {}".format(hit1, hit3))
    expect("388-перенос: топ-3 честно широк (>= 8 из 12)",
           hit3 >= 8, "топ-3 {}".format(hit3))


def growth_with_experience() -> None:
    """2: переносная способность растёт от опыта."""
    young = Recurrent()
    _feed_pairs(young, 30)
    young_hit1, young_hit3 = _clean_measure(young)
    grown = Recurrent()
    _feed_pairs(grown, 300)
    grown_hit1, grown_hit3 = _clean_measure(grown)
    expect("388-рост: 30 циклов уже выше случая (топ-3 >= 4)",
           young_hit3 >= 4, "молодая: {}".format(young_hit3))
    expect("388-рост: 300 циклов сильнее 30",
           grown_hit3 > young_hit3 or grown_hit1 > young_hit1,
           "30: {}/{}; 300: {}/{}".format(
               young_hit1, young_hit3, grown_hit1, grown_hit3))


def position_zero_is_target() -> None:
    """3: с переносом первое слово фразы — ЦЕЛЬ прогноза."""
    model = Recurrent()
    _feed_pairs(model, 3)
    # Перенос жив (последняя фраза кормления); ответная фраза
    # начинается признаком: позиция 0 — ЦЕЛЬ с кандидатами шва
    # (следующие позиции пары имеют по одному кандидату и молчат —
    # весь рост позиции — работа ПЕРВОГО слова).
    model.hear(FIRST.format(PAIRS[0][0]))
    before = model.tried()
    model.hear(SECOND.format(PAIRS[0][1]))
    after = model.tried()
    # Три позиции — ВСЕ слова фразы цели (0, 1, 2): без переноса
    # протокол даёт две (1, 2) — сравнение в проверке 6 (шов).
    expect("388-позиция-0: с переносом первое слово — цель",
           after - before == 3,
           "позиций было {}, стало {} (три слова — три цели, "
           "включая первое)".format(before, after))


def fresh_conversation_has_no_carry() -> None:
    """4: свежая модель — переноса нет (первый взгляд честен)."""
    model = Recurrent()
    expect("388-fresh: перенос до первой фразы мёртв",
           model._carry is None and not model._carry_words,
           "перенос жив до разговора?")


def seam_of_index_is_alive() -> None:
    """5: шов индекса — переход границы реплик записан."""
    model = Recurrent()
    _feed_pairs(model, 10)
    tails = {tail for _subject, tail in PAIRS}
    follows = model._follows.get("долго", {})
    seam = [word for word in follows if word in tails]
    expect("388-шов: продолжения за границей реплик живут",
           len(seam) >= 8,
           "признаков за швом: {} из 12".format(len(seam)))


def seam_tautology_skipped() -> None:
    """6: повтор слова через границу — тавтология, не цель."""
    model = Recurrent()
    _feed_pairs(model, 3)
    # Контроль: ответная фраза с ЧУЖИМ первым словом — позиция 0
    # жива (кандидаты шва); с ПОВТОРОМ последнего слова прошлой
    # реплики — честно пропущена.
    model.hear(FIRST.format(PAIRS[0][0]))          # конец: «долго»
    before = model.tried()
    model.hear(SECOND.format(PAIRS[0][1]))          # чужое первое
    alive = model.tried() - before
    model.hear(FIRST.format(PAIRS[1][0]))           # конец: «долго»
    before = model.tried()
    model.hear("долго длится вечер")                # повтор шва
    skipped = model.tried() - before
    expect("388-тавтология-шва: повтор через границу не цель",
           skipped < alive,
           "живое первое слово: {}, повтор шва: {}".format(
               alive, skipped))


def carry_dies_with_restart() -> None:
    """7: перенос — runtime, файлом не пишется (граница честна)."""
    folder = tempfile.mkdtemp(prefix="agi_stage388_")
    try:
        path = Path(folder) / "recurrent.json"
        model = Recurrent(path=path)
        _feed_pairs(model, 10)
        model.flush()
        reborn = Recurrent(path=path)
        expect("388-перезапуск: перенос не пережил (runtime)",
               reborn._carry is None and not reborn._carry_words,
               "перенос жив после рестарта?")
        # модель при этом пережила: словарь и мера на месте.
        expect("388-перезапуск: модель пережила (словарь жив)",
               reborn.words() == model.words(),
               "слова {}/{}".format(reborn.words(), model.words()))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def far_form_still_alive() -> None:
    """8: контроль 387 — дальняя форма жива на новом движке."""
    from probe387_before import far_phrases

    model = Recurrent()
    phrases = far_phrases()
    for _ in range(100):
        for phrase in phrases:
            model.hear(phrase)
    hit1 = 0
    hit3 = 0
    for phrase in phrases:
        parts = phrase.split()
        guess = model.foresee(parts[:-1], limit=3)
        if not guess:
            continue
        if guess[0] == parts[-1]:
            hit1 += 1
        if parts[-1] in guess:
            hit3 += 1
    expect("388-контроль-387: дальняя форма (>= 5 из 12 топ-1)",
           hit1 >= 5, "hit@1 {}, топ-3 {}".format(hit1, hit3))


def determinism_holds() -> None:
    """9: один порядок опыта — одна модель (байт в байт)."""
    first = Recurrent()
    second = Recurrent()
    _feed_pairs(first, 30)
    _feed_pairs(second, 30)
    probe = FIRST.format(PAIRS[0][0]).split()
    expect("388-детерминизм: прогнозы двух моделей равны",
           first.foresee(probe) == second.foresee(probe),
           "{!r} против {!r}".format(first.foresee(probe),
                                     second.foresee(probe)))


def thresholds_shrunk() -> None:
    """10: пороги конкурентов сокращены — ранг по сигналу."""
    model = Recurrent()
    _feed_pairs(model, 300)
    # Средний ранг цели среди конкурентов (матрица счётов):
    # до софтмакса правильное слово бывало лучшим по сигналу
    # и худшим по порогу; теперь ранг считается по честной шкале.
    ranks = []
    for subject, tail in PAIRS:
        guess = model.foresee(FIRST.format(subject).split(), limit=12)
        if tail in guess:
            ranks.append(guess.index(tail) + 1)
    average = sum(ranks) / len(ranks) if ranks else 99.0
    expect("388-пороги: средний ранг цели <= 3 (лучше случая 6.5)",
           average <= 3.0,
           "средний ранг: {:.2f}".format(average))


def main() -> int:
    print("= Проверки этапа 388: диалоговый уровень состояния =")
    carry_is_alive()
    growth_with_experience()
    position_zero_is_target()
    fresh_conversation_has_no_carry()
    seam_of_index_is_alive()
    seam_tautology_skipped()
    carry_dies_with_restart()
    far_form_still_alive()
    determinism_holds()
    thresholds_shrunk()
    from tools.checklib import FAIL, PASS
    print()
    print("Итог: {}/{} проверок пройдено.".format(
        len(PASS), len(PASS) + len(FAIL)))
    if FAIL:
        print("Проблемы: " + "; ".join(FAIL))
    return 1 if FAIL else 0


def run_all() -> None:
    """Все проверки этапа 388 (машина ярусов зовёт без выхода)."""
    carry_is_alive()
    growth_with_experience()
    position_zero_is_target()
    fresh_conversation_has_no_carry()
    seam_of_index_is_alive()
    seam_tautology_skipped()
    carry_dies_with_restart()
    far_form_still_alive()
    determinism_holds()
    thresholds_shrunk()


if __name__ == "__main__":
    sys.exit(main())
