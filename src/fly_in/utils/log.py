"""Console logging utilities."""

from datetime import datetime
from typing import ClassVar


class Console:
    """Provide colored and formatted console logging."""

    RESET: ClassVar[str] = "\033[0m"
    BOLD: ClassVar[str] = "\033[1m"

    COLORS: ClassVar[dict[str, str]] = {
        "INFO": "\033[94m",
        "SUCCESS": "\033[92m",
        "WARNING": "\033[93m",
        "ERROR": "\033[91m",
        "DEBUG": "\033[90m",
    }

    @staticmethod
    def _log(level: str, message: object) -> None:
        """Display a formatted log message."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        color = Console.COLORS.get(level, Console.RESET)

        print(
            f"{Console.BOLD}[{timestamp}] "
            f"{color}[{level}]{Console.RESET} "
            f"{message}"
        )

    @staticmethod
    def log(message: object) -> None:
        """Display an informational message."""
        Console._log("INFO", message)

    @staticmethod
    def success(message: object) -> None:
        """Display a success message."""
        Console._log("SUCCESS", message)

    @staticmethod
    def warn(message: object) -> None:
        """Display a warning message."""
        Console._log("WARNING", message)

    @staticmethod
    def err(message: object) -> None:
        """Display an error message."""
        Console._log("ERROR", message)

    @staticmethod
    def debug(message: object) -> None:
        """Display a debug message."""
        Console._log("DEBUG", message)
