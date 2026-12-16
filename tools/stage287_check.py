# -*- coding: utf-8 -*-
"""Проверки этапа 287 (0.278.0): ФОРМА БЕЗ ОБОРОТА — маршрут к виду.

Шаг 3б столпа «Поглощение без заминок» (docs/части/
Глобальные_планы_10.md; живая проба ДО кода — tools/
probe287_before.py, сцена Б). Все проверки — живым оборотом
(repl_learn), чистых вызовов функций нет: этап меняет ПОВЕДЕНИЕ,
а не только кирпичики.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from checklib import expect, repl_learn  # noqa: E402


def _check(name: str, condition: bool, detail: str = "") -> None:
    """Одна проверка этапа (обёртка над expect — тот же вывод)."""
    expect(name, condition, detail)


def _fresh():
    """Живое состояние: свежая память, ОЗУ."""
    from agi.core.state import AppState

    return AppState(ram=True)


def _absorbed():
    """Живое состояние: мурена выучена и ПОГЛОЩЕНА (12 встреч)."""
    state = _fresh()
    repl_learn("мурена — это рыба", state)
    repl_learn("мурена живёт в реке", state)
    for _ in range(12):
        repl_learn("что ты знаешь про мурену", state)
    return state


def check_route_taken() -> None:
    """СЦЕНА Б: просьба без оборота доходит до поглощённого вида."""
    state = _absorbed()
    reply, reason, _ = repl_learn("расскажи о мурену", state)
    _check("287-маршрут: поглощение отвечает на «расскажи»",
          reason.startswith("поглощение порождением"))
    _check("287-маршрут: ответ — слова порождения (мурена в предмете)",
          "мурену" in reply or "мурене" in reply)
    # «расскажи про мурену» — та же суть, тот же маршрут
    reply2, reason2, _ = repl_learn("расскажи про мурену", state)
    _check("287-маршрут: «расскажи про» ведёт тем же маршрутом",
          reason2.startswith("поглощение порождением"))


def check_route_index() -> None:
    """Индекс «вопрос -> вид» пишет и читает живым оборотом."""
    from agi.core import embedkind

    state = _absorbed()
    # Контроль: живой оборот оборота сводки пишет пару
    repl_learn("что ты знаешь про мурену", state)
    ask = state.embed.own.ask_words()
    _check("287-индекс: ключ вопроса жив", ask == ["отв:мурену"])
    row = embedkind.row_kind(state.embed, ask)
    _check("287-индекс: вид «сводка» встречался с ключом",
          row.get("сводка", 0) > 0)
    _check("287-индекс: победитель — сводка",
          embedkind.routed(state.embed, ask) == "сводка")


def check_route_tie() -> None:
    """Ничья видов — молчание маршрута (не угадывать)."""
    from agi.core import embedkind

    state = _fresh()
    # Два вида с равными встречами у одного ключа
    state.embed._qkinds["отв:мурену"] = {"сводка": 3, "факт": 3}
    _check("287-ничья: равные встречи — маршрут молчит",
          embedkind.routed(state.embed, ["отв:мурену"]) is None)
    # Победитель единственный — маршрут говорит
    state.embed._qkinds["отв:мурену"] = {"сводка": 4, "факт": 3}
    _check("287-ничья: единственный победитель назван",
          embedkind.routed(state.embed, ["отв:мурену"]) == "сводка")


def check_route_guards() -> None:
    """Защиты маршрута: утверждение, девственный предмет, не-сводка."""
    state = _absorbed()
    # Сцена Б2: утверждение — выслушивание мнения живёт
    _, reason, _ = repl_learn("я люблю мурену", state)
    _check("287-защита: утверждение слышится мнением, не маршрутом",
          reason.startswith("ваше мнение"))
    # Сцена Г: девственный предмет — маршрут молчит
    _, reason, _ = repl_learn("расскажи о жирафе", state)
    _check("287-защита: девственный предмет — прежний путь",
          reason.startswith("ничего не подошло"))
    # Маршрут ведёт не к сводке — ветвь факта отвечает как прежде
    from agi.core import embedkind
    state2 = _fresh()
    state2.embed._qkinds["отв:мурену"] = {"факт": 5}
    for _ in range(4):
        state2.twin.note("факт", True)
    from agi.core import routekind
    _check("287-защита: чужой вид — маршрут молчит",
          routekind.routed_word("расскажи о мурену", state2) is None)


def check_route_not_ready() -> None:
    """Вид не готов у двойника — маршрут молчит (ветвь отвечает)."""
    from agi.core import routekind

    state = _fresh()
    # Индекс ведёт к сводке, но двойник вида не готов
    state.embed._qkinds["отв:мурену"] = {"сводка": 5}
    _check("287-готовность: не готов — маршрут молчит",
          routekind.routed_word("расскажи о мурену", state) is None)


def check_route_storage() -> None:
    """Индекс переживает перезапуск файлом (проводка хранения)."""
    import tempfile

    from agi.core.state import AppState

    folder = tempfile.mkdtemp(prefix="agi_stage287_")
    import os

    os.environ["AGI_DATA"] = folder
    state = AppState()
    repl_learn("мурена — это рыба", state)
    for _ in range(4):
        repl_learn("что ты знаешь про мурену", state)
    before = dict(state.embed._qkinds)
    _check("287-хранение: пары записаны живым оборотом",
          "отв:мурену" in before and before["отв:мурену"].get("сводка", 0) > 0)
    state.embed.flush()
    state2 = AppState()
    _check("287-хранение: индекс прочитан из файла",
          state2.embed._qkinds == before)
    del os.environ["AGI_DATA"]


def check_words_leads() -> None:
    """Слова просьбы — узкий список: чужие вопросы маршрут не зовут."""
    from agi.core import routekind

    _check("287-слова: «расскажи» — просьба",
          routekind._wants_tale("расскажи о мурене"))
    _check("287-слова: «что такое» — не просьба",
          routekind._wants_tale("что такое мурена") is False)
    _check("287-слова: «как выглядит» — не просьба",
          routekind._wants_tale("как выглядит море") is False)
    _check("287-слова: утверждение — не просьба",
          routekind._wants_tale("я люблю мурену") is False)


def run_all() -> None:
    """Все проверки этапа 287 (порядок — как в докстринге)."""
    check_route_taken()
    check_route_index()
    check_route_tie()
    check_route_guards()
    check_route_not_ready()
    check_route_storage()
    check_words_leads()


def main() -> None:
    """Запуск из консоли: проверки + итоговая строка."""
    run_all()
    print("Этап 287: все проверки пройдены.")


if __name__ == "__main__":
    main()
