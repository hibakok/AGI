# -*- coding: utf-8 -*-
"""Проверки этапа 288 (0.279.0): ХВОСТА НЕТ — спрос без смысловых слов.

Шаг 3в столпа «Поглощение без заминок» (docs/части/
Глобальные_планы_10.md; живая проба ДО кода — tools/
probe288_before.py, сцены В1–В3). Все проверки — живым оборотом
(repl_turn/repl_learn), чистых вызовов функций нет: этап меняет
ПОВЕДЕНИЕ, а не только кирпичики.

Живой итог этапа: «что умеешь» (вопрос БЕЗ оборота команды —
ни одна ветвь его не слышит) отвечает ПОГЛОЩЁННЫМ видом «команда»
по маршруту смысла — обучаемое ядро забирает выбор ветви и для
фраз, у которых нет ни оборота, ни предмета: спрос о способностях
сам и есть смысл.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import expect, repl_learn, repl_turn  # noqa: E402


def _check(name: str, condition: bool, detail: str = "") -> None:
    """Одна проверка этапа (обёртка над expect — тот же вывод)."""
    expect(name, condition, detail)


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _skilled(times: int = 8):
    """Живое состояние: вид «команда» выучен и ПОГЛОЩЕН живыми
    встречами команды «что ты умеешь» (врождённый оборот консоли)."""
    state = _fresh()
    for _ in range(times):
        repl_turn("что ты умеешь", state)
    return state


def check_glingo() -> None:
    """Морфология глагольной флексии: «умеешь» -> «умею» (морфverb)."""
    from agi.core import morphverb

    _check("288-флексии: «умеешь»/«умею» — один глагол",
          morphverb.pair("умеешь", "умею"))
    _check("288-флексии: «умеешь»/«умеет» — один глагол",
          morphverb.pair("умеешь", "умеет"))
    _check("288-флексии: супплетив «можешь»/«могу» — НЕ сводится",
          not morphverb.pair("можешь", "могу"))
    _check("288-флексии: существительные не сводятся («море»/«моря»)",
          not morphverb.pair("море", "моря"))
    _check("288-флексии: «умеешь» без пары — молчит",
          not morphverb.pair("умеешь", "море"))
    _check("288-флексии: множественное «умеете»/«умею» — один глагол",
          morphverb.pair("умеете", "умею"))
    _check("288-флексии: кандидаты «умеешь» — формы того же глагола",
          "умею" in morphverb.candidates("умеешь"))
    _check("288-флексии: кандидаты «море» — пусто (не глагол)",
          morphverb.candidates("море") == [])


def check_key() -> None:
    """Корень 2: вопросный ключ жив для глагольных форм спроса."""
    state = _skilled()
    from agi.core import embedstem

    _check("288-ключ: «умеешь» разрешается в «отв:умею» корнем флексии",
          embedstem.resolve(state.embed, "умеешь") == "отв:умею")
    # Живой оборот: asked() пишет ключ той же морфологии
    state.embed.own.asked("что умеешь")
    _check("288-ключ: хвост вопроса «что умеешь» — живой ключ",
          state.embed.own.ask_words() == ["отв:умею"])


def check_index() -> None:
    """Индекс вопросного вида: живые команды пишут пару «умею -> команда»."""
    state = _skilled()
    from agi.core import embedkind

    row = embedkind.row_kind(state.embed, ["отв:умею"])
    _check("288-индекс: пара «отв:умею -> команда» жива встречами",
          row.get("команда", 0) >= 1)
    _check("288-индекс: победитель маршрута — вид «команда»",
          embedkind.routed(state.embed, ["отв:умею"]) == "команда")
    # Корень 1 (шлюз спроса): ответ команды учится моделью себя
    _check("288-индекс: слово «умею» живо в отв:-пространстве",
          state.embed.knows("отв:умею"))


def check_twin() -> None:
    """Двойник мерит вид «команда» (прежде — 0/0 вечно)."""
    state = _skilled()
    _check("288-двойник: склад вида «команда» копит встречи",
          state.twin.totals("команда") >= 6)
    _check("288-двойник: вид «команда» готов у двойника",
          state.twin.ready("команда"))


def check_route() -> None:
    """СЦЕНА В2: спрос без оборота доходит до поглощённого вида."""
    state = _skilled()
    reply = repl_turn("что умеешь", state)
    _check("288-маршрут: «что умеешь» отвечает поглощением понимания",
          state.last_reason.startswith("поглощение пониманием"))
    _check("288-маршрут: ответ — слова порождения (список умений)",
          "умею" in reply)
    # Формы спроса — тот же маршрут (морфология + флексии)
    for phrase in ("умеешь?", "а умеешь", "умеете"):
        reply = repl_turn(phrase, state)
        _check("288-маршрут: {!r} — тем же маршрутом".format(phrase),
              state.last_reason.startswith("поглощение пониманием"))
    # Спрос с деталями: ключ — слово СПРОСА, не последний хвост фразы
    reply = repl_turn("вы умеете водить машину", state)
    _check("288-маршрут: ключ по слову спроса, не по «машине»",
          state.last_reason.startswith("поглощение пониманием"))


def check_protection() -> None:
    """Защиты честны: без обучения и без смысла маршрут молчит."""
    # Без обучения: девственный спрос — запасной ответ (не выдумка)
    state = _fresh()
    reply = repl_turn("что умеешь", state)
    _check("288-защита: без обучения — прежний запасной ответ",
          reply.startswith("Мне пока нечего ответить"))
    # Утверждение о себе — не спрос, маршрут его не слышит
    state = _skilled()
    reply = repl_learn("я умею плавать", state)
    _check("288-защита: утверждение «я умею плавать» — не маршрут",
          not state.last_reason.startswith("поглощение пониманием"))


def check_287_alive() -> None:
    """Этап 287 жив: «расскажи о мурене» ведёт прежним маршрутом сводки."""
    state = _absorbed_murena()
    reply, reason, _ = repl_learn("расскажи о мурену", state)
    _check("287-жив: просьба о предмете — поглощение порождением",
          reason.startswith("поглощение порождением"))


def _absorbed_murena():
    """Мурена выучена и поглощена (сцена этапа 287)."""
    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    for _ in range(12):
        repl_learn("что ты знаешь про мурену", state)
    return state


def run_all() -> None:
    """Все проверки этапа одной функцией (регистрация в stages.py)."""
    check_glingo()
    check_key()
    check_index()
    check_twin()
    check_route()
    check_protection()
    check_287_alive()


if __name__ == "__main__":
    run_all()
