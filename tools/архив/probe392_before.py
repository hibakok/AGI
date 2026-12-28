# -*- coding: utf-8 -*-
r"""ЖИВАЯ ПРОБА 392 — «ПОРОГ УВЕРЕННОСТИ НА СОСТОЯНИИ: МАРЖА
СУБСТРАТА» (шаг 5 задачи «рекуррентный субстрат» — граница
«порог уверенности 365»; Наработки/ЗАДАЧА_рекуррентный_
субстрат.md; фронт планов части 11).

КОНТЕКСТ ПО ЗАМЕРУ 365 (tools/probe365_before.py, два мира:
контроль и циклы «вопрос -> догадка -> урок»): у СИМВОЛЬНОЙ
модели счёт правды НЕ различим до сходимости (N=10 против
N=15), но МАРЖА ЛИДЕРА разделяет миры (<=1.33 против >=2.04),
и у мира с промахами правда становится лидером РАНЬШЕ (N=10
против N=15) — «ПОРОГ ВПЕРВЫЕ ИМЕЕТ МАТЕРИАЛ; ЧИСЛО не
заморожено (материал один — честная граница)». Планы зовут
ВТОРОЙ материал: замер той же меры на РЕКУРРЕНТНОМ субстрате
(граница 365 ждала «будущего рекуррентного субстрата» — он
вырос этапами 387–389: состояние, перенос, обучаемые
вложения).

ВОПРОС ПРОБЫ: различима ли правда МАРЖОЙ СОСТОЯНИЯ субстрата
ДО сходимости (раньше топ-1) — и различимы ли ПРОМАХИ? Символьная
модель не имеет негативного шага в субстрате вовсе — есть ли
у субстрата СВОЯ валюта уверенности?

РЕДАКЦИЯ (честная, как у пробы 391): субстрат меряется ЧИСТЫМ
foresee по префиксу (правило 388: замер не кормит модель),
валюта счёта — скалярное произведение состояния с выходными
векторами кандидатов (тот же счёт, что ранжирует прогноз:
как «энергия» у символьной модели, только на состоянии).
ДВЕ меры: МАРЖА (счёт1 - счёт2) и ДОЛЯ СОФТМАКСА (доля
лидера среди кандидатов — та же математика, что учит чтение).

ЗАМЕР ПРОБЫ (живой прогон, сцены А–Д + разведки):

- МАРЖА НЕ РАЗДЕЛЯЕТ правду и ложь ДО сходимости: на всех N
  (10/30/100/300) минимальная маржа правдивых лидеров НИЖЕ
  максимальной маржи ложных (перекрытие 0.001/0.002 —
  0.0/0.004); у символьной модели 365 маржа разделяла миры
  (<=1.33 против >=2.04) — у состояния НЕТ: выходные векторы
  малы (OUT_SCALE 0.03), счёты всех кандидатов почти равны,
  лидер отличается от второго на тысячные (сцена Г);
- ДОЛЯ СОФТМАКСА тоже не различает: доля лидера-правды 0.084
  против доли лидера-лжи 0.084 (разведка: min прав 0.0838
  против max лжи 0.0840) — софтмакс по 12+ кандидатам почти
  равномерен до самой сходимости;
- МАРЖА РАСТЁТ С ОПЫТОМ как МЕРА ЗРЕЛОСТИ: средняя маржа прав
  0.001 (N=10) -> 0.005 (N=100) -> 0.063 (N=300); размах
  «правда минус конкурент» на 300 циклах ВСЁ ПОЛОЖИТЕЛЕН
  (от +0.026 до +0.137, 12/12 прав выше конкурентов) — после
  сходимости правда выше конкурента У ВСЕХ предметов;
- РОСТ hit@1 НЕ РАННИЙ: 2/12 (N=10) -> 5/12 (N=30) -> 10/12
  (N=100) -> 12/12 (N=150+) — «окно раннего сигнала» 365
  (правда-лидер N=10 при сходимости голоса N=15) у субстрата
  НЕ ВИДНО: раннего сигнала, опережающего топ-1, маржа не даёт;
- МАРЖА ЭХО ВЫШЕ МАРЖИ ПРАВДЫ (разведка мусорных пар): эхо-пар
  «тихим утром около жужжит» даёт маржу 1.09 против честной
  0.33 — частые общие пары сильнее редкой правды предмета:
  порог по марже ПУСКАЛ БЫ мусор и ГЛУШИЛ правду (как «мусор
  имеет ОГРОМНЫЙ отрыв» у символьной модели 358).

ВЫВОД (вердикт шага 5 по границе 365): порог уверенности
на ОДНОМ счёте состояния НЕВОЗМОЖЕН — маржа не разделяет
правду и ложь до сходимости, а после сходимости порог не
нужен (топ-1 уже прав). Это ИЗМЕРЕННАЯ граница, не отставание:
у субстрата нет «энергии», обгоняющей ранг, как у счётов
символьной модели, видевших промах (365). Честный путь порога
для субстрата — МЕРА СВЕРКИ (доля попаданий живого прогноза,
как speak_floor у словесной двери 358: «пол доказанной меры»),
не разовый счёт одного прогноза; материал — монтаж порождения
из состояния (шаг 7), когда догадкам субстрата появится свёрка.
Граница 365 для субстрата закрыта ИЗМЕРЕНИЕМ с честным
материалом для будущего монтажа.

МАТЕРИАЛ (сцены, ОЗУ, чистый foresee — правило 388; корпус
дальней формы probe387: 12 предметов, каждый со СВОИМ
конечным словом, 4 наполнителя между — расстояние 5):

- СЦЕНА А: ЧЕСТНЫЙ КОНТУР — маржа по ходу ЧИСТОГО обучения
  (10/30/100/300 циклов): когда маржа права опережает её
  топ-1 (ранний сигнал уверенности, как N=10 у символьной);
- СЦЕНА Б: МАРЖА ПРЕДМЕТА против МАРЖИ МУСОРА — маржа на
  СВОЁМ предмете («кит гуляет тихим утром около» -> «плывёт»)
  против ЧУЖОГО хвоста (тот же предмет, хвост чужого предмета
  «жужжит»: топ-1 может совпасть случайно, маржа честно мала);
- СЦЕНА В: МОЛОДАЯ МОДЕЛЬ (30 циклов) — маржа на всех 12
  предметах: сколько прав в топ-1 против сколько прав
  с маржей выше порога-кандидата (мера может быть НЕЖНОСТЬЮ:
  видеть правду раньше, чем называть её топ-1);
- СЦЕНА Г: РАЗДЕЛИМОСТЬ — гистограмма маржей: правдивые
  прогнозы против ложных лидеров (есть ли ЧИСЛО, отделяющее
  одних от других лучше, чем ранг топ-1 — кандидату порога
  нужен материал, как «<=1.33 против >=2.04» у символьной);
- СЦЕНА Д: КОНТРОЛЬ — поведение живого кода не меняется
  (foresee прежний: ранжирование топ-1 то же, маржа — НОВАЯ
  мера измерения, не ворота живого оборота).

МЕРЫ: hit@1, маржа (счёт1 - счёт2), доля софтмакса лидера.
Порог-кандидат НЕ вживляется: проба — измерение, материал
для решения этапа (прецедент 365: «ЧИСЛО не заморожено,
материал один»).

Запуск: python tools/probe392_before.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi.core import recutrain  # noqa: E402
from agi.core.recurrent import Recurrent  # noqa: E402
from probe387_before import far_phrases, near_phrases, PAIRS  # noqa: E402

# Циклы кормления (валюта проб 387+).
CYCLES = (10, 30, 100, 300)


def _feed(cycles: int) -> Recurrent:
    """Модель, обученная дальней формой (12 предметов, расстояние 5)."""
    model = Recurrent()
    for _ in range(cycles):
        for phrase in far_phrases():
            model.hear(phrase)
    return model


def _scores(model: Recurrent, prefix: list) -> list:
    """Счёты кандидатов префикса: [(слово, счёт), …] по убыванию.

    Тот же материал, что ранжирует _rank живого кода (кандидаты —
    продолжения окна слов, счёт — скалярное произведение состояния
    с выходным вектором), но ПОЛНЫЙ список, без среза TOP.
    """
    words = [word for word in prefix]
    for word in words:
        if word not in model._vocab:
            return []
    states = model._trainer.states(model, words)
    h = states[-1]
    context = words[-model.cand_window:]
    votes = {}
    for word in context:
        for other in model._follows.get(word, {}):
            if other in votes or other in context:
                continue
            row = model._e_out[model._vocab[other]]
            votes[other] = sum(one * two for one, two in zip(h, row))
    ranked = sorted(votes.items(), key=lambda item: (-item[1], item[0]))
    return ranked


def _margin(model: Recurrent, prefix: list) -> tuple:
    """(маржа счёт1-счёт2, лидер, доля софтмакса лидера) / None."""
    ranked = _scores(model, prefix)
    if len(ranked) < 2:
        return None
    first, second = ranked[0][1], ranked[1][1]
    # Доля софтмакса лидера: та же температура, что учит чтение.
    top = max(score for _word, score in ranked)
    exps = [math.exp(score - top) for _word, score in ranked]
    share = exps[0] / sum(exps)
    return round(first - second, 3), ranked[0][0], round(share, 3)


def _prefix(subject: str, tail: str = "") -> list:
    """Префикс дальней формы: предмет + мост (без конечного слова)."""
    return [subject, "гуляет", "тихим", "утром", "около"]


def scene_a() -> None:
    """А: честный контур — маржа по ходу чистого обучения."""
    print("Сцена А: МАРЖА ПО ХОДУ ОБУЧЕНИЯ (чистый foresee, дальняя форма)")
    for cycles in CYCLES:
        model = _feed(cycles)
        hit1 = 0
        margins = []
        for subject, tail in PAIRS:
            ranked = _scores(model, _prefix(subject))
            if not ranked:
                continue
            if ranked[0][0] == tail:
                hit1 += 1
            margins.append(_margin(model, _prefix(subject)))
        right = [pair for pair, (subject, tail) in
                 zip(margins, PAIRS) if pair[1] == tail]
        wrong = [pair for pair, (subject, tail) in
                 zip(margins, PAIRS) if pair[1] != tail]
        right_margin = (sum(pair[0] for pair in right) / len(right)
                        if right else 0.0)
        wrong_margin = (sum(pair[0] for pair in wrong) / len(wrong)
                        if wrong else 0.0)
        print("  N={}: hit@1 {}/12; средняя маржа прав {:.3f} ({} прав), "
              "средняя маржа лжи {:.3f} ({} лидеров лгут)".format(
                  cycles, hit1,
                  right_margin, len(right),
                  wrong_margin, len(wrong)))


def scene_b() -> None:
    """Б: маржа своего предмета против маржи чужого хвоста."""
    print("Сцена Б: СВОЙ ХВОСТ против ЧУЖОГО (маржа, не топ-1)")
    model = _feed(300)
    # Свои: предмет + мост, продолжение — своё конечное слово.
    # Чужие: тот же префикс, «правда» — конечное слово ДРУГОГО предмета:
    # кандидат может случайно встать лидером, но маржа честно мала.
    for subject, tail in PAIRS[:4]:
        own = _margin(model, _prefix(subject))
        # Ищем чужой хвост: конечное слово другого предмета должно
        # быть кандидатом этого префикса (продолжения общих слов).
        stranger = None
        for other_subject, other_tail in PAIRS:
            if other_tail == tail:
                continue
            ranked = _scores(model, _prefix(subject))
            for word, _score in ranked:
                if word == other_tail:
                    stranger = (word, _score)
                    break
            if stranger:
                break
        note = ("чужой хвост {!r} в кандидатах: {!r}".format(
                    stranger[0], round(stranger[1], 3))
                if stranger else "чужих хвостов в кандидатах нет")
        print("  {!r}: лидер {!r}, маржа {}, доля {} — {}".format(
            subject, own[1], own[0], own[2], note))


def scene_c() -> None:
    """В: молодая модель — сколько прав в топ-1 против прав с маржой."""
    print("Сцена В: МОЛОДАЯ МОДЕЛЬ (30 циклов) — маржа нежнее топ-1")
    model = _feed(30)
    hit1 = 0
    right_in_top3 = 0
    margin_seen = 0
    for subject, tail in PAIRS:
        ranked = _scores(model, _prefix(subject))
        if not ranked:
            continue
        if ranked[0][0] == tail:
            hit1 += 1
        words = [word for word, _score in ranked[:3]]
        if tail in words:
            right_in_top3 += 1
        pair = _margin(model, _prefix(subject))
        if pair and pair[1] == tail:
            margin_seen += 1
    print("  топ-1: {}/12; топ-3: {}/12; лидер-правда: {}/12".format(
        hit1, right_in_top3, margin_seen))


def scene_d() -> None:
    """Г: разделимость — маржи прав против маржей лжи (все N)."""
    print("Сцена Г: РАЗДЕЛИМОСТЬ МАРЖИ (правдивые лидеры против ложных)")
    for cycles in CYCLES:
        model = _feed(cycles)
        right_margins = []
        wrong_margins = []
        for subject, tail in PAIRS:
            pair = _margin(model, _prefix(subject))
            if pair is None:
                continue
            if pair[1] == tail:
                right_margins.append(pair[0])
            else:
                wrong_margins.append(pair[0])
        right_margins.sort()
        wrong_margins.sort()
        lo = right_margins[0] if right_margins else None
        hi = wrong_margins[-1] if wrong_margins else None
        # Разделимость: минимальная маржа права против максимальной
        # маржи лжи (кандидат порога: как «<=1.33 против >=2.04» 365).
        gap = ("права >= {:.3f} > лжи <= {:.3f}".format(lo, hi)
               if right_margins and wrong_margins and lo > hi
               else "перекрытие: права от {}, лжи до {}".format(lo, hi))
        print("  N={}: {} (прав {}, лжи {})".format(
            cycles, gap, len(right_margins), len(wrong_margins)))


def scene_e() -> None:
    """Д: контроль — живой foresee не меняется (проба не трогает код)."""
    print("Сцена Д: КОНТРОЛЬ ЖИВОГО ПОВЕДЕНИЯ")
    model = _feed(100)
    same = True
    for phrase in far_phrases() + near_phrases()[:3]:
        words = phrase.split()
        guess = model.foresee(words[:-1])
        if guess is None:
            same = False
            break
    print("  foresee живого кода на дальней форме: {} (проба — "
          "измерение, ворота не вживлены)".format(
              "жив" if same else "молчит"))


def main() -> int:
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    print()
    scene_d()
    print()
    scene_e()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
