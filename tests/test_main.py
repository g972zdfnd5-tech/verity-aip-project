"""Тесты точки входа (без запуска окна)."""
import sys
from pathlib import Path

import pytest

import main as entry
from main import build_parser, load_game_runner, main
from verity.errors import GameError
from verity.session import Session
from verity.storage import load_stats

LEVEL = Path(__file__).parent.parent / "levels" / "level_map.json"


def fake_runner(deaths, best, win_time=None):
    """Подменяет окно игры: сразу возвращает готовую сессию."""
    def run(level, stats):
        session = Session(level, stats["best"])
        session.deaths, session.best = deaths, best
        session.win_time = win_time
        return session
    return lambda: run


def args_for(save):
    """Аргументы командной строки с настоящим уровнем."""
    return ["--level-file", str(LEVEL), "--save-file", str(save)]


def test_parser_defaults():
    """Значения путей по умолчанию."""
    args = build_parser().parse_args([])
    assert args.level_file == "levels/level_map.json"
    assert args.save_file == "data/best.json"


def test_parser_custom_paths():
    """Пути можно задать при запуске."""
    args = build_parser().parse_args(
        ["--level-file", "x.json", "--save-file", "y.json"])
    assert args.level_file == "x.json" and args.save_file == "y.json"


def test_bad_level_returns_one():
    """Нет файла уровня - код выхода 1, без трассировки."""
    assert main(["--level-file", "no/such.json"]) == 1


def test_bad_save_returns_one(tmp_path):
    """Повреждённый файл сохранения - код выхода 1."""
    save = tmp_path / "best.json"
    save.write_text("{oops", encoding="utf-8")
    assert main(args_for(save)) == 1


def test_not_utf8_save_returns_one(tmp_path):
    """Файл сохранения не в UTF-8 - код выхода 1."""
    save = tmp_path / "best.json"
    save.write_bytes(b"\xff\xfe\x00")
    assert main(args_for(save)) == 1


def test_success_saves_stats(tmp_path, monkeypatch):
    """После игры смерти и прогресс попадают в файл."""
    save = tmp_path / "best.json"
    monkeypatch.setattr(entry, "load_game_runner",
                        fake_runner(2, 55.0, 41.5))
    assert main(args_for(save)) == 0
    assert load_stats(save) == {"best": 55.0, "deaths": 2,
                                "best_time": 41.5}


def test_stats_accumulate_between_runs(tmp_path, monkeypatch):
    """Смерти суммируются между запусками."""
    save = tmp_path / "best.json"
    monkeypatch.setattr(entry, "load_game_runner", fake_runner(2, 55.0))
    main(args_for(save))
    monkeypatch.setattr(entry, "load_game_runner", fake_runner(3, 20.0))
    main(args_for(save))
    assert load_stats(save)["deaths"] == 5
    assert load_stats(save)["best"] == 55.0


def test_unchanged_stats_not_written(tmp_path, monkeypatch):
    """Если ничего не изменилось, файл не создаётся."""
    save = tmp_path / "best.json"
    monkeypatch.setattr(entry, "load_game_runner", fake_runner(0, 0.0))
    assert main(args_for(save)) == 0
    assert not save.exists()


def test_game_error_returns_one(tmp_path, monkeypatch):
    """Ошибка окна - код выхода 1, без трассировки."""
    def broken():
        raise GameError("нет окна")
    monkeypatch.setattr(entry, "load_game_runner", broken)
    assert main(args_for(tmp_path / "best.json")) == 1


def test_missing_pygame_gives_game_error(monkeypatch):
    """Без pygame load_game_runner бросает GameError."""
    monkeypatch.delitem(sys.modules, "verity.game", raising=False)
    monkeypatch.setitem(sys.modules, "pygame", None)
    with pytest.raises(GameError):
        load_game_runner()
