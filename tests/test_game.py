"""Тесты окна игры: чистые функции и отрисовка на поверхности в памяти."""
import pygame
import pytest

from verity import game
from verity.errors import GameError
from verity.game import (BG_COLOR, DEAD_COLOR, PLAYER_COLOR, RESTART_DELAY,
                         SOLID_COLOR, SPIKE_COLOR, advance, draw_hud,
                         draw_level, draw_player, draw_stats, format_time,
                         run_game, spike_triangles, stats_lines,
                         world_to_screen)
from verity.physics import Player
from verity.session import DEAD, RUNNING, WON, Session


def make_level(start_y=4, solids=None, spikes=None):
    """Маленький уровень для проверок."""
    return {"length": 10.0, "height": 5.0, "start": {"x": 0, "y": start_y},
            "finish": {"x": 9.0}, "solids": solids or [],
            "spikes": spikes or []}


def make_font():
    """Шрифт pygame (окно не нужно)."""
    pygame.font.init()
    return pygame.font.Font(None, 32)


def pixel(surface, pos):
    """Цвет пикселя без альфа-канала."""
    return tuple(surface.get_at(pos))[:3]


def has_ink(surface, rect):
    """Есть ли в области хоть один пиксель не цвета фона."""
    x0, y0, w, h = rect
    return any(pixel(surface, (x, y)) != BG_COLOR
               for x in range(x0, x0 + w) for y in range(y0, y0 + h))


def test_world_to_screen():
    """Клетки переводятся в пиксели с учётом камеры."""
    assert world_to_screen(5, 2) == 120
    assert world_to_screen(0.013, 0) == 1


def test_world_to_screen_left_of_camera():
    """Объект левее камеры получает отрицательную координату."""
    assert world_to_screen(1, 3) == -80


@pytest.mark.parametrize("direction, apex", [
    ("up", (0.5, 0.0)),
    ("down", (0.5, 1.0)),
])
def test_vertical_spike_apex(direction, apex):
    """У вертикальных шипов вершина на нужной стороне клетки."""
    assert spike_triangles([0, 0, 1, 1], direction)[0][2] == apex


def test_spike_count_up():
    """Шипов столько, сколько клеток по ширине."""
    triangles = spike_triangles([0, 0, 3, 1], "up")
    assert len(triangles) == 3
    assert all(len(t) == 3 for t in triangles)
    assert triangles[0] == [(0.0, 1), (1.0, 1), (0.5, 0)]


def test_spike_horizontal_apex():
    """Шипы вправо и влево смотрят в разные стороны."""
    right = spike_triangles([0, 0, 1, 2], "right")
    left = spike_triangles([0, 0, 1, 2], "left")
    assert len(right) == len(left) == 2
    assert right[0][2][0] == 1 and left[0][2][0] == 0


def test_thin_spike_is_one_triangle():
    """Узкая область шипов даёт хотя бы один треугольник."""
    assert len(spike_triangles([0, 0, 0.4, 1], "up")) == 1


def test_format_time():
    """Время выводится как минуты:секунды."""
    assert format_time(75.34) == "1:15.3"
    assert format_time(0) == "0:00.0"
    assert format_time(59.96) == "1:00.0"


def test_format_time_none():
    """Нет времени - прочерк."""
    assert format_time(None) == "--"


def test_stats_lines():
    """В строках статистики есть смерти, прогресс и время."""
    lines = stats_lines({"best": 63.5, "deaths": 41, "best_time": 38.2})
    assert "Total deaths: 41" in lines
    assert "Best progress: 63.5%" in lines
    assert "Best time: 0:38.2" in lines


def test_stats_lines_without_win():
    """Пока уровень не пройден, лучшее время - прочерк."""
    lines = stats_lines({"best": 0.0, "deaths": 0, "best_time": None})
    assert "Best time: --" in lines


def test_advance_running_steps_session():
    """Живой игрок делает шаг, а запомненное нажатие тратится."""
    session = Session(make_level(start_y=1))
    session.step(False)
    assert advance(session, 3, 0) == (2, 0)
    assert session.ticks == 2


def test_advance_flip_clears_buffer():
    """Когда разворот случился, буфер обнуляется."""
    session = Session(make_level(start_y=4))
    session.step(False)
    assert session.player.on_surface
    assert advance(session, 3, 0) == (0, 0)
    assert session.player.gravity == -1


def test_advance_waits_before_restart():
    """Пока пауза не кончилась, партия не перезапускается."""
    session = Session(make_level())
    session.status = DEAD
    for i in range(RESTART_DELAY - 1):
        _, timer = advance(session, 0, i)
    assert session.status == DEAD and timer == RESTART_DELAY - 1
    assert session.ticks == RESTART_DELAY - 1


def test_advance_restarts_after_delay():
    """После паузы начинается новая попытка."""
    session = Session(make_level())
    session.status = DEAD
    assert advance(session, 5, RESTART_DELAY - 1) == (0, 0)
    assert session.status == RUNNING and session.ticks == 1


def test_advance_won_does_nothing():
    """После победы кадры логики не идут."""
    session = Session(make_level())
    session.status = WON
    assert advance(session, 4, 7) == (4, 7)
    assert session.ticks == 0


def test_draw_player_colors():
    """Живой и мёртвый игрок рисуются разными цветами."""
    screen = pygame.Surface((200, 200))
    player = Player(1, 1)
    draw_player(screen, player, 0)
    assert pixel(screen, (60, 60)) == PLAYER_COLOR
    player.alive = False
    draw_player(screen, player, 0)
    assert pixel(screen, (60, 60)) == DEAD_COLOR


def test_draw_level_objects():
    """Блок и шип нарисованы, пустое место осталось фоном."""
    level = make_level(solids=[[1, 1, 2, 2]],
                       spikes=[{"rect": [4, 4, 1, 1], "dir": "up"}])
    screen = pygame.Surface((400, 300))
    draw_level(screen, level, 0)
    assert pixel(screen, (80, 80)) == SOLID_COLOR
    assert pixel(screen, (180, 190)) == SPIKE_COLOR
    assert pixel(screen, (300, 100)) == BG_COLOR


def test_draw_hud_win_banner():
    """Надпись о победе появляется только после победы."""
    screen = pygame.Surface((600, 200))
    font = make_font()
    session = Session(make_level())
    screen.fill(BG_COLOR)
    draw_hud(screen, font, session)
    assert has_ink(screen, (10, 10, 100, 20))
    assert not has_ink(screen, (10, 70, 300, 22))
    session.status = WON
    screen.fill(BG_COLOR)
    draw_hud(screen, font, session)
    assert has_ink(screen, (10, 70, 300, 22))


def test_draw_stats_panel():
    """Панель статистики закрывает игру своим фоном."""
    screen = pygame.Surface((1000, 640))
    screen.fill((0, 0, 0))
    draw_stats(screen, make_font(), ["Statistics"])
    assert pixel(screen, (260, 117)) == BG_COLOR
    assert pixel(screen, (10, 10)) == (0, 0, 0)


def test_run_game_wraps_pygame_error(monkeypatch):
    """Ошибка pygame превращается в GameError."""
    def broken(size):
        raise pygame.error("нет дисплея")
    monkeypatch.setattr(game.pygame.display, "set_mode", broken)
    stats = {"best": 0.0, "deaths": 0, "best_time": None}
    with pytest.raises(GameError):
        run_game(make_level(), stats)
