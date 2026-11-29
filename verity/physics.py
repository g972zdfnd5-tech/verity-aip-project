"""Физика игрока. Модуль не импортирует pygame (участник 1).

Механика: игрок всегда бежит вправо. По вертикали он движется в
сторону ``gravity`` (+1 вниз, -1 вверх), пока не упрётся в твёрдый блок
или границу уровня. Пробел разворачивает гравитацию, но только если
игрок стоит на поверхности. Все размеры указаны в клетках:
RUN_SPEED и FLIP_SPEED - шаг за кадр по горизонтали и вертикали,
PLAYER_SIZE - сторона игрока, HITBOX_MARGIN - поля хитбокса для шипов.
"""
from dataclasses import dataclass

RUN_SPEED = 0.12
FLIP_SPEED = 0.4
PLAYER_SIZE = 1.0
HITBOX_MARGIN = 0.2


@dataclass
class Player:
    """Состояние игрока.

    Attributes:
        x: Левая координата в клетках.
        y: Верхняя координата в клетках.
        gravity: Направление падения, +1 вниз или -1 вверх.
        on_surface: Стоит ли игрок на поверхности.
        alive: Жив ли игрок.
    """

    x: float
    y: float
    gravity: int = 1
    on_surface: bool = False
    alive: bool = True


def aabb_overlap(a, b):
    """Проверяет, пересекаются ли два прямоугольника.

    Касание границами пересечением не считается.

    Args:
        a: Прямоугольник (x, y, w, h).
        b: Прямоугольник (x, y, w, h).

    Returns:
        True, если площади прямоугольников пересекаются.
    """
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def flip_gravity(player):
    """Разворачивает гравитацию, если игрок стоит на поверхности.

    Args:
        player: Состояние игрока (изменяется на месте).

    Returns:
        True, если разворот произошёл.
    """
    if not player.alive or not player.on_surface:
        return False
    player.gravity = -player.gravity
    player.on_surface = False
    return True


def move_player(player, solids, height):
    """Выполняет один шаг движения: вправо и по гравитации.

    Удар о блок сбоку убивает игрока. По вертикали игрок
    останавливается у блока или границы уровня.

    Args:
        player: Состояние игрока (изменяется на месте).
        solids: Список твёрдых блоков [x, y, w, h].
        height: Высота уровня в клетках.
    """
    if not player.alive:
        return
    new_x = player.x + RUN_SPEED
    if any(aabb_overlap((new_x, player.y, PLAYER_SIZE, PLAYER_SIZE), s)
           for s in solids):
        player.alive = False
        return
    player.x = new_x
    new_y = player.y + player.gravity * FLIP_SPEED
    player.on_surface = False
    if player.gravity > 0:
        limit = height - PLAYER_SIZE
        for s in solids:
            if aabb_overlap((new_x, new_y, PLAYER_SIZE, PLAYER_SIZE), s):
                limit = min(limit, s[1] - PLAYER_SIZE)
        if new_y >= limit:
            new_y, player.on_surface = limit, True
    else:
        limit = 0.0
        for s in solids:
            if aabb_overlap((new_x, new_y, PLAYER_SIZE, PLAYER_SIZE), s):
                limit = max(limit, s[1] + s[3])
        if new_y <= limit:
            new_y, player.on_surface = limit, True
    player.y = new_y


def hits_spike(player, spikes):
    """Проверяет касание шипов.

    Хитбокс игрока немного уменьшен, чтобы касание краем не убивало.

    Args:
        player: Состояние игрока.
        spikes: Список шипов {"rect": [x, y, w, h], "dir": ...}.

    Returns:
        True, если игрок касается шипа.
    """
    m = HITBOX_MARGIN
    box = (player.x + m, player.y + m,
           PLAYER_SIZE - 2 * m, PLAYER_SIZE - 2 * m)
    return any(aabb_overlap(box, sp["rect"]) for sp in spikes)
