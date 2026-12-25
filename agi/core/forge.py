# -*- coding: utf-8 -*-
"""Кузница: вся петля способности на общем языке (этап 426).

КОРЕННОЕ ИСПРАВЛЕНИЕ (задача «программа пишет программы», уровень 10
«Глобальных планов»): единственный орган само-программирования —
синтез — был замкнутым миром строк (47 готовых кирпичей; фильтры,
карты и свёртки над списками и числами невыразимы — живая проба ДО
кода, tools/probe426_before.py: отказы и глухота). Кузница — ОТКРЫТАЯ
основа: маленькие ортогональные примитивы над типами (строка/число/
список, forge_lang), поиск композиции по примерам с ЧЕТЫРЬМЯ
универсальными гейтами честности (forge_search — вместо десятков
предметных гейтов), сборка НАСТОЯЩЕГО Python-модуля (forge_make)
и принятие той же петлёй песочницы (sandbox.make): монтаж ветвью
опыта, летопись роста, снятие не-умений, методстат и поглощение —
БЕЗ новых механизмов (мост этапа 425 работает для кузницы даром).

ДВА ШВА интеграции (оба — только в точке, где прежний путь молчит;
ответы синтеза и его гейтов побитово прежние):

- synthesis.reply, разбор не удался (parse None): после честного
  «мало примеров» synteach — forge.reply пробует свой разбор
  (предмет + двоеточие + пары «вход = ответ»; материал чисел
  и списков прежним разбором не брался вовсе);
- synthesis.reply, поиск не нашёл: ДО записи спроса — forge.
  try_subject: нашла — монтаж и ответ; не нашла — прежний отказ.

Кузница пишет программы НАСТОЯЩИМ Python-кодом: ответ монтажа
показывает solve-строку программы (требование 9 цели — всемогущество
через программирование: код — артефакт, видимый человеку).

Реестр data/forge.json (переживает перезапуск, восстанавливается
песочницей при первом скане — та же валюта, что data/synthesis.json):
предмет -> шаги программы + примеры; чертёж пересобирается
детерминированно, файлы кирпичиков перепроверяются заново (иммунная
система жива: битый файл не монтируется).

Кирпичики модуля (по методике: вход, выход, функция):

- parse(phrase) -> (предмет, примеры) / None: просьба с примерами
  кузницы (свой разбор — шире чисел и списков, та же чистка сторон,
  что у synparse._clean_example);
- reply(phrase, state) -> (текст, причина, уверенность) / None —
  шов «разбор не удался»;
- try_subject(subject, examples, state, phrase, relearned) ->
  (текст, причина, уверенность) / None — шов «поиск не нашёл»;
- remember / forget / restore — реестр data/forge.json.

Модуль — ветвь мышления над песочницей (как synthesis над поиском):
знает состояние, реестр не-умений и нейро-основу умений; ни про
консоль, ни про хранение путей он не знает.
"""
from __future__ import annotations

import json
from typing import List, Optional, Tuple

from ..system import files
from . import cantdo, forge_make, forge_search
from .forge_lang import is_branch  # развилка — форма программы (428)
from .state import AppState

# Ворота собственного разбора (шире синтезного: числовые батареи
# прежним разбором не брались). Потолки — та же валюта, что synparse.
MAX_SUBJECT_WORDS = 6   # слов в предмете просьбы
MIN_EXAMPLES = 2        # пар для попытки
MAX_INPUT = 4           # слов во входе примера
MAX_OUTPUT = 6          # слов в ответе примера
MAX_PILLARS = 8         # опор поиска (этап 427: потолок назван)

_Example = Tuple[str, str]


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
    pairs: List[_Example] = []
    for chunk in parts[1].replace(";", ",").split(","):
        sides = chunk.split("=")
        if len(sides) != 2:
            continue
        given = _clean_example(sides[0])
        expected = _clean_example(sides[1])
        if not given or not expected:
            continue
        if len(given.split()) > MAX_INPUT:
            continue
        if len(expected.split()) > MAX_OUTPUT:
            continue
        pairs.append((given, expected))
    if len(pairs) < MIN_EXAMPLES:
        return None
    return subject, pairs


