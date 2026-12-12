# -*- coding: utf-8 -*-
"""Кросс-модальный поиск по смыслу: «покажи похожее на это» (этап 153).

Шаг 3 столпа «Единое семантическое пространство» (docs/Критический
разбор.md, разрыв 2): до сих пор картинки, видео и звук жили каждый
в своём хранилище, а «похожесть» была метрикой пикселей — «кот»
на картинке и «кот» в тексте связывались только строковым ключом,
и «покажи похожее на кот3» отвечало классом самой картинки, не
показывая похожего вовсе. Этот модуль — первый поиск ПО СМЫСЛУ через
все модальности сразу: сущности опыта (картинки, видео, звуки)
находятся связями ассоциативного поля, выученными из всего опыта.
«Покажи похожее на море» находит и картинку класса «океан», и звук
«шум волн», если опыт связал их со «море» через общие слова («вода»,
«волны»): одна сущность во всех модальностях — механизм, а не
декларация.

Как ищется (кирпичиками, каждый честно маленький):

- обороты «покажи/найди похожее на X» узнаются по началу нормализо-
  ванной фразы; обороты живут в field.SEARCH_LEADS — один источник
  правды, по нему и поле узнаёт собственный вопрос и не учится ему
  (спрос о похожем — не опыт смысла, как у своих оборотов поля);
- субъект X — имя сущности (картинка/видео/звук, устные формы —
  общий кирпичик visionmind.spoken_forms) или просто слово; смысловые
  слова субъекта — слова имени + смысловой центр: класс картинки
  (из памяти), классы сцен видео (по похожести на названные картинки,
  те же пороги зрения — одна честность на всё зрение) или — С ЭТАПА
  225 — слово УШЕЙ о звуке: проекция громкостей в смысл (главная
  дорога) и мост слуха (запасное ухо), зеркало зрения этапов 223/204;
- кандидаты — сущности опыта: названные картинки (класс из памяти),
  видео и звуки — и, С ЭТАПА 204, НЕНАЗВАННЫЕ картинки: у них нет
  класса в памяти, но зрительный мост (этап 201) узнаёт класс
  ПО ПРИЗНАКАМ, и картинка входит в поиск словом моста (показ честно
  помечен «узнала глазами»); глаз не уверен — прежний честный
  предел: без смысла не показываем;
- похожесть по полю: прямая встреча слов субъекта со словами канди-
  дата (field.related) и общие ассоциаты (field.common — «кот»
  и «собака» встречались рядом со «животное»); счёт — сумма весов,
  порядок показа детерминирован (счёт по убыванию, дальше модальность
  опыта, дальше алфавит имён);
- исключения честные: сама сущность-субъект не «похожа на себя»;
  кандидат, чьи смысловые слова не дают ни одного нового слова
  против субъекта, — то же самое, а не похожее (звук «море» для
  спроса «похожее на море» — и есть море, не похожее на него).

Честность ответа (прецедент — поле, этап 150): ассоциация — не
знание; ответ помечен «вывод, не факт», уверенность «не уверен»,
источник назван точно («кросс-модальный поиск по смыслу»). Пустота
честна вдвойне: опыта восприятия нет — так и сказано с приглашением
положить файлы в папку опыта; опыт есть, а связей нет — названо,
что есть (классы, счёт видео и звуков), и путь научить: связи
вырастают сами, без всяких команд.

Модуль — ветвь мышления (прецедент — fieldmind.py): знает field
(обороты и мера связей), visionmind (устные формы, классы, ближайший
класс, пороги — общие кирпичи зрения), passage.plural, text и
AppState; ни про консоль, ни про хранение. Мышление зовёт ветвь
после выслушивания определений и ДО ветвей восприятия: «покажи
похожее на кот3» — точный спрос о похожем, а не вопрос о самой
картинке (порядок — комментарий в mind._single_answer). Вторая
грань модуля (этап 154): seen_by_meaning — ответ «что ты видел
про X» классами-ассоциатами поля, когда точного класса нет
(зовом visionmind._seen_reply — тот строит свою речь).
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from . import embedspace, field, text, visionmind
from . import crossshow  # тексты ответов — свой модуль (гигиена 225)
from .passage import plural
from .state import AppState

# Обороты вопроса — общие с полем (field.SEARCH_LEADS): один источник
# правды, чтобы наблюдение поля и разбор мышления не разошлись
# (прецедент — COMMON_LEADS у fieldmind).
SEARCH_LEADS = field.SEARCH_LEADS

# Сколько сущностей показывать в одном ответе: человек просит похожее,
# а не опись хранилищ — пять находок видны сразу (потолок поля
# field.TOP_LIMIT; здесь своя строка, чтобы текст ответа не зависел
# от внутренностей поля — изоляция ветвей).
SHOW_LIMIT = 5

# Сколько классов показывать в «что ты видел про X» по смыслу (этап
# 154): три класса видны сразу, больше — не значит полезнее.
MEANING_CLASSES = 3

# Сколько ассоциатов слова просматривать в поиске классов: глубже
# по списку связь тоньше шума (потолок назван числом, как SEARCH_CAP
# у поля).
MEANING_SCAN = 20

# Порядок модальностей опыта в показе: картинки раньше видео раньше
# звука — порядок просмотра мира (сначала предмет, потом его время,
# потом звук рядом); при равном счёте он даёт детерминизм.
_MODALITY_ORDER = ("картинка", "видео", "звук")


def is_question(phrase: str) -> bool:
    """Правда ли, что фраза — вопрос о похожем (для мышления).

    Мышление спрашивает перед делением составного вопроса: «покажи
    похожее на москва и париж» — цельный спрос о похожем на ОБА слова,
    «и» в нём — часть субъекта, а не разделитель (прецедент — вопрос
    поля, этап 106).
    """
    norm = text.normalize(phrase)
    return any(norm.startswith(lead) for lead in SEARCH_LEADS)


def _words(part: str) -> List[str]:
    """Смысловые слова фразы: нормализация без служебных слов поля."""
    return [word for word in text.normalize(part).split()
            if word not in field.FILLER]


def _name_words(name: str) -> List[str]:
    """Смысловые слова имени файла: слова корня без формы («кот3.ppm»
    -> «кот3»; суффикс формата — не смысл, шум)."""
    forms = visionmind.spoken_forms(name)
    return _words(forms[-1]) if forms else []


def _referenced(state: AppState, subject: str) -> Optional[Tuple[str, str]]:
    """Сущность, названная субъектом: (модальность, имя) / None.

    Точная устная форма имени (полная «кот3 ppm» или корень «кот3»,
    общий кирпичик зрения) — без догадок по корням слов субъекта:
    поиск по смыслу честно требует, чтобы назвали именно сущность.
    Порядок опроса хранилищ — порядок просмотра мира
    (_MODALITY_ORDER); первой встреченной сущности хватает (прецедент
    — предел совпадающих имён у зрения: выдумывать различие не
    будем).
    """
    norm = text.normalize(subject)
    storages = (("картинка", state.album.names()),
                ("видео", state.videolib.names()),
                ("звук", state.soundlib.names()))
    for kind, names in storages:
        for name in names:
            if norm in visionmind.spoken_forms(name):
                return kind, name
    return None


def _scene_words(state: AppState, name: str,
                 classes: Dict[str, List[str]]) -> List[str]:
    """Смысловые слова сцен видео: классы кадров-представителей.

    Этап 226 (ревизия 30): сцены видео говорят СМЫСЛОМ первыми —
    общий кирпичик embedvideo.recognised (проекция в смысл —
    главная дорога, мост — запасной глаз), как уши у звука с этапа
    225. Осадок прежней сырой метрики (STRONG_ALIKE + MIN_EXAMPLES —
    одна честность на всё зрение) остаётся запасной дорогой для
    сцен, которых обучаемые пространства не узнали. Возвращает
    слова без повторов.
    """
    from . import embedvideo
    words: List[str] = []
    for heard, _mark in embedvideo.recognised(state, name):
        for word in heard:
            if word not in words:
                words.append(word)
    if words:
        return words
    scenes = state.videolib.scenes(name)
    vectors = state.videolib.vectors(name)
    if scenes is None or vectors is None:
        return words
    for start in scenes:
        if start >= len(vectors):
            continue
        found = visionmind.nearest_vector(state, vectors[start], classes)
        if found is None:
            continue
        alike, kind, _member = found
        examples = len(classes.get(kind, []))
        if alike <= visionmind.STRONG_ALIKE \
                and examples >= visionmind.MIN_EXAMPLES:
            for word in _words(kind):
                if word not in words:
                    words.append(word)
    return words


def _entity_words(state: AppState, kind: str, name: str,
                  classes: Dict[str, List[str]]) -> List[str]:
    """Смысловые слова сущности: имя + смысловой центр (класс).

    Картинка — класс из памяти (назвали в разговоре); видео — классы
    сцен по похожести; звук — ЭТАП 225 (ревизия 29): громкости больше
    не немы — уши говорят ДВУМЯ этажами, как глаза: ПРОЕКЦИЯ
    (embedsound: громкости прямо в предсказание слов смысла —
    сильнейшая дорога) и МОСТ (embedecho: своя геометрия признаков
    слуха — запасное ухо). Ухо молчит — честно только имя: слух
    не выдумывает. Слова без повторов, порядок детерминирован.
    """
    words = list(_name_words(name))
    if kind == "картинка":
        cls = visionmind.image_class(state, name)
        source = _words(cls) if cls is not None else []
    elif kind == "видео":
        source = _scene_words(state, name, classes)
    else:
        source, _mark = _heard_words(state, name)
    for word in source:
        if word not in words:
            words.append(word)
    return words


def _heard_words(state: AppState, name: str) -> Tuple[List[str], str]:
    """Слова УШЕЙ о звуке: (слова, пометка показа) / ([], "").

    Этап 225 (ревизия 29 разбора — остаток этапа 224): проекция
    и мост слуха были построены, но ни один потребитель не читал
    их — ухо в поиске было немо, «покажи похожее» видело от звука
    только СЛОВА ИМЕНИ файла. Теперь громкости говорят двумя
    этажами (зеркало зрения этапов 223/204) — ОБЩИМ кирпичиком
    embedecho.recognised(state, name): проекция (главная дорога
    в смысл), мост (запасное ухо, порог HEARD_MIN). Пустые
    признаки (тишина) — честное молчание: тишина не опыт
    (то же правило, что у пустого кадра зрения).
    """
    from . import embedecho
    return embedecho.recognised(state, name)


def _line(kind: str, name: str, tail: str) -> str:
    """Показ сущности скобкой — делегат crossshow (тексты — там)."""
    return crossshow.line(kind, name, tail)


# Порог уверенности глаза: косинус признаков неназванной картинки
# со словом-классом моста (этап 204). Откалиброван живой пробой этапа
# 201 (свой класс 0.25–0.48, чужие до −0.5): ниже — глаз честно молчит,
# узнаванием не считается.
ALIKE_MIN = 0.2

# Порог уверенности уха (этап 225): косинус признаков звука со словом-
# классом моста слуха (embedecho). Тот же порядок, что у глаза
# (ALIKE_MIN): ниже — ухо честно молчит, узнаванием не считается;
# проекция (embedsound) главнее и порога не делит — у неё свой
# дифференциальный косинус SPACE_MIN.
HEARD_MIN = 0.2


def _candidates(state: AppState, classes: Dict[str, List[str]]
                ) -> List[Tuple[str, str, List[str], str]]:
    """Кандидаты поиска: (модальность, имя, слова, показ).

    Названные картинки (класс из памяти — общий кирпичик зрения),
    все видео (имя + классы сцен), все звуки (имя). Неназванные
    картинки — кандидаты С ЭТАПА 204 (закрыт честный остаток разрыва 2
    разбора): без класса в памяти у картинки нет слов, но есть
    ПРИЗНАКИ, и зрительный мост (embedvision, этап 201) узнаёт её
    класс по признакам — картинка получает слово и входит в поиск
    ПО СМЫСЛУ наравне с названными, честно помеченная «узнала
    глазами» (узнавание — вывод, не факт). Глаз не уверен (мало
    встреч класса или косинус ниже ALIKE_MIN) — прежнее молчание:
    без смысла не показываем.
    """
    items: List[Tuple[str, str, List[str], str]] = []
    for name in state.album.names():
        cls = visionmind.image_class(state, name)
        if cls is None:
            # Этап 223 (ревизия 27): неназванная картинка — сначала
            # глазами ПРОЕКЦИИ в смысл (embed.space: пиксели прямо
            # в предсказание слов, тот же счёт, что у речи). До этапа
            # единственной дорогой был мост (строка имени класса);
            # теперь у зрения два этажа — проекция (единое простран-
            # ство смысла) и мост (своя геометрия признаков, этап
            # 201), и каждая неназванная картинка честно пробует
            # обе: проекция сильнее (порог SPACE_MIN дифференциаль-
            # ного счёта), мост — запасной глаз с прежним порогом
            # ALIKE_MIN косинуса.
            feats = state.album.features(name)
            if feats is not None:
                guessed = embedspace.guess_word(state.embed, feats)
                if guessed is not None:
                    words = _words(guessed)
                    items.append(("картинка", name, words,
                                  _line("картинка", name,
                                        "{} — узнала в смысле".format(
                                            guessed))))
                    continue
            # Этап 204: глаз моста — запасной путь безымянной картинки.
            seen = (state.embed.vision.view(feats)
                    if feats is not None else [])
            if not seen or seen[0][1] < ALIKE_MIN:
                continue
            words = _words(seen[0][0])
            items.append(("картинка", name, words,
                          _line("картинка", name,
                                "{} — узнала глазами".format(seen[0][0]))))
            continue
        words = _entity_words(state, "картинка", name, classes)
        items.append(("картинка", name, words, _line("картинка", name, cls)))
    for name in state.videolib.names():
        words = _entity_words(state, "видео", name, classes)
        scenes = _scene_words(state, name, classes)
        # Этап 226 (ревизия 30): показ видео в поиске честно помечает
        # этаж узнавания сцен — смыслом (проекция) или глазами (мост),
        # зеркалом ушей у звука (этап 225); сцены молчат — прежний
        # хвост «сцены: …» сырой метрики либо имя, как раньше.
        from . import embedvideo
        heard = [row for row in embedvideo.recognised(state, name)
                 if row[0]]
        if heard:
            tail = "{} — {}".format(
                ", ".join(" ".join(row[0]) for row in heard), heard[0][1])
        elif scenes:
            tail = "сцены: {}".format(", ".join(scenes))
        else:
            tail = ""
        items.append(("видео", name, words, _line("видео", name, tail)))
    # Этап 225 (ревизия 29): звук в поиске больше не немой — уши
    # говорят громкостями ДВУМЯ этажами (проекция в смысл + мост
    # слуха, как у неназванных картинок этапов 223/204). Ухо молчит
    # (мало прослушиваний или тишина) — честно имя, как прежде.
    for name in state.soundlib.names():
        heard, mark = _heard_words(state, name)
        words = list(_name_words(name))
        for word in heard:
            if word not in words:
                words.append(word)
        tail = "{} — {}".format(heard[0], mark) if heard and mark else ""
        items.append(("звук", name, words, _line("звук", name, tail)))
    return items


def _times(count: int) -> str:
    """Число встреч рядом человеческим словом (как у поля)."""
    return "{} {}".format(
        count, plural(count, "встреча рядом", "встречи рядом", "встреч рядом"))


def _why(state: AppState, subject_words: List[str],
         entity_words: List[str]) -> Optional[Tuple[int, str, str]]:
    """Похожесть по полю: (счёт, строка для ответа, строка для причины)
    / None (связей нет).

    Прямая встреча слов и общие ассоциаты — оба честных вида похожести
    (как у «чем похожи X и Y»); общий ассоциат главнее в показе —
    он и называется словом, и число встреч честно посчитано.
    """
    shared = state.field.common(subject_words, entity_words)
    direct = state.field.related(subject_words, entity_words)
    if not shared and direct == 0:
        return None
    score = direct + sum(weight for _word, weight in shared)
    if shared:
        word, weight = shared[0]
        return (score, "общее «{}» ({})".format(word, _times(weight)),
                "общее «{}»".format(word))
    return (score, "слова встречались рядом ({})".format(_times(direct)),
            "прямая встреча слов")


def _experience_line(state: AppState, classes: Dict[str, List[str]]) -> str:
    """Карта опыта восприятия — делегат кирпичика текстов crossshow."""
    return crossshow._experience_line(state, classes)


def _no_experience_reply() -> Tuple[str, str, str]:
    """Совсем пустой опыт — делегат crossshow (тексты — там)."""
    return crossshow.no_experience_reply()


def _no_links_reply(subject_label: str, stem: str,
                    state: AppState,
                    classes: Dict[str, List[str]]) -> Tuple[str, str, str]:
    """Субъект без смысла — делегат crossshow (тексты — там)."""
    return crossshow.no_links_reply(subject_label, stem, state, classes)


def _not_found_reply(subject_label: str, state: AppState,
                     classes: Dict[str, List[str]]) -> Tuple[str, str, str]:
    """Похожего не нашлось — делегат crossshow (тексты — там)."""
    return crossshow.not_found_reply(subject_label, state, classes)


def seen_by_meaning(state: AppState, word: str,
                    known: Dict[str, List[str]]) -> Optional[Tuple[str, str, str]]:
    """Ответ «что ты видел про X» по смыслу: классы-ассоциаты поля.

    Перевод ветви «увиденного» на поле (этап 154, продолжение столпа
    после кросс-модального поиска): прямой класс точнее смысла —
    кирпичик зовётся visionmind._seen_reply только когда точного
    совпадения класса нет; классы-ассоциаты слова узнаются тем же
    visionmind.class_word_match (одно правило узнавания класса на всё
    зрение и смысл), ассоциаты — связями из всего опыта. Честность:
    пометка «вывод, не факт», уверенность «не уверен», причина
    начинается «изображения по смыслу» (no_answer — зона живёт до
    точного класса: назовите «имя это животное», и ответ станет
    точным). None — ассоциатов-классов нет: ветвь отвечает прежним
    честным «не видел» с известными классами.
    """
    state.field.sync(state.memory)
    found: List[Tuple[str, int, int]] = []
    for other, weight in state.field.associates(word)[:MEANING_SCAN]:
        kind = visionmind.class_word_match(other, known)
        if kind is None or kind in [row[0] for row in found]:
            continue
        found.append((kind, len(known[kind]), weight))
        if len(found) >= MEANING_CLASSES:
            break
    if not found:
        return None
    parts = ["{} — {} {}".format(kind, count,
                                 plural(count, "картинку", "картинки",
                                        "картинок"))
             for kind, count, _weight in found]
    weights = ", ".join("«{}» ({})".format(kind, _times(weight))
                        for kind, _count, weight in found)
    reply = ("Картинок с классом «{}» я не видел, но по смыслу "
             "близко видел: {} — ассоциации из моего опыта ({}), "
             "вывод, не факт.".format(word, ", ".join(parts), weights))
    return reply, "изображения по смыслу: классы-ассоциаты поля", \
        "не уверен"


def reply(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Ответ поиском по смыслу: (ответ, причина, уверенность) / None.

    Сначала синхронизирует поле с памятью фактов (лениво: обычный
    диалог факт-частью не платит, вопрос — платит один раз; прецедент
    fieldmind). Чужая фраза — None (ветвь молчит, мышление идёт
    дальше); субъект из одних служебных слов — тоже. Ничего похожего —
    честный пустой ответ с картой опыта; нашлось — сущности всех
    модальностей, каждая со своей причиной похожести.
    """
    norm = text.normalize(phrase)
    subject = None
    for lead in SEARCH_LEADS:
        if norm.startswith(lead):
            subject = norm[len(lead):].strip()
            break
    if not subject:
        return None
    # Субъект из одних служебных слов («на и на») — не спрос о похожем:
    # ветвь молчит, мышление идёт дальше (проверка до пустоты опыта —
    # честнее молчать, чем звать положить файлы в ответ на бессмыслицу).
    entity = _referenced(state, subject)
    if entity is None and not _words(subject):
        return None
    state.field.sync(state.memory)
    classes = visionmind.classes(state)
    if state.album.count() == 0 and state.videolib.count() == 0 \
            and state.soundlib.count() == 0:
        return _no_experience_reply()
    if entity is not None:
        kind, name = entity
        subject_words = _entity_words(state, kind, name, classes)
        stem = " ".join(_name_words(name))
        # Подпись — как сказал человек, сущность — в скобках: «похожее
        # на море» остаётся про «море», даже если морем назван и звук.
        if kind == "картинка":
            cls = visionmind.image_class(state, name)
            tail = ("картинка: {}".format(cls) if cls is not None
                    else "картинка без класса")
        elif kind == "видео":
            scenes = _scene_words(state, name, classes)
            tail = ("видео: сцены {}".format(", ".join(scenes))
                    if scenes else "видео")
        else:
            tail = "звук «{}»".format(name)
        label = "«{}» ({})".format(subject, tail)
        if not subject_words:
            return _no_links_reply(label, stem, state, classes)
    else:
        kind, name = None, None
        subject_words = _words(subject)
        if not subject_words:
            return None
        label = "«{}»".format(subject)
    found: List[Tuple[int, str, str, str, str]] = []
    for modality, item, words, shown in _candidates(state, classes):
        if (modality, item) == (kind, name):
            continue  # сама сущность не похожа на себя
        if not any(word not in subject_words for word in words):
            continue  # те же слова — то же самое, не похожее
        alike = _why(state, subject_words, words)
        if alike is None:
            continue
        score, detail, _reason = alike
        found.append((score, modality, item, detail, shown))
    if not found:
        return _not_found_reply(label, state, classes)
    found.sort(key=lambda one: (-one[0], _MODALITY_ORDER.index(one[1]),
                                one[2]))
    lines = ["{} — {}".format(one[4], one[3]) for one in found[:SHOW_LIMIT]]
    # Текст ответа — делегат crossshow (тексты — там, гигиена 225).
    return crossshow.found_reply(label, lines, found[0][3])
