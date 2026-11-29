"""Загрузка и проверка уровня. Модуль не импортирует pygame (участник 2)."""
import json

from verity.errors import InvalidLevelError

REQUIRED_KEYS = ("length", "height", "start", "finish", "solids", "spikes")
DIRECTIONS = ("up", "down", "left", "right")


def _is_number(value):
    """Проверяет, что значение - число (но не bool).

    Args:
        value: Проверяемое значение.

    Returns:
        True, если это int или float.
    """
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_rect(rect, name):
    """Проверяет прямоугольник [x, y, w, h].

    Args:
        rect: Проверяемое значение.
        name: Название объекта для текста ошибки.

    Raises:
        InvalidLevelError: Если это не 4 числа или w, h не положительные.
    """
    if (not isinstance(rect, (list, tuple)) or len(rect) != 4
            or not all(_is_number(v) for v in rect)):
        raise InvalidLevelError(f"{name}: нужны 4 числа [x, y, w, h]")
    if rect[2] <= 0 or rect[3] <= 0:
        raise InvalidLevelError(f"{name}: ширина и высота должны быть > 0")


def _check_point(point, keys, name):
    """Проверяет объект с числовыми полями.

    Args:
        point: Проверяемое значение (ожидается словарь).
        keys: Названия обязательных числовых полей.
        name: Название объекта для текста ошибки.

    Raises:
        InvalidLevelError: Если поля отсутствуют или не числа.
    """
    if not isinstance(point, dict):
        raise InvalidLevelError(f"'{name}' должно быть объектом")
    for key in keys:
        if not _is_number(point.get(key)):
            raise InvalidLevelError(f"'{name}.{key}' должно быть числом")


def validate_level(data):
    """Проверяет формат уровня.

    Args:
        data: Словарь, прочитанный из JSON.

    Raises:
        InvalidLevelError: Если формат неверный: нет полей, неверные
            типы, значения вне границ или неизвестное направление шипов.
    """
    if not isinstance(data, dict):
        raise InvalidLevelError("Уровень должен быть объектом JSON")
    for key in REQUIRED_KEYS:
        if key not in data:
            raise InvalidLevelError(f"В уровне нет поля '{key}'")
    for key in ("length", "height"):
        if not _is_number(data[key]) or data[key] <= 0:
            raise InvalidLevelError(f"'{key}' должно быть числом > 0")
    _check_point(data["start"], ("x", "y"), "start")
    _check_point(data["finish"], ("x",), "finish")
    if not 0 <= data["start"]["x"] < data["finish"]["x"] <= data["length"]:
        raise InvalidLevelError("Нужно 0 <= start.x < finish.x <= length")
    if not 0 <= data["start"]["y"] <= data["height"]:
        raise InvalidLevelError("start.y должен лежать внутри уровня")
    if not isinstance(data["solids"], list):
        raise InvalidLevelError("'solids' должно быть списком")
    for i, rect in enumerate(data["solids"]):
        _check_rect(rect, f"solids[{i}]")
    if not isinstance(data["spikes"], list):
        raise InvalidLevelError("'spikes' должно быть списком")
    for i, spike in enumerate(data["spikes"]):
        if not isinstance(spike, dict):
            raise InvalidLevelError(f"spikes[{i}] должно быть объектом")
        _check_rect(spike.get("rect"), f"spikes[{i}].rect")
        if spike.get("dir") not in DIRECTIONS:
            raise InvalidLevelError(
                f"spikes[{i}].dir должно быть одним из {DIRECTIONS}")


def load_level(path):
    """Читает уровень из JSON-файла.

    Args:
        path: Путь к файлу уровня (str или Path).

    Returns:
        Словарь с полями уровня.

    Raises:
        InvalidLevelError: Если файл не читается или формат неверный.
    """
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except OSError as err:
        raise InvalidLevelError(f"Не удалось открыть файл: {path}") from err
    except UnicodeDecodeError as err:
        raise InvalidLevelError(
            f"Файл не в кодировке UTF-8: {path}") from err
    except json.JSONDecodeError as err:
        raise InvalidLevelError(f"Файл не является JSON: {path}") from err
    validate_level(data)
    return data


def progress_percent(player_x, length):
    """Считает процент прохождения уровня.

    Args:
        player_x: Позиция игрока по X.
        length: Длина уровня.

    Returns:
        Число от 0 до 100.

    Raises:
        ValueError: Если длина уровня не положительная.
    """
    if length <= 0:
        raise ValueError("Длина уровня должна быть положительной")
    return max(0.0, min(100.0, player_x / length * 100))


def is_finished(player_x, finish_x):
    """Проверяет, достиг ли игрок финиша.

    Args:
        player_x: Позиция игрока по X.
        finish_x: Координата финишной линии.

    Returns:
        True, если финиш достигнут.
    """
    return player_x >= finish_x
