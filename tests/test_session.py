"""Тесты игровой сессии."""
from verity.session import DEAD, FPS, RUNNING, WON, Session


def make_level(spikes=None, finish=5.0):
    """Маленький уровень без блоков."""
    return {"length": 10.0, "height": 5.0, "start": {"x": 0, "y": 4},
            "finish": {"x": finish}, "solids": [], "spikes": spikes or []}


def test_runs_until_won():
    """Пустой уровень проходится до финиша."""
    session = Session(make_level())
    for _ in range(200):
        session.step(False)
    assert session.status == WON
    assert session.progress() >= 50


def test_dies_on_spike():
    """Шип на пути убивает."""
    session = Session(make_level([{"rect": [4, 4, 1, 1], "dir": "up"}]))
    for _ in range(100):
        session.step(False)
    assert session.status == DEAD


def test_flip_avoids_spike():
    """Вовремя нажатый пробел позволяет пролететь над шипом."""
    session = Session(make_level([{"rect": [4, 4, 1, 1], "dir": "up"}]))
    session.step(False)     # игрок встаёт на поверхность
    session.step(True)
    for _ in range(200):
        session.step(False)
    assert session.status == WON


def test_restart_returns_to_start():
    """После смерти игрок снова на старте, лучший прогресс сохранён."""
    session = Session(make_level([{"rect": [4, 4, 1, 1], "dir": "up"}]))
    for _ in range(100):
        session.step(False)
    session.restart()
    assert session.status == RUNNING and session.player.x == 0
    assert session.best > 0


def test_no_steps_after_death():
    """Мёртвый игрок больше не двигается."""
    session = Session(make_level([{"rect": [4, 4, 1, 1], "dir": "up"}]))
    for _ in range(100):
        session.step(False)
    x = session.player.x
    session.step(False)
    assert session.player.x == x


def spike_level():
    """Уровень с шипом на пути."""
    return make_level([{"rect": [4, 4, 1, 1], "dir": "up"}])


def test_death_is_counted_once():
    """Смерть засчитывается один раз, а не в каждом кадре."""
    session = Session(spike_level())
    for _ in range(100):
        session.step(False)
    assert session.status == DEAD and session.deaths == 1


def test_no_deaths_on_clear_level():
    """Без смерти счётчик остаётся нулевым."""
    session = Session(make_level())
    for _ in range(200):
        session.step(False)
    assert session.status == WON and session.deaths == 0


def test_restart_keeps_deaths_and_time():
    """Рестарт не обнуляет ни смерти, ни общее время."""
    session = Session(spike_level())
    for _ in range(100):
        session.step(False)
    ticks = session.ticks
    session.restart()
    assert session.deaths == 1 and session.ticks == ticks > 0


def test_elapsed_counts_frames():
    """Время считается по числу кадров."""
    session = Session(make_level())
    for _ in range(30):
        session.step(False)
    assert abs(session.elapsed() - 30 / FPS) < 1e-9


def test_step_after_death_adds_no_time():
    """Шаг мёртвой сессии время не копит."""
    session = Session(spike_level())
    for _ in range(100):
        session.step(False)
    ticks = session.ticks
    session.step(False)
    assert session.ticks == ticks


def test_win_time_set_only_on_win():
    """Время прохождения есть у победителя и нет у проигравшего."""
    won = Session(make_level())
    for _ in range(200):
        won.step(False)
    dead = Session(spike_level())
    for _ in range(100):
        dead.step(False)
    assert won.win_time == won.ticks / FPS
    assert dead.win_time is None


def test_tick_dead_counts_only_when_dead():
    """Кадр паузы засчитывается только мёртвой сессии."""
    session = Session(make_level())
    session.tick_dead()
    assert session.ticks == 0
    session.status = DEAD
    session.tick_dead()
    assert session.ticks == 1


def test_time_accumulates_across_deaths():
    """Время прохождения включает попытки до смерти и паузы после них."""
    session = Session(spike_level())
    for _ in range(100):
        session.step(False)
    at_death = session.ticks
    for _ in range(5):
        session.tick_dead()
    session.restart()
    for _ in range(10):
        session.step(False)
    assert session.ticks == at_death + 5 + 10
