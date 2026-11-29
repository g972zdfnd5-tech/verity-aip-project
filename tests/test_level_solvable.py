"""Проверка, что настоящий уровень можно пройти."""
from pathlib import Path

from verity.level import load_level
from verity.physics import (Player, flip_gravity, hits_spike,
                            move_player)

LEVEL = Path(__file__).parent.parent / "levels" / "level_map.json"


def can_finish(level):
    """Перебирает все варианты нажатий пробела по кадрам.

    Состояния кадра склеиваются по округлённым значениям: так перебор
    остаётся маленьким.

    Args:
        level: Словарь уровня.

    Returns:
        True, если есть последовательность нажатий до финиша.
    """
    start = level["start"]
    states = {(start["y"], 1, False, 0.0)}
    while states:
        nxt = set()
        for y, gravity, on_surface, x in states:
            for flip in ((False, True) if on_surface else (False,)):
                p = Player(x, y, gravity, on_surface)
                if flip:
                    flip_gravity(p)
                move_player(p, level["solids"], level["height"])
                if not p.alive or hits_spike(p, level["spikes"]):
                    continue
                if p.x >= level["finish"]["x"]:
                    return True
                nxt.add((round(p.y, 2), p.gravity, p.on_surface,
                         round(p.x, 3)))
        states = nxt
    return False


def test_level_is_passable():
    """Положительный случай: настоящий уровень проходим."""
    assert can_finish(load_level(LEVEL))


def test_blocked_level_is_not_passable():
    """Отрицательный случай: сплошная стена - пройти нельзя."""
    level = {"length": 20.0, "height": 5.0, "start": {"x": 0, "y": 4},
             "finish": {"x": 15.0}, "solids": [[5, 0, 1, 5]], "spikes": []}
    assert not can_finish(level)
