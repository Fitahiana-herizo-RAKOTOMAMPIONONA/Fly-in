"""Entry point of Fly-in."""

import argparse
from pathlib import Path

from .simulation.runner import Application


def get_arguments() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Fly-in - Drone routing simulator"
    )

    parser.add_argument(
        "map",
        type=Path,
        nargs="?",
        default=Path("maps/easy/01_linear_path.txt"),
        help="Path to the map file"
    )
    return parser.parse_args()


def main() -> int:
    """Use for the entry point of fly-in."""
    try:
        args: argparse.Namespace = get_arguments()
        app = Application()
        print(args.map)
        app.run(args.map)
        return 0
    except Exception as e:
        print(f"Erreur lors de l'exécution : {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
