"""Пути к данным программы: папка data и файлы в ней.

Нижний слой: модуль только вычисляет пути и ничего не читает и не пишет.
Папка data лежит рядом с пакетом agi (в корне программы) и в git не
попадает (см. .gitignore). Переменная окружения AGI_DATA перенаправляет
данные в другую папку — этим пользуются проверки (tools/selfcheck.py).
"""
from __future__ import annotations

import os
from pathlib import Path

# Корень программы — папка, в которой лежит пакет agi
# (на два уровня выше этого файла: agi/system/paths.py -> agi/system -> agi -> корень).
_ROOT = Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    """Папка данных: AGI_DATA, если задана, иначе <корень>/data."""
    custom = os.environ.get("AGI_DATA")
    if custom:
        return Path(custom)
    return _ROOT / "data"


def memory_path() -> Path:
    """Файл долговременной памяти: data/memory.json."""
    return data_dir() / "memory.json"


def lessons_path() -> Path:
    """Файл уроков пользователя: data/lessons.json (см. core/lessons.py)."""
    return data_dir() / "lessons.json"


def scripts_path() -> Path:
    """Файл правил пользователя: data/scripts.json (см. core/scripts.py)."""
    return data_dir() / "scripts.json"


def journal_path() -> Path:
    """Файл журнала сессии: data/journal.log (см. core/journal.py)."""
    return data_dir() / "journal.log"


def goals_path() -> Path:
    """Файл целей пользователя: data/goals.json (см. core/goals.py)."""
    return data_dir() / "goals.json"


def synonyms_path() -> Path:
    """Файл словаря синонимов: data/synonyms.json (см. core/synonyms.py)."""
    return data_dir() / "synonyms.json"


def gaps_path() -> Path:
    """Файл слепых зон: data/gaps.json (см. core/gaps.py, этап 11)."""
    return data_dir() / "gaps.json"


def meets_path() -> Path:
    """Файл истории встреч: data/meets.json (см. agi/core/meets.py, этап 28)."""
    return data_dir() / "meets.json"


def insights_path() -> Path:
    """Файл поднятых кандидатов: data/insights.json (см. agi/core/insights.py, этап 43)."""
    return data_dir() / "insights.json"


def counterexamples_path() -> Path:
    """Файл контрпримеров: data/counterexamples.json (см. agi/core/counterexamples.py, этап 50)."""
    return data_dir() / "counterexamples.json"


def markers_path() -> Path:
    """Файл выученных маркеров вопроса: data/markers.json (см. agi/core/markers.py, этап 66)."""
    return data_dir() / "markers.json"


def methodstats_path() -> Path:
    """Файл статистики методов: data/methodstats.json (см. agi/core/methodstats.py, этап 96)."""
    return data_dir() / "methodstats.json"


def slowmap_path() -> Path:
    """Файл карты медленных ветвей ответа: data/slowmap.json (см. agi/core/slowmap.py, этап 135)."""
    return data_dir() / "slowmap.json"


def loopmeter_path() -> Path:
    """Файл меры петли самоулучшения: data/loopmeter.json (этап 139, R20).

    Две секции: «цели» — epoch постановки открытых целей (возраст
    при закрытии), «обороты» — записи [метка встречи, вид, предмет,
    возраст_сек] живых петель (знание закрыло зоны, цель закрыта,
    способность написана и принята). Мера R20 — обороты на встречу
    и время «находка → правка» — переживает перезапуск (см.
    agi/core/loopmeter.py).
    """
    return data_dir() / "loopmeter.json"


def owngoals_path() -> Path:
    """Файл собственных целей: data/owngoals.json (см. agi/core/owngoals.py, этап 98)."""
    return data_dir() / "owngoals.json"


def linkgoals_path() -> Path:
    """Файл связь-целей: data/linkgoals.json (этап 175, шаг 5 столпа
    единого пространства смысла — «поле в целях»).

    Связь-цель — цель из разрыва структуры знания: пара понятий
    с общим словом-мостом и без связи между ними становится
    обязательством «связать X и Y»; замыкается прямым фактом или
    путём вывода (см. agi/core/linkgoals.py).
    """
    return data_dir() / "linkgoals.json"


def relations_path() -> Path:
    """Файл склада связей-глаголов: data/relations.json (этап 177).

    Связь-глагол («находится в», «ест») выучивается повтором
    структуры фраз: общий внутренний кусок двух услышанных фраз
    становится связью; фразы-кандидаты и выученные связи живут
    здесь (см. agi/core/relationlisten.py).
    """
    return data_dir() / "relations.json"


