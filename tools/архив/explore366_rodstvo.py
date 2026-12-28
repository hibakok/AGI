# -*- coding: utf-8 -*-
r"""РАЗВЕДКА 366 (новый род) — материал для программ НАД ЗНАНИЕМ.

Контекст (материал главнейшего интереса этажа 6, названный
ревизиями 148/156/159 и планами части 11): замер пробы 361
показал фундаментальную границу метода примеров — «ответ —
не функция входа» («объясни слово» методом примеров не строится
ВООБЩЕ: понимание не функция). Вывод замера: выход за метод
примеров — НЕ «больше кирпичей», а ДРУГОЙ РОД. Эта разведка
меряет ЖИВОЙ материал для такого рода: что система отвечает
на просьбу-объяснение СЕГОДНЯ и что для ответа уже лежит
в знании.

Вопросы:

(1) что отвечает живой оборот на «объясни X» при живом знании
    (прямое измерение сегодняшнего поведения);
(2) какой материал о X лежит в знании (факты, связи, свойства,
    действия, соседи поля) — из чего род мог бы КОМПОЗИРОВАТЬ
    ответ;
(3) как выглядит пример-объяснение человека: «объясни кот =
    зверь который мяукает» — какие СЛОТЫ в нём и может ли
    выравнивание примеров по предмету (X -> placeholder)
    родить скелет с запросами к знанию;
(4) чем сегодняшний «сводка о слове» (wordsummary) уже отвечает
    на «что ты знаешь про X» — род должен быть ЧЕСТНЕЕ
    суммы (композиция, не перечисление), разведка меряет
    разницу.

Проба — измерение, не экзамен: выходной код всегда 0.
Запуск: python tools/explore366_rodstvo.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agi.core import wordsummary  # noqa: E402
from agi.core.state import AppState  # noqa: E402
from tools.checklib import repl_turn  # noqa: E402

# Материал: предмет, о котором знание ЖИВЁТ (тройка, свойство,
# действие, связь), и предмет-новичок для проверки родовой
# общности.
KNOWN = "кит"
NOVICE = "тюлень"


def teach(state: AppState) -> None:
    """Живое знание о предмете: тройка, свойство, действие, связь."""
    for phrase in ("кит это зверь",
                   "кит большой",
                   "кит дышит лёгкими",
                   "кит живёт в океане"):
        repl_turn(phrase, state)
    repl_turn("тюлень это зверь", state)
    repl_turn("тюлень питается рыбой", state)


def scene_a() -> None:
    """(1) что система отвечает на «объясни X» сегодня."""
    print("Сцена (1): сегодняшний ответ на «объясни X»")
    state = AppState(ram=True)
    teach(state)
    for ask in ("объясни кит", "объясни слово кит", "расскажи про кит"):
        print("  «{}» -> «{}»".format(ask, repl_turn(ask, state)))


def scene_b() -> None:
    """(2) материал о предмете, лежащий в знании."""
    print("Сцена (2): материал знания о предмете")
    state = AppState(ram=True)
    teach(state)
    summary = wordsummary.summary("что ты знаешь про кит", state)
    print("  сводка о «кит»: {}".format(summary))
    direct = [pair for pair in state.memory.items()
              if "кит" in pair[0]]
    print("  фактов с «кит» в ключе: {} — {}".format(
        len(direct), direct))
    print("  связей-кандидатов: {}".format(
        len(state.relations.candidates())))
    print("  слов в нейро-словаре: {}".format(len(state.embed.all_words())))
    print("  слов поля с «кит»: {}".format(
        [word for word in state.embed.all_words()
         if state.field.knows(word)][:8]))


def scene_c() -> None:
    """(3) пример-объяснение: слоты для выравнивания."""
    print("Сцена (3): пример-объяснение человека — разбор")
    # Живой пример: учим объяснение фразой и смотрим, как
    # система его слышит сегодня (какой ветвью).
    state = AppState(ram=True)
    teach(state)
    reply = repl_turn("объясни кит = зверь который дышит лёгкими", state)
    print("  урок-объяснение услышан: «{}»".format(reply))
    # Выравнивание примеров двух предметов: общий скелет?
    one = "зверь который дышит лёгкими".split()
    two = "зверь который питается рыбой".split()
    shared = [word for word in one if word in set(two)]
    print("  общий скелет двух примеров: {}".format(shared))
    slots_one = [word for word in one if word not in set(two)]
    slots_two = [word for word in two if word not in set(one)]
    print("  слоты примера «кит»: {}".format(slots_one))
    print("  слоты примера «тюлень»: {}".format(slots_two))


def scene_d() -> None:
    """(4) сводка сегодня — чем род должен быть честнее."""
    print("Сцена (4): сводка о слове против объяснения")
    state = AppState(ram=True)
    teach(state)
    summary = wordsummary.summary("что ты знаешь про кит", state)
    text = summary[0] if summary else ""
    print("  длина сводки: {} строк".format(len(text.split("\n"))))
    print("  сводка начинается: «{}»".format(
        text.split("\n")[0][:80] if text else "тишина"))
    ask = repl_turn("объясни кит", state)
    print("  «объясни кит» -> «{}»".format(ask[:80]))


def main() -> int:
    scene_a()
    print()
    scene_b()
    print()
    scene_c()
    print()
    scene_d()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
