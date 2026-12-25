class DomainError(Exception):
    """Business-rule failure. Mapped to {"error": {"code", "message"}} by main.py."""

    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
