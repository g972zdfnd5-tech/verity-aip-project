"""Точка входа: python main.py --level-file levels/level_map.json."""
import argparse
import sys
from pathlib import Path

from verity.errors import GameError, InvalidLevelError, SaveFileError
from verity.level import load_level
from verity.storage import load_stats, merge_stats, save_stats


def build_parser():
    """Создаёт разборщик аргументов командной строки.

    Returns:
        Настроенный ArgumentParser.
    """
    parser = argparse.ArgumentParser(description="Verity")
    parser.add_argument("--level-file", default="levels/level_map.json",
                        help="путь к файлу уровня (JSON)")
    parser.add_argument("--save-file", default="data/best.json",
                        help="путь к файлу со статистикой (JSON)")
    return parser


def load_game_runner():
    """Подключает окно игры (pygame подгружается только здесь).

    Returns:
        Функция run_game из verity.game.

    Raises:
        GameError: Если pygame не установлен.
    """
    try:
        from verity.game import run_game
    except ImportError as err:
        raise GameError(
            "Не установлен pygame: pip install -r requirements.txt") from err
    return run_game


def main(argv=None):
    """Запускает игру и сохраняет статистику.

    Args:
        argv: Список аргументов (по умолчанию sys.argv).

    Returns:
        Код выхода: 0 при успехе, 1 при ошибке.
    """
    args = build_parser().parse_args(argv)
    save_path = Path(args.save_file)
    try:
        level = load_level(Path(args.level_file))
        stats = load_stats(save_path)
        session = load_game_runner()(level, stats)
        new_stats = merge_stats(stats, session.best, session.deaths,
                                session.win_time)
        if new_stats != stats:
            save_stats(save_path, new_stats)
    except (InvalidLevelError, SaveFileError, GameError) as err:
        print(f"Ошибка: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
