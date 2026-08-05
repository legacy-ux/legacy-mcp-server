class LegacyHubError(RuntimeError):
    """Safe, business-readable error returned by Legacy Hub."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code

