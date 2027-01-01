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


def signwords_path() -> Path:
    """Файл выведенного словаря знаков: data/signwords.json (этап 341)."""
    return data_dir() / "signwords.json"


def letterwords_path() -> Path:
    """Файл выведенного словаря букв: data/letterwords.json (этап 343)."""
    return data_dir() / "letterwords.json"


def unitwords_path() -> Path:
    """Файл выведенного словаря единиц: data/unitwords.json (этап 349)."""
    return data_dir() / "unitwords.json"


def methodstats_path() -> Path:
    """Файл статистики методов: data/methodstats.json (см. agi/core/methodstats.py, этап 96)."""
    return data_dir() / "methodstats.json"


def slowmap_path() -> Path:
    """Файл карты медленных ветвей ответа: data/slowmap.json (см. agi/core/slowmap.py, этап 135)."""
    return data_dir() / "slowmap.json"


def loopmeter_path() -> Path:
    """Файл меры петли самоулучшения: data/loopmeter.json (этап 139, R20)."""
    return data_dir() / "loopmeter.json"


def owngoals_path() -> Path:
    """Файл собственных целей: data/owngoals.json (см. agi/core/owngoals.py, этап 98)."""
    return data_dir() / "owngoals.json"


def linkgoals_path() -> Path:
    """Файл связь-целей: data/linkgoals.json (этап 175, шаг 5 столпа."""
    return data_dir() / "linkgoals.json"


def pending_path() -> Path:
    """Файл подтверждений цепного вывода: data/pending.json (этап 178)."""
    return data_dir() / "pending.json"


def guess_path() -> Path:
    """Файл сверки догадок: data/guess.json (этап 193)."""
    return data_dir() / "guess.json"


def neurogen_path() -> Path:
    """Файл символьной нейро-модели: data/neurogen.json (этап 302)."""
    return data_dir() / "neurogen.json"


def outcome_path() -> Path:
    """Файл исходов догадки: data/outcome.json (этап 233)."""
    return data_dir() / "outcome.json"


def apprentice_path() -> Path:
    """Файл склада ученика: data/apprentice.json (этап 490; agi/core/apprenticestore.py)."""
    return data_dir() / "apprentice.json"


def brainvoice_path() -> Path:
    """Файл порога голоса мозга: data/brainvoice.json (этап 550; agi/core/brainvoice.py)."""
    return data_dir() / "brainvoice.json"


def absorb_path() -> Path:
    """Файл склада предсказуемости: data/absorb.json (этап 256)."""
    return data_dir() / "absorb.json"


def twin_path() -> Path:
    """Файл склада поглощаемости: data/twin.json (этап 275)."""
    return data_dir() / "twin.json"


def turns_path() -> Path:
    """Файл склада вопросных оборотов: data/turns.json (этап 245)."""
    return data_dir() / "turns.json"


def doings_path() -> Path:
    """Файл склада связок вопроса действия: data/doings.json (этап 360)."""
    return data_dir() / "doings.json"


def relations_path() -> Path:
    """Файл склада связей-глаголов: data/relations.json (этап 177)."""
    return data_dir() / "relations.json"


def bio_path() -> Path:
    """Файл летописи роста: data/bio.json (этап 108, ступень R15 — шаг 1)."""
    return data_dir() / "bio.json"


def experience_dir() -> Path:
    """Папка опыта: data/опыт (этап 70, ступень R6 — «Любые файлы как опыт»)."""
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
    """Файл списка прочитанных файлов опыта: data/feed.json (этап 70)."""
    return data_dir() / "feed.json"


def bookmarks_path() -> Path:
    """Файл закладок длинных абзацев: data/bookmarks.json (этап 206)."""
    return data_dir() / "bookmarks.json"


def album_path() -> Path:
    """Файл альбома увиденных картинок: data/album.json (этап 74, R7)."""
    return data_dir() / "album.json"


def videolib_path() -> Path:
    """Файл видеотеки увиденных видео: data/video.json (этап 85, R8)."""
    return data_dir() / "video.json"


def soundlib_path() -> Path:
    """Файл аудиотеки услышанных звуков: data/sound.json (этап 87, R8)."""
    return data_dir() / "sound.json"


def play_path() -> Path:
    """Файл игрового опыта: data/play.json (этап 101, R13)."""
    return data_dir() / "play.json"


def duel_path() -> Path:
    """Файл силы соперника: data/duel.json (этап 515 — учебная программа переживает перезапуск)."""
    return data_dir() / "duel.json"


def field_path() -> Path:
    """Файл ассоциативного поля: data/field.json (этап 150)."""
    return data_dir() / "field.json"


def embed_path() -> Path:
    """Файл нейро-основы опыта: data/embed.json (этап 179)."""
    return data_dir() / "embed.json"


def views_path() -> Path:
    """Файл мнений: data/views.json (этап 112, R16 — шаг 1)."""
    return data_dir() / "views.json"


def cantdo_path() -> Path:
    """Файл реестра не-умений: data/cantdo.json (этап 122, R18 — шаг 1)."""
    return data_dir() / "cantdo.json"


def bricks_dir() -> Path:
    """Папка кирпичиков: data/кирпичики (этап 123, R18 — шаг 2)."""
    return data_dir() / "кирпичики"


def code_map_path() -> Path:
    """Файл карты кода: docs/CODE_MAP.md (этап 118, R17 — шаг 1)."""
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

def nounwords_path() -> Path:
    """Файл выведенного словаря существительных: data/nounwords.json (этап 364)."""
    return data_dir() / "nounwords.json"


def recurrent_path() -> Path:
    """Файл рекуррентного субстрата: data/recurrent.json (этап 387)."""
    return data_dir() / "recurrent.json"


def explain_path() -> Path:
    """Файл склада примеров объяснений: data/explain.json (этап 367)."""
    return data_dir() / "explain.json"