def _already(subject: str, examples: List[_Example], state) -> bool:
    """Принятая способность воспроизводит новые примеры?"""
    module = state.sandbox.mounted_module(subject)
    if module is None:
        return False
    try:
        return all(module.render(given) == expected
                   for given, expected in examples)
    except Exception:  # чужой битый модуль — не «уже есть»
        return False


def _note_demand(subject: str, state, phrase: str) -> int:
    """Спрос реестра не-умений темой просьбы (та же валюта, что
    отказы синтеза); возвращает живой номер спроса."""
    asked = state.cantdo.note(cantdo.ask_subject(subject) or subject)
    if phrase:
        state.gaps.resolve(phrase)
    return asked


def _pair_text(subject: str, count: int, names: List[str],
               asked: int) -> Tuple[str, str, str]:
    """Честная просьба различительной пары (валюта гейта 399)."""
    return ("Ваши примеры подходят не одной моей догадке — их {} ({}). "
            "Одна из них — совпадение, не смысл. Дайте ещё одну пару "
            "«вход = ответ» в ту же просьбу — где догадки расходятся. "
            "Записала в не-умения (спрос: {}).".format(
                count, "; ".join(names), asked),
            "кузница: правды расходятся на пробах ({})".format(subject),
            "не уверен")


def _thin_text(subject: str, asked: int) -> Tuple[str, str, str]:
    """Честная просьба новой пары: материал не различает правду."""
    return ("Ваши примеры сводятся к одной правде — так совпадение "
            "не отличить от смысла. Дайте ещё одну пару «вход = ответ» "
            "в ту же просьбу — с другим входом и другим ответом. "
            "Записала в не-умения (спрос: {}).".format(asked),
            "кузница: материал тонок, правда одна ({})".format(subject),
            "не уверен")


def _mount_text(subject: str, steps, examples: List[_Example],
                green: int) -> Tuple[str, str, str]:
    """Ответ о найденной программе: путь, код, честные числа.

    ЭТАП 428: развилка показывается своим именем — «если
    одно_слово: обрат, иначе: слова -> перевёрнутые -> слитно»
    (forge_branch.branch_name; плоская программа — прежним
    describe, побитово)."""
    if is_branch(steps):
        from .forge_branch import branch_name

        shown = branch_name(steps)
    else:
        shown = forge_search.describe(steps)
    solve_line = "def solve(x): return {}".format(
        forge_make._expression(steps) if not is_branch(steps)
        else forge_make._branch_expression(steps))
    fresh = ", свежая пара тоже" if len(examples) >= 4 else ""
    return ("Такой способности у меня не было — и я НАШЛА её сама "
            "поиском на своём ОБЩЕМ языке (строки, числа, списки): "
            "«{}» = {} ({} из {} примеров сошлись{}). Программа — "
            "настоящий Python: {}. Программа сохранена — переживёт "
            "перезапуск. Теперь спросите «{}: {}» — вычислю.".format(
                subject, shown, green, len(examples), fresh,
                solve_line, subject, examples[0][0]),
            "мой ветвь опыта «{}», найден поиском кузницы: программа "
            "{}".format(subject, shown),
            "уверен")


def _relearn_text(subject: str, steps, examples: List[_Example],
                  green: int) -> Tuple[str, str, str]:
    """Ответ о переученной программе: было/стало — откат не молчалив."""
    text, reason, confidence = _mount_text(subject, steps, examples, green)
    return ("Моя прежняя программа «{}» не воспроизводила новые "
            "примеры — я сняла её и {}".format(subject)
            + text[len("Такой способности у меня не было — и "):],
            reason.replace("найден поиском кузницы",
                           "перепринят поиском кузницы"),
            confidence)


