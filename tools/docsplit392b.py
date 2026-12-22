# -*- coding: utf-8 -*-
"""Гигиена потолка 500 строк: CHANGELOG.md и Глобальные_планы_11.md
(этап 392, методика 2а; прецедент — docsplit383.py).

1) CHANGELOG.md (521 строка записью 0.382.0): записи 0.378.0
   и старше до 0.369.0 переезжают в НОВУЮ часть docs/части/
   CHANGELOG_46.md (граница реза — заголовок «## 0.378.0»);
   шапка CHANGELOG обновляет список частей.
2) Глобальные_планы_11.md (513 строк записью этапа 392): запись
   этапа 353 (кусок от «РЕВИЗИЯ 148 (этап 353) открыла фронт»
   до «ХВОСТ ВЗЯТ ЭТАПОМ 357») уезжает в НОВУЮ часть
   Глобальные_планы_14.md; обе части получают навигаторы.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def split_md(main_path: Path, part_path: Path, cut: str,
             header: str, new_nav: str) -> None:
    """Перевезти хвост (от строки cut) в часть part_path."""
    text = main_path.read_text(encoding="utf-8")
    if cut not in text:
        raise SystemExit("граница реза не найдена в {}: {}".format(
            main_path, cut))
    head, tail = text.split(cut, 1)
    tail = cut + tail
    # Хвост теряет старый навигатор части (если был в конце).
    tail = tail.replace("\n(продолжение — docs/части/Глобальные_планы_12.md)",
                        "")
    tail = tail.replace(
        "\n(перенесено в docs/части/Глобальные_планы_13.md гигиеной этапа 354)",
        "")
    part_text = header + tail.rstrip("\n") + "\n\n(конец)\n"
    if not part_path.exists():
        part_path.write_text(part_text, encoding="utf-8")
        print("написана часть:", part_path)
    else:
        print("часть уже есть:", part_path)
    new_main = head.rstrip("\n") + "\n\n" + new_nav + "\n"
    main_path.write_text(new_main, encoding="utf-8")
    print("после гигиены:", main_path, len(new_main.split("\n")), "строк")


def changelog() -> None:
    """1: записи 0.378.0 и старше — в CHANGELOG_46.md."""
    main = ROOT / "CHANGELOG.md"
    part = ROOT / "docs" / "части" / "CHANGELOG_46.md"
    text = main.read_text(encoding="utf-8")
    old_link = ("часть 45 — 0.368.0–0.366.0, перенесены гигиенами "
                "этапов 389–391, и 0.365.0–0.360.0, перенесена "
                "гигиеной этапа 383;")
    new_link = ("часть 46 — 0.378.0–0.369.0, перенесена гигиеной "
                "этапа 392; часть 45 — 0.368.0–0.366.0, перенесены "
                "гигиенами этапов 389–391, и 0.365.0–0.360.0, "
                "перенесена гигиеной этапа 383;")
    assert old_link in text, "ссылка на часть 45 не найдена"
    text = text.replace(old_link, new_link)
    main.write_text(text, encoding="utf-8")
    header = """# История версий — часть 46

(открыта гигиеной этапа 392 — CHANGELOG.md упёрлась в потолок
500 строк записью 0.382.0; шапка и правила — CHANGELOG.md.
Здесь записи 0.378.0–0.369.0, перевезённые той же гигиеной;
свежие записи — CHANGELOG.md, хвост — docs/части/
CHANGELOG_45.md и раньше.)

"""
    split_md(main, part, "## 0.378.0 — диалоговый уровень состояния:",
             header, "(продолжение — docs/части/CHANGELOG_46.md)")


def plans() -> None:
    """2: запись этапа 353 — в Глобальные_планы_14.md."""
    main = ROOT / "docs" / "части" / "Глобальные_планы_11.md"
    part = ROOT / "docs" / "части" / "Глобальные_планы_14.md"
    header = """# Глобальные планы — часть 14

(открыта гигиеной этапа 392 — часть 11 упёрлась в потолок
500 строк записью этапа 392; шапка и правила — Глобальные
планы.md и docs/части/Глобальные_планы_1.md. Здесь закрытая
запись фронта «символьная модель без голоса» (этап 353 и хвост
355–357), перевезённая той же гигиеной; свежие фронты —
docs/части/Глобальные_планы_11.md.)

"""
    split_md(main, part, "РЕВИЗИЯ 148 (этап 353) открыла фронт",
             header,
             "(продолжение — docs/части/Глобальные_планы_14.md)")


def main() -> None:
    changelog()
    plans()


if __name__ == "__main__":
    main()
