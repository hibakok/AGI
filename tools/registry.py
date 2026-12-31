# -*- coding: utf-8 -*-
"""Карта кода машиной: модули, функции, входы/выходы, импортёры.

Зачем: карта «кирпичик → вход → выход» прежде писалась руками (38 частей
docs/CODE_MAP, расходилась с кодом и росла с каждым этапом). Здесь она
строится из самого кода при запросе и не требует сопровождения:

    python tools/registry.py agi/stream            # пакет: модуль → назначение
    python tools/registry.py agi/stream/towermix   # файл: функции, импортёры
    python tools/registry.py --atlas               # пересобрать docs/карта/
    python tools/registry.py --who agi.stream.tokens  # кто импортирует

Правило: чтобы править одно место, прочитать только карту этого места.
Модуль только читает код (ast) и пишет атлас; программой не импортируется.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

ROOT = Path(__file__).resolve().parent.parent
ATLAS_DIR = ROOT / "docs" / "карта"
ATLAS_ROWS = 400
DOC_WIDTH = 110


def module_name(path: Path) -> str:
    """Путь файла → имя модуля точками (agi/stream/x.py → agi.stream.x)."""
    rel = path.relative_to(ROOT).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _parsed(path: Path) -> ast.Module:
    """Дерево файла (код читается один раз на запрос)."""
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def first_doc(node) -> str:
    """Первая строка docstring узла (модуля, функции, класса) или прочерк."""
    doc = ast.get_docstring(node)
    if not doc:
        return "—"
    return doc.strip().splitlines()[0].strip()[:DOC_WIDTH]


def _short(node) -> str:
    """Короткая запись выражения (имя, константа, атрибут) для подписи."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Constant):
        return repr(node.value)
    return "…"


def signature(node) -> str:
    """Подпись функции: имена аргументов, значения по умолчанию, → возврат."""
    a = node.args
    names = [x.arg for x in getattr(a, "posonlyargs", []) + a.args]
    defaults = [_short(d) for d in a.defaults]
    missing = len(names) - len(defaults)
    parts = [n if i < missing else "{}={}".format(n, defaults[i - missing])
             for i, n in enumerate(names)]
    if a.vararg:
        parts.append("*" + a.vararg.arg)
    if a.kwonlyargs:
        if not a.vararg:
            parts.append("*")
        parts += [x.arg for x in a.kwonlyargs]
    if a.kwarg:
        parts.append("**" + a.kwarg.arg)
    text = "({})".format(", ".join(parts))
    if node.returns is not None:
        text += " -> " + _short(node.returns)
    return text


def functions(tree: ast.Module) -> List[Tuple[str, str]]:
    """Функции и классы верхнего уровня: (подпись, первая строка docstring)."""
    out = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out.append((node.name + signature(node), first_doc(node)))
        elif isinstance(node, ast.ClassDef):
            methods = [n.name + signature(n) for n in node.body
                       if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                       and n.name != "__init__"]
            head = "class {}({})".format(
                node.name, ", ".join(_short(b) for b in node.bases) or "object")
            out.append((head, first_doc(node)))
            if methods:
                out.append(("    методы: " + "; ".join(methods)[:DOC_WIDTH], ""))
    return out


def _base(current: str, level: int, package: bool) -> List[str]:
    """Основа относительного импорта уровня level: компоненты имени."""
    parts = current.split(".")
    drop = level - 1 if package else level
    return parts[:len(parts) - drop] if drop else parts


def local_imports(tree: ast.Module, current: str, package: bool) -> List[str]:
    """Импорты модулей ПРОГРАММЫ (agi.*) из дерева: имена точками."""
    out: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == "agi":
                    out.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            base = _base(current, node.level, package) if node.level else []
            if node.module:
                base += node.module.split(".")
            if not base or base[0] != "agi":
                continue
            out.add(".".join(base))
            for alias in node.names:
                out.add(".".join(base + [alias.name]))
    return sorted(out)


def program_modules() -> List[Path]:
    """Все модули программы (agi/**.py)."""
    return sorted(p for p in (ROOT / "agi").rglob("*.py")
                  if "__pycache__" not in p.parts)


def import_graph() -> Dict[str, Set[str]]:
    """Граф импортов программы: модуль → множество импортируемых имён."""
    graph: Dict[str, Set[str]] = {}
    for path in program_modules():
        tree = _parsed(path)
        graph[module_name(path)] = set(
            local_imports(tree, module_name(path), path.name == "__init__.py"))
    return graph


def who_imports(name: str, graph: Dict[str, Set[str]] = None) -> List[str]:
    """Модули программы, импортирующие имя (модуль, пакет, функцию)."""
    graph = import_graph() if graph is None else graph
    users = set()
    for mod, used in graph.items():
        if any(u == name or u.startswith(name + ".") for u in used):
            users.add(mod)
    return sorted(users)


