"""Окно игры на pygame (участник 3).

Единственный модуль, который импортирует pygame. Вся логика партии
лежит в verity.session, здесь только ввод и отрисовка. Размеры:
CELL - пикселей в клетке, VIEW_CELLS - ширина окна в клетках,
CAMERA_LEAD - на сколько клеток игрок отстоит от левого края,
BUFFER_FRAMES - сколько кадров помним нажатие пробела,
RESTART_DELAY - пауза после смерти в кадрах. Клавиша Tab открывает
экран статистики и ставит игру на паузу.
"""
import pygame

from verity.errors import GameError
from verity.session import DEAD, FPS, RUNNING, WON, Session
from verity.storage import merge_stats

CELL = 40
BG_COLOR = (244, 244, 244)
SOLID_COLOR = (85, 85, 85)
SPIKE_COLOR = (210, 50, 50)
START_COLOR = (40, 160, 60)
FINISH_COLOR = (40, 80, 220)
PLAYER_COLOR = (250, 190, 30)
DEAD_COLOR = (150, 30, 30)
TEXT_COLOR = (20, 20, 20)
VIEW_CELLS = 25
CAMERA_LEAD = 6
BUFFER_FRAMES = 8
RESTART_DELAY = 30


def world_to_screen(world, camera):
    """Переводит координату мира (клетки) в экранную (пиксели).

    Args:
        world: Координата объекта в клетках.
        camera: Смещение камеры в клетках.

    Returns:
        Координата в пикселях.
    """
    return round((world - camera) * CELL)


def spike_triangles(rect, direction):
    """Разбивает группу шипов на треугольники.

    Args:
        rect: Область шипов [x, y, w, h] в клетках.
        direction: Куда направлены шипы: up, down, left или right.

    Returns:
        Список треугольников, каждый из трёх точек (x, y) в клетках.
    """
    x, y, w, h = rect
    horizontal = direction in ("left", "right")
    count = max(1, round(h if horizontal else w))
    step = (h if horizontal else w) / count
    result = []
    for i in range(count):
        a, b = i * step, (i + 1) * step
        mid = (a + b) / 2
        if direction == "right":
            result.append([(x, y + a), (x, y + b), (x + w, y + mid)])
        elif direction == "left":
            result.append([(x + w, y + a), (x + w, y + b), (x, y + mid)])
        elif direction == "down":
            result.append([(x + a, y), (x + b, y), (x + mid, y + h)])
        else:
            result.append([(x + a, y + h), (x + b, y + h), (x + mid, y)])
    return result


def draw_level(screen, level, camera):
    """Рисует блоки, шипы, старт и финиш.

    Args:
        screen: Поверхность pygame.
        level: Словарь уровня.
        camera: Смещение камеры в клетках.
    """
    screen.fill(BG_COLOR)
    for x, y, w, h in level["solids"]:
        rect = (world_to_screen(x, camera), round(y * CELL),
                round(w * CELL), round(h * CELL))
        pygame.draw.rect(screen, SOLID_COLOR, rect)
    for spike in level["spikes"]:
        for tri in spike_triangles(spike["rect"], spike["dir"]):
            points = [(world_to_screen(px, camera), round(py * CELL))
                      for px, py in tri]
            pygame.draw.polygon(screen, SPIKE_COLOR, points)
    height_px = round(level["height"] * CELL)
    for x, color in ((level["start"]["x"], START_COLOR),
                     (level["finish"]["x"], FINISH_COLOR)):
        sx = world_to_screen(x, camera)
        pygame.draw.line(screen, color, (sx, 0), (sx, height_px), 3)


def draw_player(screen, player, camera):
    """Рисует игрока квадратом.

    Args:
        screen: Поверхность pygame.
        player: Состояние игрока.
        camera: Смещение камеры в клетках.
    """
    color = PLAYER_COLOR if player.alive else DEAD_COLOR
    rect = (world_to_screen(player.x, camera), round(player.y * CELL),
            CELL, CELL)
    pygame.draw.rect(screen, color, rect)
    pygame.draw.rect(screen, TEXT_COLOR, rect, 2)


def format_time(seconds):
    """Форматирует время для экрана.

    Args:
        seconds: Время в секундах или None.

    Returns:
        Строка вида "1:15.3" или "--", если времени нет.
    """
    if seconds is None:
        return "--"
    minutes, tenths = divmod(round(seconds * 10), 600)
    return f"{minutes}:{tenths / 10:04.1f}"