def bio_path() -> Path:
    """Файл летописи роста: data/bio.json (этап 108, ступень R15 — шаг 1).

    «метка встречи, вид научения, предмет» — события научения
    переживают перезапуск и отвечают на вопрос «чему ты научился»
    (автобиография без потолка выжимки; см. agi/core/bio.py).
    """
    return data_dir() / "bio.json"


def experience_dir() -> Path:
    """Папка опыта: data/опыт (этап 70, ступень R6 — «Любые файлы как опыт»).

    Файлы, положенные сюда пользователем без всякой команды, сами
    становятся опытом: при старте папка опрашивается, текстовые файлы
    читаются, знания извлекаются (см. agi/core/filefeed.py). Папка
    живёт в data — рядом с остальными данными программы, и переменная
    AGI_DATA накрывает её той же изоляцией (проверки мастерской).
    """
    return data_dir() / "опыт"


def experience_place() -> str:
    """Папка опыта для показа: короткий «data/опыт» или полный путь.

    Баннер называет человеку, куда класть файлы: путь относительно
    корня программы короток и постоянен («data/опыт»); если данные
    перенаправлены (AGI_DATA), честно показывается полный путь.
    """
    folder = experience_dir()
    try:
        return str(folder.relative_to(_ROOT))
    except ValueError:
        return str(folder)


def feed_path() -> Path:
    """Файл списка прочитанных файлов опыта: data/feed.json (этап 70).

    «имя файла -> [размер, время правки]»: прочитанный и не менявшийся
    файл не перечитывается (см. agi/core/feed.py).
    """
    return data_dir() / "feed.json"


def album_path() -> Path:
    """Файл альбома увиденных картинок: data/album.json (этап 74, R7).

    «имя картинки -> признаки»: картинка, посмотренная из папки
    опыта, запоминается признаками — следующая встреча узнаёт её
    по имени без перечитывания файла (см. agi/perception/album.py).
    """
    return data_dir() / "album.json"


def videolib_path() -> Path:
    """Файл видеотеки увиденных видео: data/video.json (этап 85, R8).

    «имя видео -> сцены и признаки кадров»: видео-папка кадров,
    посмотренная из папки опыта, запоминается сценами и признаками
    кадров — следующая встреча помнит видео по имени без перечитывания
    кадров (см. agi/perception/videolib.py).
    """
    return data_dir() / "video.json"


def soundlib_path() -> Path:
    """Файл аудиотеки услышанных звуков: data/sound.json (этап 87, R8).

    «имя звука -> громкости окон, отрезки, паузы»: WAV-файл,
    услышанный из папки опыта, запоминается отрезками громкости —
    следующая встреча помнит звук по имени без перечитывания семплов
    (см. agi/perception/soundlib.py).
    """
    return data_dir() / "sound.json"


def play_path() -> Path:
    """Файл игрового опыта: data/play.json (этап 101, R13).

    «улучшено» и «отвергнуто» — какие действия в каких состояниях
    мира вели к победе, а какие отвергнуты проигрышами; «партий»
    и «лучший» — честные числа серии. Игровой опыт переживает
    перезапуск: научение действовать не теряется между встречами
    (см. agi/worlds/player.py).
    """
    return data_dir() / "play.json"


def field_path() -> Path:
    """Файл ассоциативного поля: data/field.json (этап 150).

    Часть речи поля — «слово -> {слово: вес}»: связи слов, выученные
    совместной встречаемостью в живом диалоге, переживают перезапуск
    (см. agi/core/field.py). Часть фактов — производная памяти —
    в файле не живёт: пересобирается из data/memory.json при первом
    же вопросе к полю.
    """
    return data_dir() / "field.json"


def predict_path() -> Path:
    """Файл предсказателя опыта: data/predict.json (этап 170).

    Модель порядка речи «слово -> {следующее: вес}» и счётчики
    честной меры (реплик всего, прогнозов, попаданий): предсказатель
    учится на живых репликах и на журнале прошлых встреч, переживает
    перезапуск (см. agi/core/predict.py).
    """
    return data_dir() / "predict.json"


def selfpredict_path() -> Path:
    """Файл модели себя: data/selfpredict.json (этап 172).

    Модель порядка слов СОБСТВЕННЫХ ответов «слово -> {следующее: вес}»
    и счётчики честной меры (ответов всего, прогнозов, попаданий):
    модель себя учится на живых ответах и на журнале прошлых встреч,
    переживает перезапуск (см. agi/core/selfpredict.py).
    """
    return data_dir() / "selfpredict.json"


