"""Clear, user-facing errors. Never fail silently, never echo client data in logs."""


class ReconError(Exception):
    """Base class for all parser/reconciler errors."""


class FileFormatError(ReconError):
    """The file is empty, malformed, or not the expected schema."""


class WrongPeriodError(ReconError):
    """The file's return period does not match the selected period."""


class MissingColumnError(ReconError):
    """A required column is absent from a purchase register."""


class DuplicateRowError(ReconError):
    """An unexpected duplicate row was found."""


class InvalidValueError(ReconError):
    """A value is negative, non-numeric, or otherwise invalid."""
