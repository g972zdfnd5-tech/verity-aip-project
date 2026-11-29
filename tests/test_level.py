"""Тесты загрузки уровня."""
from pathlib import Path

import pytest

from verity.errors import InvalidLevelError
from verity.level import (is_finished, load_level,
                          progress_percent, validate_level)

LEVEL = Path(__file__).parent.parent / "levels" / "level_map.json"


def test_load_real_level():
    """Настоящий уровень загружается."""
    level = load_level(LEVEL)
    assert level["height"] == 16.0
    assert level["solids"] and level["spikes"]


def test_missing_file():
    """Нет файла - исключение."""
    with pytest.raises(InvalidLevelError):
        load_level("no/such/file.json")


def test_broken_json(tmp_path):
    """Не JSON - исключение."""
    bad = tmp_path / "bad.json"
    bad.write_text("{oops", encoding="utf-8")
    with pytest.raises(InvalidLevelError):
        load_level(bad)


def test_missing_key(tmp_path):
    """Нет обязательного поля - исключение."""
    bad = tmp_path / "bad.json"
    bad.write_text('{"length": 10}', encoding="utf-8")
    with pytest.raises(InvalidLevelError):
        load_level(bad)


def test_progress_middle():
    """Половина пути - 50 процентов."""
    assert progress_percent(5, 10) == 50


def test_progress_is_clamped():
    """Прогресс не выходит за 0..100."""
    assert progress_percent(-3, 10) == 0
    assert progress_percent(30, 10) == 100


def test_progress_bad_length():
    """Нулевая длина - ошибка."""
    with pytest.raises(ValueError):
        progress_percent(1, 0)


def test_is_finished():
    """Финиш достигнут только на линии и дальше."""
    assert is_finished(10, 10)
    assert not is_finished(9.9, 10)


def good_level():
    """Минимально верный уровень."""
    return {"length": 10, "height": 5, "start": {"x": 0, "y": 4},
            "finish": {"x": 9}, "solids": [[1, 1, 2, 1]],
            "spikes": [{"rect": [4, 4, 1, 1], "dir": "up"}]}


def test_validate_good_level():
    """Верный уровень проходит проверку."""
    validate_level(good_level())


@pytest.mark.parametrize("change", [
    {"length": -5},
    {"height": "много"},
    {"start": {"x": 0}},
    {"finish": {"x": 99}},
    {"start": {"x": 0, "y": 50}},
    {"solids": [[1, 1, 0, 1]]},
    {"solids": [[1, 1, 1]]},
    {"solids": "нет"},
    {"spikes": [{"rect": [1, 1, 1, 1], "dir": "wall"}]},
    {"spikes": [{"dir": "up"}]},
    {"spikes": ["шип"]},
])
def test_validate_bad_level(change):
    """Каждое нарушение формата даёт InvalidLevelError."""
    data = good_level()
    data.update(change)
    with pytest.raises(InvalidLevelError):
        validate_level(data)


def test_validate_not_a_dict():
    """Не объект JSON - ошибка."""
    with pytest.raises(InvalidLevelError):
        validate_level([1, 2, 3])


def test_not_utf8_level(tmp_path):
    """Файл не в UTF-8 - InvalidLevelError, а не трассировка."""
    bad = tmp_path / "bad.json"
    bad.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(InvalidLevelError):
        load_level(bad)
