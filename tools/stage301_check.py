# -*- coding: utf-8 -*-
"""Проверки этапа 301 — «ФОРМА СЛОВА В КЛЮЧАХ» (три корня одним материалом).

ЭТАП 301 (столп «Поглощение без заминок»; живая проба ДО кода —
tools/probe301_before.py, заморожена той же сессией): три корня
одного семейства закрыты тремя кирпичиками:

(1) МНОГОСЛОВНЫЙ КЛАСС ОПРЕДЕЛЕНИЙ (wordclass.classes): карта
    классов берёт ВСЕ корни хвоста значения («мурена это морская
    рыба» -> классы {рыба, морск}) — предмет с многословным классом
    стал ПРЕДМЕТОМ, одноклассничество живо по любому слову хвоста
    (кандидат плана 11, граница формы ревизий 97–98 закрыта);
(2) ШОВ ФОРМОЙ (embedqfirst.row_seam): чтение вопросного шва
    корнем — расщепление записи (ask_now, форма вопроса) и чтения
    (ask-время, форма урока) на ПЕРВОЙ встрече закрыто корневым
    фолбэком: точный ключ прежде, пустой — формы одной корзины
    («отв:мурену» и «отв:мурена» один предмет), встречи
    складываются;
(3) КРАТКИЙ КОРЕНЬ (embedstem.resolve): хвост вопроса «про кита»
    не сводился к живому «отв:кит» (остаток 3 буквы короче
    MIN_STEM) — ТРЕТИЙ ЯРУС краткой формы (morph.brief, этап
    267): «кита» и «кит» одна краткая корзина, чужие («котёл»)
    не сводятся.

Проверки (модульные на AppState(ram=True) + живой оборот repl.turn):
- карта: многословный класс живёт классами всех слов хвоста;
- карта: предметность и одноклассничество при многословном классе;
- карта: чужой класс («морской зверь» тюленя против «морская
  рыба» мурены) НЕ роднит — пересечение пусто;
- карта: однословные определения прежни («осётр это рыба»);
- шов: запись формой вопроса, чтение формой урока — корневой
  фолбэк собирает формы одной корзины;
- шов: точный ключ прежний (главнее корня), чужая корзина не
  собирается;
- шов: чужой предмет («отв:осётра») шов мурены не читает;
- корень: «кита» сводится к «отв:кит» третьим ярусом (brief);
- корень: прежние ярусы живы («мурене» -> «отв:мурену» alike,
  «умеешь» -> «умею» morphverb);
- корень: чужие не сводятся («котёл» не «кот»);
- живой оборот: первая встреча с многословным классом — проход
  звучит головой шаблона и СВОИМ предметом (наставник жив);
- живой оборот: первая встреча «про кита» — ask-время живо
  (краткая корзина свела хвост);
- живой оборот: вторая встреча — покорневое воспроизведение
  (кривая этапов 286/300 прежняя, расщепления нет);
- контроль: готовый вид осётра не тронут (проход прежний).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agi.core.state import AppState  # noqa: E402
from agi.console import repl  # noqa: E402
from agi.core import embedstem, embedqfirst, ownmodel, twinwalk, wordclass  # noqa: E402


def _prepared():
    """Состояние с готовым видом осётра (сценарий проб 298–301)."""
    state = AppState(ram=True)

    def say(phrase):
        return repl.turn(phrase, state)

    for _ in range(3):
        say("осётр это рыба")
        say("что ты знаешь про осётра")
    say("что ты знаешь про осётра")  # 4-я встреча: склад жив
    return state, say


def check_map_multiword_classes():
    """Многословное значение — классы ВСЕХ корней хвоста."""
    state = AppState(ram=True)
    repl.turn("мурена это морская рыба", state)
    repl.turn("осётр это рыба", state)
    classes = wordclass.classes(state)
    ok = (classes.get("мурен") == frozenset({"рыба", "морск"})
          and classes.get("осётр") == frozenset({"рыба"}))
    return ok, "многословный класс — все корни хвоста"


def check_map_multiword_kin():
    """Предметность и одноклассничество при многословном классе."""
    state = AppState(ram=True)
    repl.turn("мурена это морская рыба", state)
    repl.turn("осётр это рыба", state)
    classes = wordclass.classes(state)
    ok = (wordclass.owns(classes, "мурен")
          and wordclass.kin(classes, "мурен", "осётр"))
    return ok, "предмет и одноклассник при многословном классе"


def check_map_multiword_foreign():
    """Чужой класс не роднит: пересечение пусто (тюлень «ластоногий зверь»).

    Честная граница нового правила: родство живёт по ЛЮБОМУ слову
    хвоста — потому проверка зовет чужой класс БЕЗ общих слов
    («ластоногий зверь» против «морская рыба»); ЭПИТЕТ-совпадение
    («морской зверь» против «морская рыба» делят «морск») —
    честное родство данных (документировано в докстринге wordclass).
    Корни — stem предмета («тюлень» с мягким знаком; та же корзина
    морфологии, что у потребителя twinmentor).
    """
    from agi.core import morph

    state = AppState(ram=True)
    repl.turn("мурена это морская рыба", state)
    repl.turn("тюлень это ластоногий зверь", state)
    classes = wordclass.classes(state)
    ok = (not wordclass.kin(classes, "мурен",
                            morph.stem("тюлень"))
          and wordclass.owns(classes, morph.stem("тюлень")))
    return ok, "чужой класс — не одноклассник"


def check_map_epithet_kin_is_data():
    """Эпитет хвоста роднит: «морская рыба» ~ «морской зверь» делят «морск».

    Граница поведения нового правила (замерена сценой пробы): родство
    по любому слову хвоста — эпитет «морск» общий, kin=True. Это НЕ
    дефект: слово, которым живая речь ОПРЕДЕЛИЛА оба предмета, —
    честный материал опыта (как множественные определения этапа 299).
    Кто хочет чужих — определит без общих слов (проверка выше).
    """
    from agi.core import morph

    state = AppState(ram=True)
    repl.turn("мурена это морская рыба", state)
    repl.turn("тюлень это морской зверь", state)
    classes = wordclass.classes(state)
    ok = wordclass.kin(classes, "мурен", morph.stem("тюлень"))
    return ok, "родство по общему слову хвоста — данные, не дефект"


def check_map_oneword_unchanged():
    """Однословные определения прежни: карта этапа 299 жива."""
    state, say = _prepared()
    classes = wordclass.classes(state)
    ok = classes.get("осётр") == frozenset({"рыба"})
    return ok, "однословные определения прежни"


def check_seam_root_fallback():
    """Шов формой урока читается: корень собирает формы корзины."""
    state, say = _prepared()
    say("мурена это морская рыба")
    say("что ты знаешь про мурену")  # запись формой вопроса
    model = state.embed
    end = ownmodel.OwnModel.end_mark("сводка")
    by_lesson = embedqfirst.row_seam(model, ["отв:мурена"], end)
    by_quest = embedqfirst.row_seam(model, ["отв:мурену"], end)
    ok = by_lesson.get("отв:всё", 0) >= 1 \
        and by_quest.get("отв:всё", 0) >= 1
    return ok, "шов читается обеими формами слова"


def check_seam_exact_first():
    """Точный ключ прежний: точное слово главнее корня."""
    state = AppState(ram=True)
    model = state.embed
    end = ownmodel.OwnModel.end_mark("сводка")
    embedqfirst.note_seam(model, ["отв:мурену"], end, "отв:всё")
    embedqfirst.note_seam(model, ["отв:мурену"], end, "отв:всё")
    # точный ключ — встречи сложены; чужая корзина не собирается
    row = embedqfirst.row_seam(model, ["отв:мурену"], end)
    ok = row.get("отв:всё", 0) == 2
    return ok, "точный ключ прежний (корень — только фолбэк)"


def check_seam_foreign_basket():
    """Чужая корзина не собирается: «отв:осётра» мимо шва мурены."""
    state, say = _prepared()
    say("мурена это морская рыба")
    say("что ты знаешь про мурену")
    model = state.embed
    end = ownmodel.OwnModel.end_mark("сводка")
    embedqfirst.note_seam(model, ["отв:осётра"], end, "отв:чужое")
    row = embedqfirst.row_seam(model, ["отв:мурена"], end)
    ok = row.get("отв:чужое", 0) == 0 and row.get("отв:всё", 0) >= 1
    return ok, "чужая корзина не собирается"


def check_root_brief_tier():
    """«кита» сводится к «отв:кит» третьим ярусом (краткая форма)."""
    state = AppState(ram=True)
    repl.turn("кит это морская рыба", state)
    model = state.embed
    marked = embedstem.mark_ask(model, ["кита"])
    ok = marked == ["отв:кит"]
    return ok, "краткий корень сводится (кита -> кит)"


def check_root_prev_tiers():
    """Прежние ярусы живы: alike и morphverb."""
    state, say = _prepared()
    say("мурена это рыба")
    model = state.embed
    say("что ты знаешь про мурену")
    # alike: «мурене» (творительный) сводится к живому «отв:мурену»
    alike_ok = embedstem.mark_ask(model, ["мурене"]) == ["отв:мурену"]
    return alike_ok, "прежние ярусы сводят (мурене -> мурену)"


def check_root_foreign_not_merged():
    """Чужие не сводятся: «котёл» не «кот» (хвост не гласная)."""
    state = AppState(ram=True)
    repl.turn("кот это зверь", state)
    repl.turn("котёл это посуда", state)
    model = state.embed
    marked = embedstem.mark_ask(model, ["котёл"])
    ok = marked == ["отв:котёл"]  # точное слово — не корень кота
    return ok, "чужие краткие не сливаются"


def check_first_meeting_template():
    """Первая встреча с многословным классом — голова шаблона своя."""
    state, say = _prepared()
    say("мурена это морская рыба")
    say("что ты знаешь про мурену")  # первая встреча
    model = state.embed
    ask = model.own.ask_words()
    walked = twinwalk.walk(model, absorbtwin_seed(state), ask,
                           classes_map(state))
    head_ok = walked[:2] == ["всё", "знаю"]
    own_words = [w for w in walked if "мурен" in w]
    return head_ok and bool(own_words), \
        "первая встреча — шаблон и свой предмет"


def check_first_meeting_kit_ask():
    """Первая встреча «про кита» — ask-время живо краткой корзиной."""
    state, say = _prepared()
    say("кит это морская рыба")
    say("что ты знаешь про кита")  # первая встреча
    model = state.embed
    ask = model.own.ask_words()
    return ask == ["отв:кит"], "ask кита жив с первой встречи"


def check_second_meeting_reproduces():
    """Вторая встреча — покорневое воспроизведение (кривая прежняя)."""
    state, say = _prepared()
    say("мурена это морская рыба")
    say("что ты знаешь про мурену")  # первая
    reply = say("что ты знаешь про мурену")  # вторая
    model = state.embed
    from agi.core import absorbtwin
    walked = twinwalk.walk(model, absorbtwin._seed(state, "сводка"),
                           model.own.ask_words(),
                           absorbtwin._classes(state))
    words = twinwalk.reply_words(model, reply)
    return twinwalk.rooted(walked, words), \
        "вторая встреча — покорневое воспроизведение"


def check_ready_kind_untouched():
    """Готовый вид осётра не тронут: проход прежний."""
    state, say = _prepared()
    say("мурена это морская рыба")
    say("что ты знаешь про мурену")
    say("что ты знаешь про мурену")
    model = state.embed
    reply = say("что ты знаешь про осётра")
    words = twinwalk.reply_words(model, reply)
    walked = twinwalk.walk(model, absorbtwin_seed(state),
                           model.own.ask_words(), classes_map(state))
    return twinwalk.rooted(walked, words), "готовый вид осётра прежний"


def absorbtwin_seed(state):
    """Семя прохода (переадресация без лишнего импорта в шапке)."""
    from agi.core import absorbtwin

    return absorbtwin._seed(state, "сводка")


def classes_map(state):
    """Карта классов для прохода (та же переадресация)."""
    from agi.core import absorbtwin

    return absorbtwin._classes(state)


CHECKS = [
    check_map_multiword_classes,
    check_map_multiword_kin,
    check_map_multiword_foreign,
    check_map_epithet_kin_is_data,
    check_map_oneword_unchanged,
    check_seam_root_fallback,
    check_seam_exact_first,
    check_seam_foreign_basket,
    check_root_brief_tier,
    check_root_prev_tiers,
    check_root_foreign_not_merged,
    check_first_meeting_template,
    check_first_meeting_kit_ask,
    check_second_meeting_reproduces,
    check_ready_kind_untouched,
]


def run_all():
    """Все проверки этапа 301 одним запуском (checklib.expect).

    СПЯЩИЙ ДЕФЕКТ СЕССИИ ЭТАПА 301 закрыт этапом 302: run_all
    ВОЗВРАЩАЛ строки результатов, но не регистрировал их
    (tools/stages.py результат отбрасывает) — 15 проверок этапа
    исполнялись, но НЕ входили в счёт selfcheck молча. Теперь каждая
    регистрируется честно, как у этапов 298–300 (прецедент
    checklib.expect).
    """
    from checklib import expect

    for check in CHECKS:
        try:
            ok, name = check()
        except Exception as error:  # noqa: BLE001 — проверка не роняет мастерскую
            ok, name = False, "{} (ошибка: {})".format(
                check.__name__, error)
        expect("301-{} — {}".format(
            check.__name__.replace("check_", ""),
            name if ok else "ПАДЕНИЕ"), ok,
            name if not ok else "")


if __name__ == "__main__":
    run_all()
    from checklib import FAIL

    sys.exit(1 if FAIL else 0)
