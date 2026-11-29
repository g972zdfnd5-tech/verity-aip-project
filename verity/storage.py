"""Сохранение статистики игрока (участник 2).

Файл хранит JSON вида ``{"best": 63.5, "deaths": 41, "best_time": 38.2}``:
лучший процент прохождения, всего смертей и лучшее время прохождения
в секундах (null, пока уровень не пройден). Все три поля обязательны.
"""
import json
import math
from pathlib import Path

from verity.errors import SaveFileError

STAT_KEYS = ("best", "deaths", "best_time")


def _is_number(value):
    """Проверяет, что значение - число (но не bool).

    Args:
        value: Проверяемое значение.

    Returns:
        True, если это int или float.
    """
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def default_stats():
    """Создаёт пустую статистику.

    Returns:
        Словарь с полями best, deaths и best_time.
    """
    return {"best": 0.0, "deaths": 0, "best_time": None}


def normalize_stats(stats, source="статистика"):
    """Проверяет статистику и приводит её к единому виду.

    Args:
        stats: Словарь с полями best, deaths и best_time.
        source: Название источника для текста ошибки.

    Returns:
        Новый словарь с полями best (float), deaths (int) и
        best_time (float или None).

    Raises:
        SaveFileError: Если поля отсутствуют или имеют неверный тип
            либо значение.
    """
    if not isinstance(stats, dict) or any(k not in stats for k in STAT_KEYS):
        raise SaveFileError(
            f"{source}: нужен объект с полями {', '.join(STAT_KEYS)}")
    best, deaths, best_time = (stats[key] for key in STAT_KEYS)
    if not _is_number(best) or not 0 <= best <= 100:
        raise SaveFileError(f"{source}: 'best' должно быть числом 0..100")
    if isinstance(deaths, bool) or not isinstance(deaths, int) or deaths < 0:
        raise SaveFileError(f"{source}: 'deaths' должно быть целым >= 0")
    if best_time is not None and (not _is_number(best_time)
                                  or not math.isfinite(best_time)
                                  or best_time <= 0):
        raise SaveFileError(
            f"{source}: 'best_time' должно быть числом > 0 или null")
    return {"best": float(best), "deaths": deaths,
            "best_time": None if best_time is None else float(best_time)}


def load_stats(path):
    """Читает статистику из файла.

    Args:
        path: Путь к файлу сохранения (str или Path).

    Returns:
        Словарь статистики (пустой, если файла ещё нет).

    Raises:
        SaveFileError: Если файл не читается, не в UTF-8 или повреждён.
    """
    path = Path(path)
    if not path.exists():
        return default_stats()
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except OSError as err:
        raise SaveFileError(f"Не удалось прочитать файл: {path}") from err
    except UnicodeDecodeError as err:
        raise SaveFileError(f"Файл не в кодировке UTF-8: {path}") from err
    except json.JSONDecodeError as err:
        raise SaveFileError(f"Файл сохранения повреждён: {path}") from err
    return normalize_stats(data, f"Файл {path}")


def save_stats(path, stats):
    """Записывает статистику в файл.

    Недостающие папки создаются автоматически.

    Args:
        path: Путь к файлу сохранения (str или Path).
        stats: Словарь статистики (см. normalize_stats).

    Raises:
        SaveFileError: Если статистика неверная или запись не удалась.
    """
    data = normalize_stats(stats)
    data["best"] = round(data["best"], 1)
    if data["best_time"] is not None:
        data["best_time"] = round(data["best_time"], 2)
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file)
    except OSError as err:
        raise SaveFileError(f"Не удалось записать файл: {path}") from err


def merge_stats(stats, best, deaths, win_time=None):
    """Добавляет результат одного запуска игры к статистике.

    Исходный словарь не изменяется.

    Args:
        stats: Накопленная статистика.
        best: Лучший процент прохождения за запуск.
        deaths: Число смертей за запуск.
        win_time: Время прохождения в секундах или None, если
            уровень не пройден.

    Returns:
        Новый словарь: максимум прогресса, сумма смертей и меньшее
        из времён прохождения.

    Raises:
        SaveFileError: Если накопленная статистика неверная.
    """
    merged = normalize_stats(stats)
    merged["best"] = max(merged["best"], float(best))
    merged["deaths"] += deaths
    if win_time is not None and (merged["best_time"] is None
                                 or win_time < merged["best_time"]):
        merged["best_time"] = float(win_time)
    return merged
