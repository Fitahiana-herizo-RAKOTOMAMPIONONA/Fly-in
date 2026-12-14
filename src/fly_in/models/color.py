"""Color model backed by Pydantic Color validation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
import warnings

from pydantic.color import Color as PydanticColor

from fly_in.utils.log import Console


DEFAULT_ZONE_COLOR = "#60A5FA"


@dataclass(frozen=True)
class ZoneColor:
    """Represent a validated zone color using Pydantic Color."""

    name: str
    rgb: tuple[int, int, int]
    hex_value: str
    is_default: bool = False

    @classmethod
    def _from_pydantic(
        cls,
        raw: str,
        is_default: bool = False,
    ) -> ZoneColor:
        """Build a ZoneColor instance by parsing with Pydantic Color."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            parsed = PydanticColor(raw)

        rgb_tuple = parsed.as_rgb_tuple(alpha=False)
        rgb: tuple[int, int, int] = (
            int(rgb_tuple[0]),
            int(rgb_tuple[1]),
            int(rgb_tuple[2]),
        )
        return cls(
            name=raw,
            rgb=rgb,
            hex_value=parsed.as_hex(),
            is_default=is_default,
        )

    @classmethod
    def from_value(
        cls,
        value: Optional[str],
        default: str = DEFAULT_ZONE_COLOR,
    ) -> ZoneColor:
        """
        Parse a color string via Pydantic Color.

        If the color is unrecognized, log a warning and return the default.
        """
        if value is None:
            return cls._from_pydantic(default, is_default=True)

        try:
            return cls._from_pydantic(value, is_default=False)
        except ValueError:
            Console.warn(
                f"Unknown color '{value}', using default color '{default}'."
            )
            return cls._from_pydantic(default, is_default=True)

    @property
    def ansi_fg(self) -> str:
        """Return the 24-bit ANSI foreground escape sequence for this color."""
        r, g, b = self.rgb
        return f"\033[38;2;{r};{g};{b}m"
