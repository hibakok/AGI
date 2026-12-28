# -*- coding: utf-8 -*-
"""Песочница новичка: сама пишу кирпичик, сама проверяю, сама принимаю (этап 123, R18 — шаг 2).

Ступень R18 «Программирование: новые способности» (docs/Лестница
AGI.md, этаж 6 «Собственный код» — столп миссии: программирование —
ключ к всемогуществу, требование 9 цели). До этого этапа просьба
способности честно отвечала «не умею» и копила спрос (этап 122,
реестр не-умений). Теперь петля ЗАМЫКАЕТСЯ: спрос и вопрос рождают
кирпичик — система пишет НАСТОЯЩИЙ модуль по чертежу
(agi/core/blueprints.py), прогоняет на живом коде таблицу проверок
мастерской и только зелёным открывает дорогу в мышление. Рабочий
код (agi/) при этом не меняется: кирпичики живут в песочнице —
папке data/кирпичики, отдельно от программы.

Как проходит петля (все шаги — сама, без человека):

1. ПРОБЕЛ: просьба «считай римские числа» (спрос реестра) или вопрос
   «сколько будет XIV + VI» — способности нет;
2. ПИШУ: генератор собирает код по чертежу и пишет файл кирпичика
   (в ОЗУ-режиме проверок — исполняет код без файла);
3. ПРОВЕРЯЮ: таблица проверок чертежа прогоняется на живом модуле —
   каждая строка «функция, аргументы, ожидание»;
4. ПРИНИМАЮ: все зелёные — кирпичик монтируется в мышление, событие
   пишется в летопись роста («мой кирпичик»), не-умение снимается
   из реестра (resolve — реестр честен только про то, чего
   действительно нет); есть красная — кирпичик НЕ принимается,
   и ответ честно отказывается им пользоваться.

Правила честности песочницы:

- уверенность «уверен» — только при всех зелёных проверках, и их
  живое число называется в источнике: «мой новый кирпичик «римские
  числа», проверен 45 проверками»;
- монтируются только СВОИ файлы: первая строка кирпичика несёт
  маркер (blueprints.MARK) — случайный .py в папке кирпичиков
  не исполняется вовсе;
- проверки прогоняются заново при каждом запуске (лениво, в момент
  первого вопроса) — битый или испорченный файл не монтируется,
  а новая просьба переписывает его начисто (самовосстановление);
- файл переживает перезапуск, но монтаж ленивый: старт программы
  не тяжелеет ни на миг (скан папки — в момент первого вопроса);
- тема без чертежа («считай фрустум») песочницу не касается —
  прежний честный путь этапа 122: «не умею» + спрос в реестре;
- наученное пользователем главнее: уроки, правила и факты отвечают
  раньше (порядок мышления), кирпичик — вычислитель, а не замена
  памяти.

Кирпичики модуля (по методике: вход, выход, функция):

- Sandbox(path) — реестр песочницы: path=None — только ОЗУ (так
  работают проверки), иначе — папка data/кирпичики;
- make(blueprint, state) — вся петля: (модуль, зелёные проверки,
  новинка) / None (проверки красные);
- reply(phrase, state) — ответ мышления: (текст, причина,
  уверенность) / None (фраза не про кирпичики);
- mounted_count / subjects — сколько и каких способностей принято
  (для «статуса»).

Модуль — ветвь мышления (как cantdo): знает фразу, состояние
и чертежи; ни про консоль, ни про хранение путей он не знает.
"""
from __future__ import annotations

import types
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from ..system import files
from ..system.files import PathLike
from . import blueprints, cantdo, requestform, sanstext, sandboxload

if TYPE_CHECKING:  # только для подсказок типов — цикла импортов нет
    from .blueprint import Blueprint
    from .state import AppState

# Что возвращает make: (модуль кирпичика, зелёные проверки, новинка).
# Новинка (fresh) — True, только если файл написан сейчас: событие
# летописи и снятие не-умения звучат один раз, не на каждом старте.
Crafted = Tuple[types.ModuleType, int, bool]

# Тексты ответов песочницы (источник с числом проверок, фраза глазами
# кирпичика, ответ по виду, пример-подсказка, честный отказ) — свой
# модуль (гигиена этапа 174, прецедент reflection.py этапа 173):
# sanstext.reason / phrase / answer / example / refused; тексты
# перенесены дословно, вызовы — sanstext.<имя>.


