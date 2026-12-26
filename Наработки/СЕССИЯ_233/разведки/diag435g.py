# -*- coding: utf-8 -*-
"""Диагностика-7: где луч теряет путь на преобразованной батарее."""
import sys
sys.path.insert(0, "/home/z/my-project/repo_AGI")

from agi.core import forge_search, forge_rank, forge_describe
from agi.core.forge_lang import apply_steps, to_text

HOLE = [('4 3 6', '6'), ('4 5 8', '5'), ('9 8 3 6', '12')]
SUBJECT = "сумма цифр чётного произведения"

consts = forge_search.consts_of(SUBJECT, HOLE)
train = HOLE  # примеров 3 — свежей пары нет
probes = forge_search._probes(train)
tracks = tuple(g for g, _ in train) + tuple(probes)
expected = [a for _, a in train]
print("константы:", consts)
print("пробы:", probes)

# истинный путь: числа -> чётные -> произведение -> к_строке -> сумма_цифр
TRUTH = (("числа", ()), ("чётные", ()), ("произведение", ()),
         ("к_строке", ()), ("сумма_цифр", ()))

# вручную повторяем _enumerate и следим за лучом
level = {forge_search._key(tracks): (tracks, ())}
seen = set(level)
budget = 5 + (forge_search.PILLAR_SLACK
              if forge_search._composite_names() else 0)
for step_index in range(len(TRUTH)):
    target_steps = TRUTH[:step_index + 1]
    target_values = tuple(apply_steps(target_steps, one) for one in tracks)
    grown = []
    for state_key, (state, steps) in level.items():
        kind = forge_search._kind_of_state(state)
        for name, const in forge_search._variants(kind, consts):
            new = tuple(forge_search.forge_apply(name, const, v)
                        for v in state) if False else tuple(
                __import__("agi.core.forge_lang", fromlist=["apply_step"]
                           ).apply_step(name, const, v) for v in state)
            if any(v is None for v in new[:len(expected)]):
                continue
            key = forge_search._key(new)
            if key in seen:
                continue
            seen.add(key)
            grown.append((key, new, steps + ((name, const),)))
    level = forge_rank.beam(grown, expected, 1920, {})
    in_beam = forge_search._key(target_values) in level
    if in_beam:
        state, steps = level[forge_search._key(target_values)]
        rank = forge_rank.score(state, expected) + forge_rank.lookahead(
            state, expected, {})
        print("уровень {}: путь ЖИВ (ранг {}) — {}".format(
            step_index + 1, rank, forge_describe.describe(target_steps)))
    else:
        ranks = sorted(
            -(forge_rank.score(s, expected)
              + forge_rank.lookahead(s, expected, {}))
            for _k, s, _st in grown)
        print("уровень {}: путь ПОТЕРЯН — {}. состояний выросло: {}".format(
            step_index + 1,
            forge_describe.describe(target_steps), len(grown)))
        print("   ранги выживших: лучшие {} медиана {}".format(
            ranks[:5], ranks[len(ranks) // 2]))
        # где путь в grown?
        target_key = forge_search._key(target_values)
        for pos, (key, s, st) in enumerate(grown):
            if key == target_key:
                rank = forge_rank.score(s, expected) + \
                    forge_rank.lookahead(s, expected, {})
                print("   путь в grown на позиции {} из {} (ранг {})".format(
                    pos + 1, len(grown), rank))
                break
        else:
            print("   пути НЕТ даже в grown (None на пробах?)")
        break