def _pillars(state: AppState, exclude: str) -> tuple:
    """Опоры поиска: принятые КУЗНИЧНЫЕ умения ((предмет, шаги), ...).

    ЭТАП 427 (бутстрап): песочница знает принятые способности; у
    кузничных модулей есть живые FORGE и STEPS (шаги общего языка).
    Опровергаемый предмет исключён (сам-не-опора); чужие (синтезные)
    модули честно пропускаются — их программа не шаги языка. Число
    опор — потолком MAX_PILLARS: каждая раздувает перебор, потолок
    назван числом (та же валюта, что BEAM).
    """
    pillars = []
    for name in state.sandbox.subjects():
        if name == exclude:
            continue
        module = state.sandbox.mounted_module(name)
        steps = getattr(module, "STEPS", None)
        if not getattr(module, "FORGE", False) or not steps:
            continue  # синтезная способность — не опора языка
        pillars.append((name, tuple(steps)))
        if len(pillars) >= MAX_PILLARS:
            break
    return tuple(pillars)


def try_subject(subject: str, examples: List[_Example], state: AppState,
                phrase: str = "",
                relearned: bool = False
                ) -> Optional[Tuple[str, str, str]]:
    """Петля кузницы для разобранной просьбы: ответ / None.

    None — кузница бессильна (поиск не нашёл): прежний путь ответит
    своим отказом, поведение не меняется. Иначе — честные ответы:
    материал тонок / правды расходятся (просьба пары, та же валюта,
    что гейты синтеза) / НАШЛА — монтаж через песочницу (реестр,
    нейро-основа умений, летопись — та же петля, что у чертежей).
    Принятая способность, воспроизводящая новые примеры, — честное
    «уже есть»; опровергнутая — снятие ТОЛЬКО в точке смены найденным
    (правило этапа 414). ЭТАП 427: поиск опирается на ПРИНЯТЫЕ
    кузничные умения (бутстрап — язык растёт из опыта). ЭТАП 428:
    после провала плоского поиска — ВТОРАЯ попытка развилкой
    (forge_branch: условное исполнение; развилка — не подмена
    плоской правды, а её расширение: цепочка, найденная плоским
    поиском, была бы найдена им и раньше развилки).

    ЭТАП 429 (память поиска — tools/probe429_before.py, сцены A/D):
    быстрый путь молчания живёт В synthesis.reply ДО дверей синтеза
    (единый шов: прежняя точка после пустого syndoors делала вторую
    встречу СТОЛЬКО ЖЕ дорогой, сколько первую); try_subject только
    ЗАПИСЫВАЕТ молчания после провала поиска (не нашлось / пара /
    мало — материал копится для контура «язык растёт сам»,
    forge_memory.Store.silences) и снимает запись при монтаже
    (успех стирает молчание). Живая запись «ок» в памяти не бывает;
    запись слепа (язык вырос — отпечаток не тот) — поиск заново,
    прежнее «не нашлось» честно может найтись (граница-позитив
    сцены C: рост языка опорой жив, диагностика diag429_scene_c).
    """
    # Память поиска (этап 429): try_subject ЗАПИСЫВАЕТ молчания после
    # провала поиска и снимает при монтаже. ЭТАП 430 (рана-1 замера
    # probe430_before): быстрый путь ЧТЕНИЯ — единая точка в контуре
    # роста (forge_grow.fast_path): живёт ДО перебора и на прямой
    # дороге кузницы (этап 429 держал его только в synthesis.reply),
    # и на синтезной (synthesis.reply зовёт ту же точку).
    from . import forge_grow, forge_memory

    fast = forge_grow.fast_path(subject, examples, state)
    if fast is not None:
        return fast
    fingerprint = forge_grow.fingerprint(state.sandbox)
    memory = forge_memory.load(state.sandbox)
    if subject in state.sandbox.subjects():
        if _already(subject, examples, state):
            memory.clear(subject)  # говорящий предмет молчания не несёт
            return ("Способность «{}» у меня уже есть — я нашла её "
                    "раньше поиском на общем языке. Спросите «{}: {}» — "
                    "вычислю программой.".format(
                        subject, subject, examples[0][0]),
                    "кузница: способность уже принята ({})".format(subject),
                    "уверен")
        relearned = True  # опровергнута — смена только найденным (414)
    status, payload = forge_search.find(subject, examples,
                                        skills=_pillars(state, subject))
    if status == "мало":
        asked = _note_demand(subject, state, phrase)
        memory.note(subject, "мало", examples, fingerprint)
        return _thin_text(subject, asked)
    if status == "пара":
        count, names = payload
        asked = _note_demand(subject, state, phrase)
        memory.note(subject, "пара", examples, fingerprint,
                    truths=tuple(names))
        return _pair_text(subject, count, names, asked)
    program = None
    if status == "ок":
        program = payload
    else:
        # ЭТАП 428: плоский поиск молчит — развилка (условное
        # исполнение). Гейты те же (свежая пара, различитель,
        # одиночная сторона — прецедент 413); отказ развилки не
        # подменяет прежний отказ синтеза (шов 426 жив).
        from . import forge_branch

        status, payload = forge_branch.find(
            subject, examples, skills=_pillars(state, subject))
        if status == "пара":
            count, names = payload
            asked = _note_demand(subject, state, phrase)
            memory.note(subject, "пара", examples, fingerprint,
                        truths=tuple(names))
            return _pair_text(subject, count, names, asked)
        if status == "ок":
            program = payload
    if program is None:
        memory.note(subject, "не нашлось", examples, fingerprint)
        return None
    if relearned:
        state.sandbox.unmake(subject)
        forget(state, subject)
        from . import synregistry  # опровергнутая запись синтеза тоже
        synregistry.forget(state, subject)
    from . import forge_lang  # форма программы: цепочка или развилка
    built = (forge_make.build_branch(subject, program, examples)
             if forge_lang.is_branch(program)
             else forge_make.build(subject, program, examples))
    made = state.sandbox.make(built, state)
    if made is None:
        return ("Я нашла программу для «{}» на общем языке, но мои "
                "проверки на ней не стали зелёными — не принимаю её "
                "в себя: способность с красными проверками была бы "
                "выдумкой о себе.".format(subject),
                "кузница: найденная программа не прошла проверки",
                "не уверен")
    memory.clear(subject)  # монтаж стирает молчание — предмет говорящий
    _module, green, _fresh = made
    remember(state, subject, program, examples)
    from . import embedskill  # слова способности кормят нейро-основа
    embedskill.hear_skill(state, subject, examples)
    # ЭТАП 430 (контур «язык растёт сам» — рана-3 замера): монтаж —
    # событие роста ЯЗЫКА (новая опора в луче поиска): живые молчания
    # прежнего отпечатка слепнут, выросший язык может их раскрыть.
    # grew возвращает их поиск (нашлась — монтаж честным текстом,
    # не нашлась — запись новым отпечатком); строки возврата
    # дописываются к ответу монтажа — человек видит работу контура.
    from . import forge_grow

    revisits = forge_grow.revisits(subject, state)
    grown_answers = forge_grow.grew(subject, examples, state)
    mount = _relearn_text(subject, program, examples, green) \
        if relearned else _mount_text(subject, program, examples, green)
    return _with_grown(mount, revisits, grown_answers)


