"""Explicit failures in offline ERE data preparation and model selection."""


class EREDataError(ValueError):
    """A rejected dataset or model design; never a factual verdict."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