def branchpredict_path() -> Path:
    """Файл модели ветвей: data/branchpredict.json (этап 173).

    Модель вида собственных ответов «слово вопроса -> {вид ответа: вес}»
    и счётчики честной меры (ответов всего, прогнозов, попаданий):
    модель ветвей учится на живых ответах, переживает перезапуск
    (см. agi/core/branchpredict.py). Консолидации журнала нет: журнал
    хранит текст ответа, а не его причину — вид живёт только в живом
    обороте, модель переживает перезапуск своим файлом.
    """
    return data_dir() / "branchpredict.json"


def sensepredict_path() -> Path:
    """Файл предсказателя восприятия: data/sensepredict.json (этап 174).

    Модель порядка событий чувств «событие -> {следующее: вес}»
    и счётчики честной меры (событий всего, прогнозов, попаданий):
    события файлов опыта, кадров видео и отрезков звука — один поток
    единого опыта, переживает перезапуск (см. agi/core/sensepredict.py).
    Консолидации журнала нет: журнал хранит текст диалога, события
    чувств в нём не живут.
    """
    return data_dir() / "sensepredict.json"


def views_path() -> Path:
    """Файл мнений: data/views.json (этап 112, R16 — шаг 1).

    «предмет -> [сказанные оценки]» — мнения пользователя, услышанные
    из самого разговора («кофе вкусный»), живут отдельно от знания:
    оценка не факт и в память не попадает. Мнение переживает
    перезапуск (см. agi/core/opinion.py).
    """
    return data_dir() / "views.json"


def cantdo_path() -> Path:
    """Файл реестра не-умений: data/cantdo.json (этап 122, R18 — шаг 1).

    «предмет -> счётчик просьб» — способности, которых у системы нет
    («римские числа» в «считай римские числа»), и спрос на них из
    самого разговора: пробел умения копится, как слепые зоны копят
    пробел знания. Переживает перезапуск (см. agi/core/cantdo.py).
    """
    return data_dir() / "cantdo.json"


def bricks_dir() -> Path:
    """Папка кирпичиков: data/кирпичики (этап 123, R18 — шаг 2).

    Песочница новичка: способность, которой у системы не было
    («римские числа»), пишется самой системой в модуль-файл этой
    папки, проверяется таблицей мастерской и — только зелёная —
    принимается в мышление (см. agi/core/sandbox.py и blueprints.py).
    Файлы переживают перезапуск: способность не теряется между
    встречами; папка живёт в data — переменная AGI_DATA накрывает
    её той же изоляцией, что и все данные (проверки мастерской).
    """
    return data_dir() / "кирпичики"


def code_map_path() -> Path:
    """Файл карты кода: docs/CODE_MAP.md (этап 118, R17 — шаг 1).

    Карта кода — знание самой системы о собственном устройстве:
    карточки «модуль — кирпичик — вход/выход/функция». До этапа
    карта была документацией для человека; теперь она читается
    ПРОГРАММОЙ как данные — вопросы о собственной структуре
    («как ты ищешь факты») отвечаются по ней с источником «мой
    код» (см. agi/core/codemind.py). Путь — не в data/: карта
    живёт в репозитории рядом с кодом и обновляется тем же шагом,
    что и код (правило методики: изменил функцию — обнови её строку
    здесь в том же шаге).

    С этапа 141 файл большой карты лежит в частях (docs/части/
    CODE_MAP_N.md, потолок 500 строк методики), а этот путь —
    историческое имя для совместимости: карта собирается из частей
    (paths.code_map_parts), прямой файл читается только как запас.
    """
    return _ROOT / "docs" / "CODE_MAP.md"


def code_map_parts() -> list:
    """Части карты кода: docs/части/CODE_MAP_N.md (этап 141).

    Карта выросла за потолок 500 строк и разбита на части по
    карточкам модулей; программе карта нужна целиком — части
    перечисляются по номеру и склеиваются в agi/core/codemap.py
    (map_text). Папка есть — список файлов по номерам; нет папки
    или файлов — пустой список (вызывающий читает прямой файл).
    """
    folder = _ROOT / "docs" / "части"
    if not folder.is_dir():
        return []
    numbered = []
    for item in folder.glob("CODE_MAP_*.md"):
        digits = item.stem.rsplit("_", 1)[-1]
        if digits.isdigit():
            numbered.append((int(digits), item))
    numbered.sort()
    return [path for _, path in numbered]
