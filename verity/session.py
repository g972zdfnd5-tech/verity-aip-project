"""Игровая сессия: состояние партии без pygame.

Логика рассчитана на FPS кадров в секунду: по числу кадров считается
время прохождения. Время общее: оно идёт с начала партии через все
смерти и паузы после них и останавливается только на финише.
"""
from verity.level import is_finished, progress_percent
from verity.physics import Player, flip_gravity, hits_spike, move_player

RUNNING, DEAD, WON = "running", "dead", "won"
FPS = 60


class Session:
    """Одна партия на уровне: игрок, статус, смерти и время.

    Attributes:
        level: Словарь уровня.
        player: Текущее состояние игрока.
        deaths: Сколько раз игрок погиб за эту партию.
        ticks: Сколько кадров прошло с начала партии (со смертями).
        status: RUNNING, DEAD или WON.
        best: Лучший процент прохождения за все попытки.
        win_time: Общее время прохождения в секундах (None, пока
            игрок не победил).
    """

    def __init__(self, level, best=0.0):
        """Создаёт партию.

        Args:
            level: Словарь уровня.
            best: Лучший процент прохождения из прошлых запусков.
        """
        self.level = level
        self.deaths = 0
        self.ticks = 0
        self.best = best
        self.win_time = None
        self.status = RUNNING
        self.player = self._new_player()

    def _new_player(self):
        """Создаёт игрока на старте.

        Returns:
            Новый Player.
        """
        start = self.level["start"]
        return Player(x=start["x"], y=start["y"])

    def restart(self):
        """Начинает новую попытку после смерти (время не обнуляется)."""
        self.status = RUNNING
        self.player = self._new_player()

    def progress(self):
        """Возвращает текущий процент прохождения.

        Returns:
            Число от 0 до 100.
        """
        return progress_percent(self.player.x, self.level["length"])

    def elapsed(self):
        """Возвращает общее время партии.

        Returns:
            Секунды с начала партии, включая смерти и паузы после них
            (останавливается только после победы).
        """
        return self.ticks / FPS

    def tick_dead(self):
        """Засчитывает кадр паузы после смерти в общее время."""
        if self.status == DEAD:
            self.ticks += 1

    def step(self, flip):
        """Делает один кадр логики.

        Args:
            flip: Нажат ли пробел в этом кадре.
        """
        if self.status != RUNNING:
            return
        self.ticks += 1
        if flip:
            flip_gravity(self.player)
        move_player(self.player, self.level["solids"], self.level["height"])
        self.best = max(self.best, self.progress())
        if not self.player.alive or hits_spike(self.player,
                                               self.level["spikes"]):
            self.status = DEAD
            self.deaths += 1
        elif is_finished(self.player.x, self.level["finish"]["x"]):
            self.status = WON
            self.win_time = self.elapsed()
