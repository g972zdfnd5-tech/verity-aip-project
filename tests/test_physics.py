"""Тесты физики."""
from verity.physics import (Player, aabb_overlap, flip_gravity, hits_spike,
                            move_player)

FLOOR_H = 5.0


def run(player, solids, steps, height=FLOOR_H):
    """Делает несколько шагов физики подряд."""
    for _ in range(steps):
        move_player(player, solids, height)


def test_overlap_true():
    """Пересекающиеся прямоугольники."""
    assert aabb_overlap((0, 0, 2, 2), (1, 1, 2, 2))


def test_overlap_touching_is_false():
    """Касание границей - не пересечение."""
    assert not aabb_overlap((0, 0, 1, 1), (1, 0, 1, 1))


def test_overlap_far_is_false():
    """Далёкие прямоугольники."""
    assert not aabb_overlap((0, 0, 1, 1), (5, 5, 1, 1))


def test_flip_on_surface():
    """На поверхности разворот работает."""
    player = Player(0, 0, gravity=1, on_surface=True)
    assert flip_gravity(player)
    assert player.gravity == -1 and not player.on_surface


def test_flip_in_air_is_ignored():
    """В полёте разворот невозможен (двойного прыжка нет)."""
    player = Player(0, 0, gravity=1, on_surface=False)
    assert not flip_gravity(player)
    assert player.gravity == 1


def test_falls_to_floor():
    """Без блоков игрок падает на нижнюю границу."""
    player = Player(0, 0)
    run(player, [], 30)
    assert player.y == FLOOR_H - 1 and player.on_surface


def test_flies_to_ceiling():
    """С обратной гравитацией игрок летит к потолку."""
    player = Player(0, 4, gravity=-1)
    run(player, [], 30)
    assert player.y == 0 and player.on_surface


def test_runs_right():
    """Игрок всегда движется вправо."""
    player = Player(0, 4, on_surface=True)
    run(player, [], 10)
    assert player.x > 1.0


def test_lands_on_block():
    """Игрок приземляется на верх блока."""
    player = Player(0, 0)
    run(player, [[-1, 3, 10, 1]], 30)
    assert player.y == 2.0 and player.on_surface


def test_side_hit_kills():
    """Удар о блок сбоку убивает."""
    player = Player(0, 4, on_surface=True)
    run(player, [[3, 3, 1, 2]], 60)
    assert not player.alive


def test_passing_below_block_is_safe():
    """Пролёт мимо блока не убивает."""
    player = Player(0, 4, on_surface=True)
    run(player, [[3, 0, 1, 2]], 60)
    assert player.alive


def test_spike_hit():
    """Игрок на шипе - смерть."""
    spikes = [{"rect": [0, 3, 2, 1], "dir": "up"}]
    assert hits_spike(Player(0, 3), spikes)


def test_spike_miss():
    """Игрок далеко от шипа."""
    spikes = [{"rect": [10, 3, 2, 1], "dir": "up"}]
    assert not hits_spike(Player(0, 3), spikes)