def describe(path: Path) -> List[str]:
    """Строки карты одного файла: назначение, импорты, функции, импортёры."""
    name = module_name(path)
    tree = _parsed(path)
    users = who_imports(name)
    lines = [
        "### {} ({} строк)".format(
            name, path.read_text(encoding="utf-8").count("\n") + 1),
        "назначение: " + first_doc(tree),
        "импортирует: " + ", ".join(local_imports(tree, name, path.name == "__init__.py")),
        "импортируют ({}): {}".format(len(users), ", ".join(users[:12])
                                      + (" …" if len(users) > 12 else "")),
    ]
    for head, doc in functions(tree):
        lines.append("  {}{}{}".format(head, " — " if doc else "", doc))
    return lines


def describe_package(package: str) -> List[str]:
    """Строки карты пакета: каждый модуль одной строкой «имя (строк) — назначение»."""
    graph = import_graph()
    files = [p for p in program_modules()
             if module_name(p) == package or module_name(p).startswith(package + ".")]
    if not files:
        return ["нет модуля или пакета с именем {}".format(package)]
    inside = set(module_name(p) for p in files)
    total = 0
    rows = []
    for path in files:
        tree = _parsed(path)
        total += len(functions(tree))
        rows.append("{} ({}) — {}".format(
            module_name(path), path.read_text(encoding="utf-8").count("\n") + 1,
            first_doc(tree)))
    outside = sorted(m for m, used in graph.items()
                     if m not in inside and any(u in inside for u in used))
    return ["ПАКЕТ {}: модулей {}, функций/классов {}".format(package, len(files), total),
            "детали файла: python tools/registry.py <путь>"] + rows + [
        "пакет импортируют извне ({}): {}".format(
            len(outside), ", ".join(outside[:15]) + (" …" if len(outside) > 15 else ""))]


def atlas_rows() -> List[str]:
    """Строки атласа: итог по пакетам и каждый модуль agi одной строкой."""
    modules = program_modules()
    counts: Dict[str, List[int]] = {}
    rows = ["## Модули", ""]
    for path in modules:
        name = module_name(path)
        text = path.read_text(encoding="utf-8")
        length = text.count("\n") + 1
        pkg = name.rsplit(".", 1)[0] if "." in name else name
        info = counts.setdefault(pkg, [0, 0])
        info[0] += 1
        info[1] += length
        rows.append("- {} — {}".format(name, first_doc(ast.parse(text))))
    return (["# Атлас кода", "", "## Итог по пакетам", ""] +
            ["- {}: {} модулей, {} строк".format(p, n, l)
             for p, (n, l) in sorted(counts.items())] + rows)


def write_atlas() -> List[Path]:
    """Пересобрать docs/карта/Атлас_N.md (≤ 500 строк каждый); вернуть файлы."""
    ATLAS_DIR.mkdir(parents=True, exist_ok=True)
    for old in ATLAS_DIR.glob("Атлас_*.md"):
        old.unlink()
    rows = atlas_rows()[3:]
    files = []
    number = 1
    while rows:
        chunk, rows = rows[:ATLAS_ROWS], rows[ATLAS_ROWS:]
        head = ["# Атлас кода — часть {} (машинный, не править руками)".format(number),
                "Назначение каждого модуля agi; функции, импортёры и входы/выходы:",
                "python tools/registry.py <путь>. Пересборка: python tools/registry.py --atlas.",
                ""]
        path = ATLAS_DIR / "Атлас_{}.md".format(number)
        path.write_text("\n".join(head + chunk) + "\n", encoding="utf-8")
        files.append(path)
        number += 1
    return files


def main(argv: List[str]) -> int:
    """Точка входа: см. docstring модуля."""
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--atlas":
        for path in write_atlas():
            print("написан {} ({} строк)".format(
                path.relative_to(ROOT), path.read_text(encoding="utf-8").count("\n")))
        return 0
    if argv[0] == "--who":
        print("\n".join(who_imports(argv[1]) if len(argv) > 1 else []) or
              "нужен аргумент: имя модуля")
        return 0
    name = argv[0].replace("\\", "/")
    if name.endswith(".py"):
        name = name[:-3]
    base = ROOT.joinpath(*name.replace("/", ".").split("."))
    if base.is_dir() or (base / "__init__.py").is_file():
        print("\n".join(describe_package(name.replace("/", "."))))
    elif base.is_file() or base.with_suffix(".py").is_file():
        print("\n".join(describe(base if base.is_file() else base.with_suffix(".py"))))
    else:
        print("нет модуля или пакета: {}".format(argv[0]))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
