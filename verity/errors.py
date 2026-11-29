"""Собственные исключения проекта."""


class InvalidLevelError(Exception):
    """Файл уровня не читается или имеет неверный формат."""


class SaveFileError(Exception):
    """Файл сохранения не читается или не записывается."""


class GameError(Exception):
    """Не удалось запустить окно игры или pygame."""
