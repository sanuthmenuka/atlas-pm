class AtlasPMError(Exception):
    """Base AtlasPM exception."""


class ConfirmRequiredError(AtlasPMError):
    """Raised when a write operation requires explicit confirmation."""