def _with_grown(mount: Tuple[str, str, str], revisits,
                grown: List[Tuple[str, str, str]]
                ) -> Tuple[str, str, str]:
    """Ответ монтажа + строки возврата молчаний (этап 430).

    Монтаж — не только предмет способности, но и возврат выросшего
    языка к прежним молчаниям (grew): строка меры («вернулась к N
    прежним молчаниям») и строки каждого возврата дописываются к
    тексту ответа. Причины и уверенность — монтажа (возврат —
    работа того же контура, его линии несут свои «почему» в тексте).
    Пустой возврат — ответ монтажа побитово прежний.
    """
    if revisits is None and not grown:
        return mount
    lines = []
    if revisits is not None:
        lines.append("Язык моих опор вырос — я вернулась к {} прежним "
                     "молчаниям.".format(revisits))
    for text, _reason, _confidence in grown:
        lines.append(text)
    return (mount[0] + "\n" + "\n".join(lines), mount[1], mount[2])


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Шов «разбор синтеза не удался»: ответ / None.

    Фраза — не просьба с примерами кузницы (нет двоеточия с парами) —
    None, мышление идёт прежним порядком. Прежде такие батареи
    (числа, списки) умирали запасным ответом — замер пробы ДО кода.
    """
    parsed = parse(phrase)
    if parsed is None:
        return None
    subject, examples = parsed
    return try_subject(subject, examples, state, phrase)


# ---- реестр data/forge.json (память кузницы, та же валюта,
# что data/synthesis.json синтеза) ----

def _registry_path(sandbox):
    """Путь реестра кузницы: data/forge.json / None (ОЗУ-песочница)."""
    path = sandbox.registry_path()
    return None if path is None else path.parent / "forge.json"


def _read(path) -> dict:
    """Читает реестр словарём (пустой — если нет/битый)."""
    try:
        raw = files.read_text(path)
        data = json.loads(raw) if raw else {}
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _write(path, data: dict) -> None:
    """Пишет реестр целиком (тихая неудача — память, не механизм)."""
    try:
        files.write_text(path,
                         json.dumps(data, ensure_ascii=False, indent=1))
    except Exception:  # реестр — память, не механизм: тихо живём дальше
        pass


def remember(state: AppState, subject: str, steps, examples) -> None:
    """Сохраняет программу в реестр (переживает перезапуск).

    ЭТАП 428: развилка пишется своей формой (forge_branch.to_json —
    кортежи JSON не держит); плоская программа — прежними шагами."""
    path = _registry_path(state.sandbox)
    if path is None:
        return  # ОЗУ-песочница — способность жива встречей
    from .forge_branch import to_json

    data = _read(path)
    if is_branch(steps):
        data[subject] = {
            "branch": to_json(steps),
            "examples": [[given, expected] for given, expected in examples],
        }
    else:
        data[subject] = {
            "steps": [[name, list(consts)] for name, consts in steps],
            "examples": [[given, expected] for given, expected in examples],
        }
    _write(path, data)


def forget(state: AppState, subject: str) -> None:
    """Убирает запись способности из реестра (снятая программа
    не воскрешается перезапуском — правило этапа 160)."""
    path = _registry_path(state.sandbox)
    if path is None:
        return
    data = _read(path)
    if subject in data:
        del data[subject]
        _write(path, data)


def restore(sandbox) -> None:
    """Восстанавливает способности кузницы из реестра при старте.

    Зовётся песочницей состояния при первом скане (та же точка, что
    restore синтеза): чертёж пересобирается детерминированно (build),
    монтаж — тем же make без state (восстановление не событие роста).
    Битая запись пропускается честно; имена шагов обязаны жить
    в словаре языка (самодостаточность записи). ЭТАП 428: запись
    развилки ("branch") собирается build_branch-ом.
    """
    from . import forge_lang, forge_make

    path = _registry_path(sandbox)
    if path is None:
        return
    data = _read(path)
    for subject in sorted(data):
        entry = data[subject]
        try:
            examples = [(given, expected)
                        for given, expected in entry["examples"]]
            if len(examples) < MIN_EXAMPLES:
                continue
            if "branch" in entry:
                from .forge_branch import from_json

                branch = from_json(entry["branch"])
                if branch is None:
                    continue  # битая/устаревшая развилка — честно мимо
                sandbox.make(forge_make.build_branch(
                    subject, branch, examples))
                continue
            steps = tuple((name, tuple(consts))
                          for name, consts in entry["steps"])
            if not steps or any(name not in forge_lang.PRIMITIVES
                                for name, _consts in steps):
                continue  # язык менялся — честно мимо
            sandbox.make(forge_make.build(subject, steps, examples))
        except Exception:  # битая запись не роняет восстановление
            continue
