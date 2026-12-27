# -*- coding: utf-8 -*-
"""Кузница: разбор просьбы с примерами (этап 426, вынесен из forge.py).

Гигиена потолка строк (ЭТАП 466: forge.py дорос до 520 строк —
методика «файл растёт — делим»; прецедент — forge_text.py из
forge.py этапа 432): разбор просьбы — самостоятельный кирпичик
кузницы, ему своё место. Перенесено без изменения смысла: ворота,
чистка и потолки прежние до байта; forge переэкспортирует parse
(старые вызовы работают без правок — прецедент remember/forget
этапа 434).

Кирпичики модуля (по методике: вход, выход, функция):

- parse(phrase) -> (предмет, примеры) / None — просьба с батареей
  «предмет: вход = ответ, …» кузнице.

Модуль — чистый разбор фразы: знает пару и синтезную чистку;
ни про состояние, ни про консоль, ни про хранение он не знает.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

_Example = Tuple[str, str]

# Ворота собственного разбора (шире синтезного: числовые батареи
# прежним разбором не брались). Потолки — та же валюта, что synparse.
MAX_SUBJECT_WORDS = 6   # слов в предмете просьбы
MIN_EXAMPLES = 2        # пар для попытки
MAX_INPUT = 4           # слов во входе примера
MAX_OUTPUT = 6          # слов в ответе примера


def parse(phrase: str) -> Optional[Tuple[str, List[_Example]]]:
    """Разбор просьбы с примерами: (предмет, примеры) / None.

    Форма та же, какой учат синтез: «предмет: вход = ответ, вход =
    ответ» (разделители пар — «;» или «,», стороны — «=»); чистка
    сторон — та же валюта, что у синтеза (synparse._clean_example:
    дефис, точка и плюс — материал человека). Отличие — НЕ ворота
    глаголов: батареи чисел и списков («числа больше двух: 1 2 3 4
    = 3 4») прежним разбором не брались вовсе (глухота запасного
    ответа — замер пробы ДО кода). Вопрос («?») просьбой не считается.
    """
    from .pairparse import pairs as _pairs  # этап 437: один источник
    from .synparse import _clean_example  # та же валюта чистки

    parts = phrase.split(":", 1)
    if len(parts) != 2 or "：" in phrase:
        parts = phrase.split("：", 1)
    if len(parts) != 2:
        return None
    subject = " ".join(parts[0].split())
    if not subject or len(subject.split()) > MAX_SUBJECT_WORDS:
        return None
    if "?" in phrase:
        return None
    # ЭТАП 437 (гласное равенство батарей; проба ДО кода — tools/
    # probe437_before.py): прежде разрез по первому «=» и запятая
    # реже тела рвали материал («кот=мурка, дом=ива = 2» -> пары
    # «кот»->«мурка», «дом»->«ива 2» — мусор, из которого поиск
    # мог смонтировать ЛОЖНУ способность, а честная правда
    # молчала вечно). Теперь пары режет ОДИН источник на оба
    # органа (pairparse.pairs): гласный « = » — якорь сторон,
    # слитное «кот=мурка» — МАТЕРИАЛ входа (валюта знаков человека
    # 325/330/350), ответ — до знака с «=» в окне (валюта 327/344),
    # слитный режим — прежние окна побитово (legacy «мир=3» жива).
    examples: List[_Example] = []
    for given_raw, expected_raw in _pairs(parts[1]):
        given = _clean_example(given_raw)
        expected = _clean_example(expected_raw)
        if not given or not expected:
            continue
        if len(given.split()) > MAX_INPUT:
            continue
        if len(expected.split()) > MAX_OUTPUT:
            continue
        examples.append((given, expected))
    if len(examples) < MIN_EXAMPLES:
        return None
    return subject, examples
