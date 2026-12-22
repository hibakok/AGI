# -*- coding: utf-8 -*-
"""Гигиена потолка 500 строк CHANGELOG.md (этап 383, методика 2а).

Перевозит записи 0.365.0 и СТАРШЕ из CHANGELOG.md в НОВУЮ часть
docs/части/CHANGELOG_45.md (прецедент — гигиены этапов 363/364/375):
- граница реза — заголовок «## 0.365.0» (после него до конца файла);
- в части — шапка части по прецеденту CHANGELOG_44.md + перевезённые
  записи + навигатор «(конец)»;
- CHANGELOG.md держит шапку (с обновлённым списком частей) и записи
  0.366.0+ (свежие, потолок ~270 строк);
- ссылка в шапке обновляется: «…CHANGELOG_1.md … CHANGELOG_45.md
  (часть 45 — 0.365.0 и старше до 0.360.0, перенесена гигиеной
  этапа 383; часть 44 — 0.359.0 и старше до 0.353.0, …)».
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = ROOT / "CHANGELOG.md"
PART = ROOT / "docs" / "части" / "CHANGELOG_45.md"
CUT = "## 0.365.0"

OLD_LINK = ("Хвост истории — docs/части/CHANGELOG_1.md … CHANGELOG_44.md "
            "(часть 44 — 0.359.0 и старше до 0.353.0, перенесена гигиеной "
            "этапа 375;")
NEW_LINK = ("Хвост истории — docs/части/CHANGELOG_1.md … CHANGELOG_45.md "
            "(часть 45 — 0.365.0 и старше до 0.360.0, перенесена гигиеной "
            "этапа 383; часть 44 — 0.359.0 и старше до 0.353.0, "
            "перенесена гигиеной этапа 375;")

HEADER = """# История версий — часть 45

(открыта гигиеной этапа 383 — CHANGELOG.md упёрлась в потолок
500 строк записями этапов 382–383 той же сессии; шапка и правила —
CHANGELOG.md. Здесь записи 0.365.0–0.360.0, перенесённые той же
гигиеной; свежие версии — CHANGELOG.md.)

"""


def main() -> None:
    """Перевезти хвост в часть и обновить шапку основной истории."""
    text = MAIN.read_text(encoding="utf-8")
    if CUT not in text:
        raise SystemExit("граница реза не найдена: " + CUT)
    if OLD_LINK not in text:
        raise SystemExit("ссылка шапки не найдена (формат сменился)")
    head, tail = text.split(CUT, 1)
    tail = CUT + tail
    #尾巴 последней части — навигатор не нужен: часть последняя
    PART.write_text(HEADER + tail.rstrip() + "\n\n(конец)\n",
                    encoding="utf-8")
    head = head.replace(OLD_LINK, NEW_LINK).rstrip() + "\n"
    MAIN.write_text(head, encoding="utf-8")
    print("часть 45: {} строк".format(len(PART.read_text(
        encoding="utf-8").splitlines())))
    print("основная: {} строк".format(len(head.splitlines())))


if __name__ == "__main__":
    main()