def stats_lines(stats):
    """Готовит строки для экрана статистики.

    Args:
        stats: Словарь статистики с полями best, deaths и best_time.

    Returns:
        Список строк для вывода.
    """
    return ["Statistics",
            f"Total deaths: {stats['deaths']}",
            f"Best progress: {stats['best']:.1f}%",
            f"Best time: {format_time(stats['best_time'])}",
            "Tab - back to the game"]


def draw_hud(screen, font, session):
    """Рисует прогресс, время, смерти и итоговую надпись.

    Args:
        screen: Поверхность pygame.
        font: Шрифт pygame.
        session: Игровая сессия.
    """
    lines = [f"{session.progress():.0f}%   best {session.best:.0f}%",
             f"Time {format_time(session.elapsed())}   "
             f"Deaths {session.deaths}"]
    if session.status == WON:
        lines.append("You win!  Press ESC to exit")
    for i, line in enumerate(lines):
        screen.blit(font.render(line, True, TEXT_COLOR), (10, 10 + i * 30))


def draw_stats(screen, font, lines):
    """Рисует панель статистики поверх игры.

    Args:
        screen: Поверхность pygame.
        font: Шрифт pygame.
        lines: Строки для вывода (см. stats_lines).
    """
    width, height = screen.get_size()
    panel = pygame.Rect(width // 4, height // 6, width // 2, height * 2 // 3)
    pygame.draw.rect(screen, BG_COLOR, panel)
    pygame.draw.rect(screen, TEXT_COLOR, panel, 3)
    for i, line in enumerate(lines):
        screen.blit(font.render(line, True, TEXT_COLOR),
                    (panel.x + 20, panel.y + 20 + i * 40))


def advance(session, buffer, dead_timer):
    """Делает один кадр логики партии.

    Пока игрок жив, передаёт в сессию запомненное нажатие пробела.
    После смерти ждёт RESTART_DELAY кадров и начинает новую попытку.

    Args:
        session: Игровая сессия (изменяется на месте).
        buffer: Сколько кадров ещё помнится нажатие пробела.
        dead_timer: Сколько кадров прошло после смерти.

    Returns:
        Пара (новый buffer, новый dead_timer).
    """
    if session.status == RUNNING:
        before = session.player.gravity
        session.step(buffer > 0)
        changed = session.player.gravity != before
        return (0 if changed else max(0, buffer - 1)), dead_timer
    if session.status == DEAD:
        dead_timer += 1
        session.tick_dead()
        if dead_timer >= RESTART_DELAY:
            session.restart()
            return 0, 0
    return buffer, dead_timer


def game_loop(screen, font, level, stats):
    """Главный цикл: ввод, логика, отрисовка.

    Пробел или стрелка вверх разворачивает гравитацию. Нажатие
    запоминается на несколько кадров, чтобы не нужно было попадать
    ровно в момент касания поверхности. Tab открывает статистику.

    Args:
        screen: Поверхность pygame.
        font: Шрифт pygame.
        level: Словарь уровня.
        stats: Статистика прошлых запусков.

    Returns:
        Сессия после выхода из игры.
    """
    clock = pygame.time.Clock()
    session = Session(level, stats["best"])
    buffer = 0
    dead_timer = 0
    show_stats = False
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_TAB:
                    show_stats = not show_stats
                elif (event.key in (pygame.K_SPACE, pygame.K_UP)
                      and not show_stats):
                    buffer = BUFFER_FRAMES
        if not show_stats:
            buffer, dead_timer = advance(session, buffer, dead_timer)
        camera = max(0.0, min(session.player.x - CAMERA_LEAD,
                              level["length"] - VIEW_CELLS))
        draw_level(screen, level, camera)
        draw_player(screen, session.player, camera)
        draw_hud(screen, font, session)
        if show_stats:
            live = merge_stats(stats, session.best, session.deaths,
                               session.win_time)
            draw_stats(screen, font, stats_lines(live))
        pygame.display.flip()
        clock.tick(FPS)
    return session


def run_game(level, stats):
    """Открывает окно и запускает игру.

    Args:
        level: Словарь уровня.
        stats: Статистика прошлых запусков (best, deaths, best_time).

    Returns:
        Сессия после выхода: из неё берутся лучший прогресс, смерти
        и время прохождения.

    Raises:
        GameError: Если pygame не смог создать окно или шрифт.
    """
    try:
        pygame.init()
        size = (VIEW_CELLS * CELL, round(level["height"] * CELL))
        screen = pygame.display.set_mode(size)
        pygame.display.set_caption("Verity")
        font = pygame.font.Font(None, 32)
        return game_loop(screen, font, level, stats)
    except pygame.error as err:
        raise GameError(f"Ошибка pygame: {err}") from err
    finally:
        pygame.quit()
