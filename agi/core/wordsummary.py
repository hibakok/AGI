"""Сводка о слове: всё знание Агни о слове разом (этап 15).

Кирпичик docs/ROADMAP.md, этап 15 (метазнание о слове). Слово — центр
организации знания Агни: факты ищутся по словам (core/facts.py), слепые
зоны фильтруются по словам (Gaps.with_words), похожие зоны собираются
по общему слову (core/gapgroups.py). Сводка собирает всё знание о слове
в один ответ: пользователь спрашивает «что ты знаешь про кофе» и видит
карту знания целиком, а не собирает её по разным командам. Это мост от
памяти к самоосознанию: Агни видит своё знание целиком.

Вопрос-сводка узнаётся по оборотам «что ты знаешь про/о …» (SUMMARY_
PREFIXES). Словом считается всё, что стоит после оборота: обычно одно
слово, но и «главный город» работает (пара синонимов — тоже знание
о слове). Обороты те же, что у вопросных оборотов факта (facts.
QUESTION_PREFIXES): раньше «что ты знаешь про кофе» отвечало одним
фактом, теперь — картой, в которую факт входит как часть, поэтому
мышление проверяет сводку раньше поиска факта (core/mind.py,
_single_answer; позже уроков и правил — наученное пользователем главнее).

Разделы сводки (каждый — маленький кирпичик строк без заголовка;
заголовки добавляет summary — единообразно для всех разделов):
- факты: прямой факт о слове (или факт через словарь синонимов — тем же
  кирпичиком facts.fact_lookup, что отвечает на «что такое»), с
  продолжением по цепочке вниз и ссылками вверх (facts.fact_reply);
- синонимы: пары словаря пользователя, где слово — одна из сторон;
- правила: правила пользователя, в условии которых есть все слова
  запроса (тот же смысл, что у фильтра зон Gaps.with_words);
- уроки: выученные фразы, в которых есть все слова запроса («утро»
  увидит урок «доброе утро» — уроки тоже знание о слове);
- опыт восприятия (этап 90, R8 — шаг 5б): одна карта знания
  о предмете — картинки класса (visionmind.about), видео и звук
  с именем-словом (cinemind/soundmind.about — устные формы имён);
- упоминания: без прямого факта — где слово встречается в чужих
  значениях (chain.referenced_by), не больше REVERSE_SHOWN;
- слепые зоны: фразы без ответа со словом (Gaps.with_words — тот же
  отбор, что у фильтра «чему научиться <слово>», этап 14) с подсказкой
  фильтра.

Без знания (нет фактов, синонимов, правил, уроков и упоминаний) — честное
«не знаю про это слово» и подсказка «запомни»: сводка не выдумывает
знание, которого нет. Слепые зоны при этом честно показываются: это
не знание, а карта пробелов.

Уверенность (этап 15): прямой факт — «уверен» (факт — сильнейшее знание
о слове), косвенное знание (синонимы, правила, упоминания) — «скорее
уверен», только зоны или ничего — «не уверен».

Формы слов (этап 47, уровень 7 «Глобальных планов»): слово спросили
в другой форме — «что ты знаешь про столицу» — и точного факта нет,
раздел фактов честно пробует формы (те же кирпичики и тот же порядок,
что у мышления: form_lookup — одно слово, этап 36; form_phrase_lookup —
несколько, этап 42; synonym_form_lookup — словарь синонимов по корню,
этап 39): прямой корень честнее словарного, два кандидата — честно
не угадывать. Найденное честно помечается «похоже на форму слова»
и не поднимает уверенность выше «скорее уверен» (догадка о слове,
а не точное знание).

Модуль маленький и самостоятельный (прецедент — core/facts.py): знает
только про состояние (AppState) и текст, ни про консоль, ни про
хранение. Мышление зовёт его ветвью ответа между правилами и фактами.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from . import chain, cinemind, embedprofile, embedspeak, facts, fieldmind, fieldprofile, relatenegate, relquestion, routekind, soundmind, text, visionmind
from .state import AppState

# Обороты вопроса-сводки: «что ты знаешь про кофе» -> слово «кофе».
# Они же перечислены в facts.QUESTION_PREFIXES (обычный поиск факта их
# отбрасывает), но сводка отвечает богаче: не одним фактом, а всей
# картой знания о слове.
SUMMARY_PREFIXES = (
    "что ты знаешь про",
    "что ты знаешь о",
)


def summary_word(phrase: str) -> Optional[str]:
    """Слово из вопроса-сводки: «что ты знаешь про кофе» -> «кофе».

    None — фраза не вопрос-сводка (нет оборота или после него пусто).
    Словом считается всё после оборота: одно слово или несколько
    («что ты знаешь про главный город» -> «главный город»).
    """
    normalized = text.normalize(phrase)
    for prefix in SUMMARY_PREFIXES:
        if normalized.startswith(prefix + " "):
            word = normalized[len(prefix) + 1:].strip()
            return word or None
    return None


def _fact_lines(word: str, state: AppState) -> List[str]:
    """Строки раздела фактов: прямой факт о слове (или через синоним).

    Тот же кирпичик, что отвечает на «что такое» (facts.fact_lookup +
    facts.fact_reply): прямой факт с продолжением по цепочке вниз,
    ссылками вверх и честной пометкой, если слово привело к факту через
    словарь синонимов («„чай“ — синоним „напиток“ по вашему словарю»).
    Этап 61: сводка спрашивает о самом слове — спорные факты (несколько
    разных ответов о слове) честно показываются спором, а не молчаливым
    первым по алфавиту (subject_question=True). Пусто — факта о слове
    нет (ни прямо, ни через синонимы).
    """
    found = facts.fact_lookup(word, state)
    if found is None:
        return []
    key, value, via = found
    reply, _, _ = facts.fact_reply(key, value, state, via,
                                   subject_question=True)
    return ["— " + line for line in reply.splitlines()]


def _relation_lines(word: str, state: AppState) -> List[str]:
    """Строки фактов-связей субъекта: «— париж — находится в — франции».

    Этап 177 (связи-глаголы): записи «X R Y» — такое же знание о слове,
    как факты и тройки «это», и сводка без них молчит о том, что
    знает (живая проба этапа: «что ты знаешь про париж» при факте
    «париж находится в франции» отвечала «ничего не знаю»). Кирпичик
    relationlisten.subject_facts — один источник строк; пометка
    «из разговора» — источник знания, тот же тон, что у фактов.
    Этап 252 (ревизия 52): отрицательные факты-связи («пингвин
    не ест рыбу») — тоже знание о слове, только полярностью «не»:
    relatenegate.facts_of — второй источник строк; без него сводка
    молчала бы о самом главном, что знает о пингвине.
    """
    found = relquestion.subject_facts(word, state)
    lines = ["— «{}» — {} — «{}» (из разговора)."
             .format(word, " ".join(relation), value)
             for relation, value in found]
    denied = relatenegate.facts_of(word, state)
    lines += ["— «{}» — НЕ {} — «{}» (из разговора)."
              .format(word, " ".join(relation), value)
              for relation, value in denied]
    return lines


def _form_fact_lines(word: str, state: AppState) -> List[str]:
    """Строки фактов по форме слова: «столице» -> факт «столица» (этап 47).

    Слово спросили в другой форме, и точного факта нет — те же кирпичики
    форм, что у мышления, и в том же порядке: form_lookup (одно слово,
    этап 36), form_phrase_lookup (несколько, этап 42), synonym_form_
    lookup (словарь синонимов по корню, этап 39) — прямой корень честнее
    словарного. Каждый ответ честно помечен «похоже на форму слова»
    (кирпичики *_reply сами это делают) и не поднимает уверенность
    выше «скорее уверен». Два кандидата — честно пусто: не угадывать,
    кто из них «тот самый» (правило кирпичиков форм).
    """
    by_form = facts.form_lookup(word, state)
    if by_form is not None:
        key, value, form = by_form
        reply, _, _ = facts.form_reply(key, value, form, state)
        return ["— " + line for line in reply.splitlines()]
    by_forms = facts.form_phrase_lookup(word, state)
    if by_forms is not None:
        key, value, form, forms = by_forms
        reply, _, _ = facts.form_phrase_reply(key, value, form, forms, state)
        return ["— " + line for line in reply.splitlines()]
    by_synonym = facts.synonym_form_lookup(word, state)
    if by_synonym is not None:
        key, value, form, pair = by_synonym
        reply, _, _ = facts.synonym_form_reply(key, value, form, pair, state)
        return ["— " + line for line in reply.splitlines()]
    return []


def _synonym_lines(word: str, state: AppState) -> List[str]:
    """Строки раздела синонимов (без заголовка): пары со словом.

    Сторона обязана совпасть целиком: «кофе» найдёт пару «кофе =
    кофейный напиток», а слово «кофейный» — нет (то же правило, что у
    ключей фактов). Порядок — алфавит словаря (Synonyms.items).
    Заголовок добавляет вызывающий — разделы идут и в полную карту,
    и в честное «не знаю» с зонами.
    """
    pairs = [pair for pair in state.synonyms.items() if word in pair]
    return ["— {} = {}".format(one, two) for one, two in pairs]


def _rule_lines(word: str, state: AppState) -> List[str]:
    """Строки раздела правил (без заголовка): условия со словом.

    Тот же смысл, что у фильтра зон (Gaps.with_words): правило про слово
    видно в сводке, если все слова запроса есть в его условии («кофе»
    увидит и правило «кофе», и «кофе бодрит»). Порядок — алфавит условий.
    Заголовок добавляет вызывающий (см. _synonym_lines).
    """
    words = set(word.split())
    rules = [item for item in state.scripts.items()
             if words <= set(item[0].split())]
    return ["— когда {} -> {}".format(condition, reply)
            for condition, reply in rules]


def _lesson_lines(word: str, state: AppState) -> List[str]:
    """Строки раздела уроков (без заголовка): выученные фразы со словом.

    Урок — знание, привязанное к фразе: в карту слова входит урок, в чьей
    фразе есть все слова запроса («утро» увидит урок «доброе утро» —
    вводка этапа 15 зовёт карту «всё знание о слове», и уроки —
    знание тоже). Порядок — алфавит фраз уроков; заголовок добавляет
    вызывающий (см. _synonym_lines).
    """
    words = set(word.split())
    found = [item for item in state.lessons.items()
             if words <= set(item[0].split())]
    return ["— {} -> {}".format(phrase, reply) for phrase, reply in found]


def _mention_lines(word: str, state: AppState) -> List[str]:
    """Строки раздела упоминаний (без заголовка): слово в чужих значениях.

    Кирпичик обратной стороны цепочек (chain.referenced_by): прямого
    факта о слове нет, но слово есть в значениях других фактов — это
    тоже знание о слове, честно показать его («столица = главный город»
    для слова «главный город»). Не больше REVERSE_SHOWN, остальные —
    строкой «…и ещё N» (как у ответа по обратной цепочке). Заголовок
    добавляет вызывающий (см. _synonym_lines).
    """
    found = chain.referenced_by(state.memory, word)
    lines = ["— {}".format(one) for one in found[:facts.REVERSE_SHOWN]]
    if len(found) > facts.REVERSE_SHOWN:
        lines.append("…и ещё {}.".format(len(found) - facts.REVERSE_SHOWN))
    return lines


def _zone_lines(word: str, state: AppState) -> List[str]:
    """Строки слепых зон со словом + подсказка фильтра (без заголовка).

    Отбор — тот же кирпичик, что у фильтра «чему научиться <слово>»
    (Gaps.with_words, этап 14): зона подходит, если в ней есть все
    слова запроса; порядок — от частых к редким. Счётчики вопросов
    остаются фильтру («чему научиться кофе» покажет их) — сводка
    честно подсказывает этот путь. Заголовок добавляет вызывающий:
    раздел идёт и в полную карту, и в честное «не знаю» с зонами.
    """
    zones = state.gaps.with_words(word.split())
    if not zones:
        return []
    lines = ["— {}".format(phrase) for phrase, _count in zones]
    lines.append("Подсказка: «чему научиться {}» покажет зоны со счётчиками."
                 .format(word))
    return lines


def _experience_lines(word: str, state: AppState) -> List[str]:
    """Строки раздела опыта восприятия (без заголовка) — этап 90, R8.

    Одна карта знания о предмете (сценарий R8: смешанный опыт): слово —
    не только факт из памяти, но и предмет опыта — картинки класса
    (visionmind.about — то же узнавание класса, что у «что ты видел
    про кот»), видео и звук с именем-словом (cinemind/soundmind.about —
    устные формы имён, как у вопросов о видео и звуке). Пусто — опыта
    о слове нет: выдумывать совпадение нельзя. Заголовок добавляет
    вызывающий (как у остальных разделов).
    """
    lines = []
    for one, source in ((visionmind.about(state, word), "из изображений"),
                        (cinemind.about(state, word), "из видео"),
                        (soundmind.about(state, word), "из звука")):
        if one is not None:
            lines.append("— {} ({}).".format(one, source))
    return lines


def _remember_hint(word: str) -> str:
    """Подсказка научить слову, которого нет (путь потока, этап 93)."""
    return "Просто скажите мне: «{} это значение» — и я буду знать.".format(word)


def _embed_profile_lines(word: str, state: AppState) -> List[str]:
    """Строки профиля по нейро-основе: соседи-векторы и знание о них (этап 180).

    Шаг 3 столпа «Обучаемая основа»: обучаемая модель смысла кормит
    сводку — соседи-векторы показываются своим рядом («похожи по смыслу»),
    сосед со знанием — и знание о нём (embedprofile.known_neighbours,
    тот же тон, что у профиля поля). Пометка «вывод, не факт» — догадка
    обобщением слабее знания; пусто — модель слова не знает, сводка
    честно молчит о векторах (прежний текст без изменений).
    """
    near = embedprofile.neighbours(state, word)
    if not near:
        return []
    lines = ["Похожи по смыслу (моя нейро-модель опыта): {} — вывод, "
             "не факт.".format(", ".join("«{}»".format(other)
                                          for other in near))]
    for other, value in embedprofile.known_neighbours(state, word):
        lines.append("Про похожего «{}» я знаю: {} = {}.".format(
            other, other, value))
    return lines


def _profile_lines(word: str, state: AppState) -> List[str]:
    """Строки профиля понятия: соседи по полю и знание о них (этап 151).

    Прямого знания о слове нет — но опыт уже мог связать его с другими
    словами: ассоциаты поля показываются с числом встреч рядом
    (кирпичик fieldprofile.neighbours — данные, текст здесь), сосед
    со знанием — и знание о нём: знание достаётся ПО СМЫСЛУ, без
    строкового совпадения (первый перевод ветви на поле, шаг 2 столпа
    «Единое семантическое пространство»). Пометка «вывод, не факт» —
    ассоциация не знание; пусто — поле слова не знает, сводка честно
    молчит о профилях (прежний текст без изменений).
    """
    near = fieldprofile.neighbours(state, word)
    if not near:
        return []
    lines = ["По совместной встречаемости это слово рядом встречалось "
             "со словами: {} — мои ассоциации, вывод, не факт.".format(
                 ", ".join("{} ({})".format(other, fieldmind._times(weight))
                           for other, weight in near))]
    for other, _weight, value in fieldprofile.known_neighbours(state, word):
        lines.append("Про соседа «{}» я знаю: {} = {}.".format(
            other, other, value))
    return lines


def summary(phrase: str, state: AppState) -> Optional[Tuple[str, str, str]]:
    """Сводка о слове: (текст, причина, уверенность) или None.

    None — фраза не вопрос-сводка (нет оборота «что ты знаешь про/о»
    или после него пусто): мышление продолжает обычный порядок ответа.

    Иначе — карта знания о слове. Есть знание (факт, синонимы, правила,
    уроки или упоминания) — полный список разделов со слепыми зонами
    в конце и подсказкой фильтра; точного факта нет, но слово — форма
    словарного (этап 47) — раздел фактов честно помечен «по форме слова».
    Знания нет — честное «не знаю» с подсказкой «запомни»; знания нет,
    но поле слово знает — к «не знаю» дописывается профиль понятия
    (этап 151, шаг 2 столпа): соседи по совместной встречаемости
    и знание о них, пометка «вывод, не факт» (знание по смыслу, без
    строковых совпадений — прежняя версия так не умела); зоны есть —
    список зон тем же текстом.

    Причина («почему») называет источники карты: «сводка о слове «кофе»
    (факты + связи + синонимы + правила + уроки + зоны)» — только присутствующие
    (факт по форме — «факты по форме слова»).
    Уверенность: прямой факт — «уверен», косвенное знание (включая факт
    по форме — догадка о слове) — «скорее
    уверен», без знания — «не уверен».
    """
    word = summary_word(phrase)
    if word is None:
        # ЭТАП 287 (форма без оборота, живая проба ДО кода — tools/
        # probe287_before.py, сцена Б): «расскажи о мурене» — суть
        # просьбы сводка, но оборота ветви нет — прежде отвечала
        # ветвь факта по форме слова. Теперь слово берёт МАРШРУТ
        # «ключ вопроса -> вид» (routekind.routed_word): обучаемая
        # связь ведёт к поглощённому виду по СМЫСЛУ просьбы —
        # все правила честности (слово просьбы, живой ключ, победа
        # вида, готовность двойника) молчанием, не выдумкой.
        word = routekind.routed_word(phrase, state)
    if word is None:
        return None
    fact = _fact_lines(word, state)
    # Связи-глаголы (этап 177): факты «X R Y» — такое же знание о слове;
    # раздел независим от фактов (у слова бывают и «это»-тройка,
    # и связи — «париж это столица франции» + «париж находится
    # в франции»).
    relation = _relation_lines(word, state)
    # Формы слов (этап 47): точного факта нет — раздел фактов честно
    # пробует формы («столице» найдёт факт «столица»); точный факт
    # главнее — формы спрашиваются только без него.
    by_form = [] if fact else _form_fact_lines(word, state)
    synonym = _synonym_lines(word, state)
    rule = _rule_lines(word, state)
    lesson = _lesson_lines(word, state)
    # Опыт восприятия (этап 90, R8 — шаг 5б): одна карта знания
    # о предмете — картинки класса, видео и звук с именем-словом;
    # опыт тоже знание, пустая карта при опыте не пуста.
    experience = _experience_lines(word, state)
    # Упоминания дублируют то, что fact_reply уже дописал для прямого
    # факта («На «X» ссылаются»): раздел нужен только без факта —
    # точного или по форме (ответ формы строится на том же fact_reply).
    mention = [] if (fact or by_form) else _mention_lines(word, state)
    zone = _zone_lines(word, state)
    reason = "сводка о слове «{}»".format(word)
    if not (fact or relation or by_form or synonym or rule or lesson
            or experience or mention):
        # Профиль понятия (этап 151, шаг 2 столпа): прямого знания нет —
        # у слова всё равно есть смысл из опыта: соседи по полю и знание
        # о них честно дописываются к «не знаю» (пометка «вывод, не факт»,
        # уверенность прежняя «не уверен» — ассоциация не знание). Поля
        # нет — текст прежний до буквы (регрессий старых сценариев нет).
        # Этап 180 (шаг 3 столпа «Обучаемая основа»): тот же «не знаю»
        # дописывается и профилем НЕЙРО-ОСНОВЫ — соседи-векторы и знание
        # о них (похожесть контекстов, а не только прямые встречи);
        # источники названы оба — человек видит, откуда догадка.
        profile = _profile_lines(word, state)
        vectors = _embed_profile_lines(word, state)
        # Этап 192 (шаг 6 столпа «Порождение»): «не знаю» о слове
        # достраивается догадкой продолжения — та же пара кирпичиков,
        # что у знакомых слов (этап 191): seed фразы сводки — само
        # слово вопроса, догадка продолжает мысль о нём из опыта;
        # материала нет — строки догадки нет (текст прежний до буквы).
        # Этап 246 (столп «Ученик мышления»): вид ветви передаётся
        # порождению — остывший вид (outcome.cooled) достройками
        # умолкает на любой фразе.
        guessed = embedspeak.guess(phrase, state, kind="сводка")
        if guessed is not None:
            # Этап 200 (шаг 3б): хвост догадки сводки оставляет ожидание
            # сверки — старое знание (профили поля и векторов) прилагается:
            # свёрка считает только свежие слова нового ответа.
            state.guess.note(phrase, guessed,
                             "\n".join(profile + vectors))
        if not zone:
            lines = ["Про «{}» я пока ничего не знаю.".format(word)]
            lines += profile
            lines += vectors
            if guessed is not None:
                lines.append(embedspeak.line(guessed))
            lines.append(_remember_hint(word))
            if not profile and not vectors:
                return "\n".join(lines), reason + " — знания нет", "не уверен"
            notes = []
            if profile:
                notes.append("ассоциации поля")
            if vectors:
                notes.append("соседи нейро-основы")
            return "\n".join(lines), \
                reason + " ({})".format(" + ".join(notes)), "не уверен"
        if not profile and not vectors:
            lines = ["Про «{}» я пока ничего не знаю — есть только слепые зоны "
                     "со словом:".format(word)]
            lines += zone
            if guessed is not None:
                lines.append(embedspeak.line(guessed))
            lines.append(_remember_hint(word))
            return "\n".join(lines), reason + " (зоны)", "не уверен"
        lines = ["Про «{}» я пока ничего не знаю.".format(word)]
        lines += profile
        lines += vectors
        if guessed is not None:
            lines.append(embedspeak.line(guessed))
        lines.append("Слепые зоны со словом «{}»:".format(word))
        lines += zone
        lines.append(_remember_hint(word))
        notes = []
        if profile:
            notes.append("ассоциации поля")
        if vectors:
            notes.append("соседи нейро-основы")
        return "\n".join(lines), \
            reason + " (зоны + {})".format(" + ".join(notes)), "не уверен"
    sources = [name for name, lines in (
        ("факты", fact), ("связи", relation),
        ("факты по форме слова", by_form),
        ("синонимы", synonym), ("правила", rule),
        ("уроки", lesson), ("опыт восприятия", experience),
        ("упоминания", mention), ("зоны", zone)) if lines]
    lines = ["Всё, что я знаю про «{}»:".format(word)]
    if fact:
        lines.append("Факты:")
        lines += fact
    elif by_form:
        lines.append("Факты (по форме слова):")
        lines += by_form
    if relation:
        lines.append("Связи:")
        lines += relation
    if synonym:
        lines.append("Синонимы:")
        lines += synonym
    if rule:
        lines.append("Правила:")
        lines += rule
    if lesson:
        lines.append("Уроки:")
        lines += lesson
    if experience:
        lines.append("Опыт восприятия:")
        lines += experience
    if mention:
        lines.append("Слово встречается в значениях:")
        lines += mention
    if zone:
        lines.append("Слепые зоны со словом (чему мне ещё научиться):")
        lines += zone
    confidence = "уверен" if fact else "скорее уверен"
    return "\n".join(lines), reason + " ({})".format(" + ".join(sources)), confidence
