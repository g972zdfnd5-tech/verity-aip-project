"""Тесты сохранения статистики."""
import pytest

from verity.errors import SaveFileError
from verity.storage import (default_stats, load_stats, merge_stats,
                            normalize_stats, save_stats)

STATS = {"best": 30.0, "deaths": 2, "best_time": 50.0}


def test_missing_file_gives_defaults(tmp_path):
    """Нет файла - пустая статистика."""
    assert load_stats(tmp_path / "none.json") == default_stats()


def test_save_and_load(tmp_path):
    """Записанная статистика читается обратно."""
    path = tmp_path / "best.json"
    stats = {"best": 42.5, "deaths": 3, "best_time": 38.25}
    save_stats(path, stats)
    assert load_stats(path) == stats


def test_save_creates_folder(tmp_path):
    """Недостающие папки создаются."""
    path = tmp_path / "a" / "b" / "best.json"
    save_stats(path, STATS)
    assert path.exists()


def test_missing_stat_field(tmp_path):
    """В файле нет одного из полей - исключение."""
    path = tmp_path / "best.json"
    path.write_text('{"best": 42}', encoding="utf-8")
    with pytest.raises(SaveFileError):
        load_stats(path)


def test_broken_json(tmp_path):
    """Не JSON - исключение."""
    path = tmp_path / "best.json"
    path.write_text("{oops", encoding="utf-8")
    with pytest.raises(SaveFileError):
        load_stats(path)


def test_not_utf8(tmp_path):
    """Файл не в UTF-8 - исключение, а не трассировка."""
    path = tmp_path / "best.json"
    path.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(SaveFileError):
        load_stats(path)


def test_missing_field(tmp_path):
    """Нет поля best - исключение."""
    path = tmp_path / "best.json"
    path.write_text("{}", encoding="utf-8")
    with pytest.raises(SaveFileError):
        load_stats(path)


def test_out_of_range_on_load(tmp_path):
    """best вне 0..100 - исключение."""
    path = tmp_path / "best.json"
    path.write_text('{"best": 150, "deaths": 0, "best_time": null}',
                    encoding="utf-8")
    with pytest.raises(SaveFileError):
        load_stats(path)


def test_normalize_converts_types():
    """Числа приводятся к float, смерти остаются целыми."""
    stats = {"best": 5, "deaths": 2, "best_time": 40}
    result = normalize_stats(stats)
    assert result == {"best": 5.0, "deaths": 2, "best_time": 40.0}
    assert isinstance(result["best"], float)


@pytest.mark.parametrize("change", [
    {"best": "много"}, {"best": True}, {"best": -1}, {"best": 101},
    {"deaths": -1}, {"deaths": 1.5}, {"deaths": True},
    {"best_time": 0}, {"best_time": "быстро"},
    {"best_time": float("inf")},
])
def test_normalize_bad_values(change):
    """Каждое неверное значение даёт SaveFileError."""
    with pytest.raises(SaveFileError):
        normalize_stats({**default_stats(), **change})


@pytest.mark.parametrize("key", ["best", "deaths", "best_time"])
def test_normalize_missing_key(key):
    """Без любого из трёх полей - SaveFileError."""
    stats = default_stats()
    del stats[key]
    with pytest.raises(SaveFileError):
        normalize_stats(stats)


@pytest.mark.parametrize("stats", [{}, [1, 2], "best", None])
def test_normalize_not_a_stats_object(stats):
    """Не объект со статистикой - SaveFileError."""
    with pytest.raises(SaveFileError):
        normalize_stats(stats)


def test_save_bad_stats(tmp_path):
    """Нельзя сохранить неверную статистику."""
    with pytest.raises(SaveFileError):
        save_stats(tmp_path / "best.json", {**STATS, "best": 101})
    assert not (tmp_path / "best.json").exists()


def test_save_to_directory_fails(tmp_path):
    """Запись в папку вместо файла - исключение."""
    with pytest.raises(SaveFileError):
        save_stats(tmp_path, STATS)


def test_merge_improves_everything():
    """Прогресс, время растут/падают, смерти суммируются."""
    merged = merge_stats(STATS, 45.0, 3, 40.0)
    assert merged == {"best": 45.0, "deaths": 5, "best_time": 40.0}


def test_merge_keeps_better_old_values():
    """Худший прогресс и медленное время старое не затирают."""
    merged = merge_stats(STATS, 10.0, 1, 90.0)
    assert merged == {"best": 30.0, "deaths": 3, "best_time": 50.0}


def test_merge_without_win_keeps_time():
    """Без победы best_time не меняется (в том числе остаётся None)."""
    assert merge_stats(default_stats(), 12.0, 1)["best_time"] is None
    assert merge_stats(STATS, 12.0, 1)["best_time"] == 50.0


def test_merge_does_not_change_input():
    """Исходный словарь остаётся прежним."""
    stats = dict(STATS)
    merge_stats(stats, 99.0, 5, 10.0)
    assert stats == STATS


def test_merge_bad_stats():
    """Неверная накопленная статистика - исключение."""
    with pytest.raises(SaveFileError):
        merge_stats({**STATS, "best": 500}, 1.0, 0)