class Sandbox:
    """Песочница новичка: кирпичики, которые система написала сама."""

    def __init__(self, path: Optional[PathLike] = None,
                 registry: Optional[PathLike] = None,
                 state: Optional["AppState"] = None):
        """path=None — только ОЗУ (так работают проверки и «статус»):
        кирпичики исполняются без файлов и живут до конца запуска.
        Иначе — папка data/кирпичики: написанные файлы переживают
        перезапуск, монтаж ленивый (первый скан — в момент вопроса).
        registry — путь реестра синтезированных способностей
        (data/synthesis.json, этап 156): только песочница состояния
        получает его (чужие песочницы проверок изолированы от чужого
        опыта); None — восстановление синтеза не зовётся вовсе.
        state — своё AppState (этап 456, иммунная система): скан
        отдаёт его экрану поведения реестров (живой корм forge_feed);
        чужие песочницы проверок — без него, прежний уровень.
        """
        self._path = Path(path) if path is not None else None
        self._registry = Path(registry) if registry is not None else None
        self._state = state
        self._mounted: Dict[str, Tuple[types.ModuleType, int]] = {}
        self._scanned = False

    def make(self, blueprint: "Blueprint",
             state: Optional["AppState"] = None) -> Optional[Crafted]:
        """Вся петля: пишу, проверяю, принимаю. (модуль, зелёные,
        новинка) / None.

        Уже принято — возвращается сразу (новинка False). Файл есть
        и проверки зелёные — монтируется из файла без перезаписи
        (способность пережила перезапуск). Файла нет или проверки
        красные — код пишется по чертежу заново и проверяется:
        зелёные — принятие (летопись роста + снятие не-умения,
        если state передан), красные — честный None. Неудача записи
        и чужие ошибки не роняют программу: песочница молчит,
        мышление идёт дальше по порядку.
        """
        if blueprint.subject in self._mounted:
            module, green = self._mounted[blueprint.subject]
            return module, green, False
        made = self._from_file(blueprint)
        fresh = made is None
        if fresh:
            made = self._write_and_load(blueprint)
        if made is None:
            return None
        module, green = made
        self._mounted[blueprint.subject] = (module, green)
        if fresh and state is not None:
            # Принятие в себя — событие роста и честный реестр:
            # новинка пишется один раз, не-умение снимается (все
            # псевдонимы — просят одну и ту же способность).
            state.bio.note("мой кирпичик", "«{}» — написала кирпичик "
                           "сама (проверки зелёные: {} из {})".format(
                               blueprint.subject, green,
                               len(blueprint.checks)))
            # Этап 139 (ступень R20 — шаг 1: мера петли): замкнутый
            # оборот «спрос → кирпичик» пишется в журнал живых петель
            # (возраст — от первого известного спроса до принятия,
            # моими часами; все точки принятия — здесь и врождённые
            # чертежи, и чертежи из знания — countlearn зовёт этот
            # же кирпичик).
            state.loopmeter.spun_skill(blueprint.subject,
                                       blueprint.aliases)
            for alias in blueprint.aliases:
                state.cantdo.resolve(alias)
            # Этап 138 (петля R19 — третья правка): принятый кирпичик —
            # знание БЕЗ факта: фразы проб новой способности теперь
            # отвечаются, а версии памяти не растут. Слова предмета
            # и примера копятся в свежести до ближайшего закрытия зон —
            # зоны-пробы («сколько будет xiv + vi») закроются им, как
            # закрывал полный прогон.
            for word in "{} {}".format(
                    blueprint.subject, getattr(blueprint, "example", "")
                    or "").split():
                state.fresh.learn(word)
        return module, green, fresh

    def reply(self, phrase: str,
              state: "AppState") -> Optional[Tuple[str, str, str]]:
        """Ответ мышления: (текст, причина, уверенность) / None.

        None — фраза не про кирпичики (мышление идёт дальше: cantdo
        честно скажет «не умею» о темах без чертежей). Иначе три пути:
        1) вопрос-вычисление принятого кирпичика («сколько будет
        XIV + VI» — вычисляет с источником «мой новый кирпичик,
        проверен N проверками»; текстовые кирпичики этапа 127 узнают
        просьбу своего способа — «напиши заглавными мир»); 2) фраза,
        которую узнаёт несмонтированный чертёж, — петля проходит
        ЦЕЛИКОМ сейчас и отвечает только что принятым кирпичиком;
        3) просьба способности с чертежом («считай римские числа»)
        — петля проходит сейчас, ответ честно рассказывает, что
        способности не было и она написана самой.
        """
        self._ensure()
        # ЭТАП 313 («ПОВЕЛЕНИЕ МНОЖЕСТВЕННОГО ЧИСЛА»; проба ДО кода —
        # tools/probe313_before.py, сцена Г): число повеления — не
        # смысл просьбы; голова приводится к «ты»-форме ДОДЕРЖАТЕЛЯ
        # кирпичиков (все модули и чертежи узнают просьбу «ты»-формой,
        # не строя форму числа каждый сам). Чужая голова («сколько
        # будет 2+2», «напиши заглавными мир») — фраза сама собой:
        # пути 2–3 разбирают предмет сами (ask_subject уже приведён).
        phrase = requestform.single_head(phrase)
        # 1. Принятые кирпичики: фраза их предмета.
        for subject, (module, green) in list(self._mounted.items()):
            # ЭТАП 473: живые таблицы «знание»/«связь» — как synapply
            found = sanstext.phrase(module, phrase, state)
            if found is None:
                continue
            return (sanstext.answer(module, subject, green, found),
                    sanstext.reason(subject, green), "уверен")
        # 2. Проба чертежей: фраза, которую чертёж узнаёт сам.
        for blueprint in blueprints.ALL:
            if blueprint.subject in self._mounted:
                continue
            probe = self._probe(blueprint)
            if probe is None:
                continue
            found = sanstext.phrase(probe, phrase, state)
            if found is None:
                continue
            made = self.make(blueprint, state)
            if made is None:
                return sanstext.refused(blueprint)
            module, green, _fresh = made
            return ("Такой способности у меня не было — написала "
                    "кирпичик сама: «{}», проверки зелёные: {} из {}. "
                    "{}".format(blueprint.subject, green,
                                len(blueprint.checks),
                                sanstext.answer(module, blueprint.subject,
                                                green, found)),
                    sanstext.reason(blueprint.subject, green), "уверен")
        # 3. Просьба способности, у которой есть чертёж.
        subject = cantdo.ask_subject(phrase)
        blueprint = blueprints.find(subject) if subject else None
        if blueprint is None:
            return None
        made = self.make(blueprint, state)
        if made is None:
            return sanstext.refused(blueprint)
        module, green, fresh = made
        if fresh:
            text = ("Такой способности у меня не было — и я написала "
                    "её сама: кирпичик «{}», проверки зелёные: {} из {}. "
                    "Теперь спросите «{}» — вычислю своим кирпичиком."
                    .format(blueprint.subject, green,
                            len(blueprint.checks),
                            sanstext.example(blueprint)))
        else:
            text = ("«{}» — моя способность: кирпичик я написала сама, "
                    "проверки зелёные ({} из {}). Спросите «{}» — "
                    "вычислю.".format(blueprint.subject, green,
                                      len(blueprint.checks),
                                      sanstext.example(blueprint)))
        return text, sanstext.reason(blueprint.subject, green), "уверен"

    def unmake(self, subject: str) -> bool:
        """Снимает способность: размонтирует и удаляет файл. True / False.

        Этап 160 (переучивание синтеза): путь «назад» — смонтированный
        кирпичик снимается, файл в data/кирпичики удаляется, следующий
        make пишет заново. Неснятый предмет и врождённые чертежи —
        честный False (код системы — константа, не опыт); чужие ошибки
        удаления не роняют снятие.
        """
        self._ensure()
        if subject not in self._mounted:
            return False
        if blueprints.find(subject) is not None:
            return False  # врождённый чертёж — не снимается
        del self._mounted[subject]
        if self._path is not None:
            try:
                (self._path / (subject.replace(" ", "_") + ".py")).unlink(
                    missing_ok=True)
            except OSError:
                pass  # файл мог пропасть — снятие честно состоялось
        return True

    def mounted_count(self) -> int:
        """Сколько способностей принято (скан папки — лениво)."""
        self._ensure()
        return len(self._mounted)

    def subjects(self) -> List[str]:
        """Предметы принятых кирпичиков (в порядке принятия)."""
        self._ensure()
        return list(self._mounted)

    def mounted_module(self, subject: str) -> Optional[types.ModuleType]:
        """Модуль принятого кирпичика / None (этап 255 — монтаж ветвей).

        Публичный доступ к принятой способности: ветви мышления
        (mount.py) отвечают её модулем — теми же текстами sanstext,
        что ветвь «песочница» сегодня. None — предмет не принят
        (проверки красные или предмет чужой).
        """
        self._ensure()
        found = self._mounted.get(subject)
        return found[0] if found else None

    def checks_of(self, subject: str) -> int:
        """Число зелёных проверок принятого кирпичика (0 — не принят).

        Этап 255: источник ветви способности называет живое число
        проверок («мой новый кирпичик «X», проверен N проверками») —
        та же валюта честности, что у ветви «песочница».
        """
        self._ensure()
        found = self._mounted.get(subject)
        return found[1] if found else 0

    def registry_path(self):
        """Путь реестра синтезированных способностей / None (этап 156).

        Реестр есть только у песочницы состояния; ОЗУ-песочница
        (проверки, «статус») возвращает None — её способности живут
        встречей и чужой опыт не трогают.
        """
        return self._registry

    def program_of(self, subject: str) -> Optional[Tuple[str, ...]]:
        """Программа синтезированного кирпичика: базовые имена / None.

        Бутстрап синтеза (этап 158): способность, найденная поиском
        из примеров, становится КИРПИЧЕМ нового поиска — мышлению
        нужен её рецепт. Только синтезированные модули несут PROGRAM
        (кортеж имён врождённых кирпичей, build пишет программу
        развёрнутой); у врождённых чертежей программы нет — None.
        """
        self._ensure()
        mounted = self._mounted.get(subject)
        if mounted is None:
            return None
        program = getattr(mounted[0], "PROGRAM", None)
        return tuple(program) if program else None

    # Тексты ответов (_reason, _phrase, _answer, _example, _refused)
    # живут в sanstext.py — гигиена этапа 174 (прецедент reflection.py);
    # тексты перенесены дословно, класс зовёт их без self.

    def _write_and_load(self, blueprint: "Blueprint"
                        ) -> Optional[Tuple[types.ModuleType, int]]:
        """Пишет код по чертежу и грузит: (модуль, зелёные) / None."""
        source = blueprint.code
        if self._path is not None:
            path = self._path / blueprints.file_name(blueprint)
            if not files.write_text(path, source):
                return None
            module = sandboxload.import_from(path, blueprint.subject)
        else:
            module = self._execute(source, blueprint.subject)
        if module is None:
            return None
        green, _total = self._verify(module, blueprint)
        if green < len(blueprint.checks):
            return None
        return module, green

    def _from_file(self, blueprint: "Blueprint"
                   ) -> Optional[Tuple[types.ModuleType, int]]:
        """Монтирует из существующего файла: (модуль, зелёные) / None.

        Файла нет, битый, чужой (без маркера) или красные проверки —
        None (петля пойдёт писать заново). Так способность переживает
        перезапуск, а испорченный файл самовосстанавливается.
        """
        if self._path is None:
            return None
        path = self._path / blueprints.file_name(blueprint)
        if not path.exists() or not sandboxload.marked(path):
            return None
        module = sandboxload.import_from(path, blueprint.subject)
        if module is None:
            return None
        green, _total = self._verify(module, blueprint)
        if green < len(blueprint.checks):
            return None
        # ЭТАП 456 (иммунная система): файл мог быть ПОДМЕНЁН при
        # честной таблице чертежа (таблица живёт в чертеже, ask/render —
        # в файле): экран меряет ПОВЕДЕНИЕ файла (пары чертежа + золото
        # ядер + живой корм) — отвергнутый файл ниже самовосстановится
        # (make перепишет его начисто, как прежде).
        from . import immune

        if not immune.admit(blueprint, self._state):
            return None
        return module, green

    def _ensure(self) -> None:
        """Ленивый скан папки кирпичиков (один раз на запуск) + реестр синтеза.

        Каждый файл с маркером исполняется, предмет ищется в каталоге
        чертежей, проверки прогоняются заново (иммунная система).
        После скана — восстановление синтезированных способностей
        (restore_synthesized): папки может не быть, а реестр есть.
        """
        if self._scanned:
            return
        self._scanned = True
        if self._path is not None:
            folder = self._path
            try:
                names = sorted(one.name for one in folder.glob("*.py"))
            except OSError:
                names = []
            for name in names:
                path = folder / name
                if not sandboxload.marked(path):
                    continue
                module = sandboxload.import_from(path, name)
                subject = getattr(module, "SUBJECT", None) if module else None
                blueprint = blueprints.find(subject) if subject else None
                if blueprint is None or \
                        blueprint.subject in self._mounted:
                    continue
                green, _total = self._verify(module, blueprint)
                if green == len(blueprint.checks):
                    self._mounted[blueprint.subject] = (module, green)
        self.restore_synthesized()
        # ЭТАП 426 (кузница): реестр data/forge.json восстанавливается
        # той же точкой скана (лениво: forge знает песочницу только
        # аргументом — цикла импортов нет). ЭТАП 456 (иммунная
        # система): реестр идёт на экран поведения С СОСТОЯНИЕМ —
        # песочница состояния несёт живой корм (forge_feed), чужие
        # песочницы проверок получают прежний уровень (state=None).
        from . import forge

        forge.restore(self, state=self._state)
        # ЭТАП 436 (сеятель): выращенные примитивы (data/forge_vocab.json)
        # пересаживаются в живой язык ДО любых поисков — выросший язык
        # сразу ищет правды из примитивов прошлых смен (та же точка,
        # что forge.restore: язык растёт ДО первого поиска).
        from . import forge_vocab

        forge_vocab.restore(self)

    def restore_synthesized(self) -> None:
        """Монтирует синтезированные способности из реестра (этап 156).

        Реестр data/synthesis.json хранит программы, найденные поиском
        из примеров (synthesis.restore пересобирает чертёж и монтирует
        тем же make — без state: восстановление не событие роста).
        Зовётся ТОЛЬКО песочницей состояния (registry передан в
        конструкторе): чужие песочницы проверок изолированы от чужого
        реестра (находка отладки этапа 156: глобальный путь протекал
        в изолированные проверки).
        """
        from . import synthesis  # лениво: sandbox не знает о синтезе

        if self._registry is not None:
            synthesis.restore(self, self._registry)
        # ЭТАП 456 (иммунная система): синтезные записи проходят тот же
        # ЭКРАН ПОВЕДЕНИЯ (immune.screen), что и записи кузницы — рана
        # замера 456 едина для всех реестров: приём по СТРУКТУРЕ пускал
        # ложь; экран меряет ПОВЕДЕНИЕ на парах чертежа, золоте ядер
        # и живом корме. Состояние передано скану конструктором
        # (state=self._state): чужие песочницы проверок — прежний
        # уровень (state=None, корм не читается).
        if self._registry is not None:
            from . import synregistry

            synregistry.restore(self, self._registry, state=self._state)

    def _verify(self, module: types.ModuleType,
                blueprint: "Blueprint") -> Tuple[int, int]:
        """Прогоняет таблицу проверок на живом модуле: (зелёные, все)."""
        green = 0
        for name, args, expected in blueprint.checks:
            try:
                got = getattr(module, name)(*args)
            except Exception:  # ошибка кирпичика — красная проверка
                break
            if got == expected:
                green += 1
            else:
                break
        return green, len(blueprint.checks)

    def _probe(self, blueprint: "Blueprint") -> Optional[types.ModuleType]:
        """Пробный модуль чертежа (только разобрать фразу, без файла).

        Этап 137 (петля R19 — вторая правка по своим часам): кэш
        переехал В ЧЕРТЁЖ (blueprint.probe) — один compile на процесс.
        Часы нашли: код чертежа неизменен после рождения, а каждая
        новая встреча (новое состояние) и каждая проверка мастерской
        заново исполняли все чертежи — ветвь «команда» стала самым
        долгим местом ответа. Локальный кэш песочницы честно помогал
        одной встрече, но умирал вместе с ней; чертёж живёт один
        на процесс — теперь и проба одна на процесс. Тонкая обёртка
        оставлена для будущих нужд песочницы (проба с её контекстом).
        """
        return blueprint.probe()

    # Загрузка кирпичиков (исполнение, импорт, маркер) живёт в
    # sandboxload (гигиена этапа 158: потолок строк методики);
    # тонкая обёртка оставлена старым вызовам мастерской (этап 137
    # зовёт Sandbox._execute(box, код, имя) — прежняя сигнатура).
    def _execute(self, source: str,
                 name: str) -> Optional[types.ModuleType]:
        """Исполняет код в новый модуль (ОЗУ, без файла)."""
        return sandboxload.execute(source, name)


def reply(phrase: str, state: "AppState") -> Optional[Tuple[str, str, str]]:
    """Ответ новых способностей: (текст, причина, уверенность) / None.

    Тонкая обёртка над песочницей состояния — по прецеденту всех
    ветвей мышления (cantdo.reply, gameplay.reply): мышление зовёт
    одно имя, а данные живут в AppState (state.sandbox).
    """
    return state.sandbox.reply(phrase, state)
