"""Entry point of Fly-in."""

import argparse
from pathlib import Path

from .simulation.runner import Application


class Main:
    """Use for entry point."""

    @staticmethod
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
            help="Path to the map file",
        )
        parser.add_argument(
            "--color",
            action="store_true",
            help="Display colored terminal output and summary metrics",
        )
        parser.add_argument(
            "--gui",
            action="store_true",
            help="Open the Pygame simulation visualizer",
        )
        parser.add_argument(
            "--stats",
            action="store_true",
            help="Print secondary simulation metrics after output",
        )
        return parser.parse_args()

    @staticmethod
    def run() -> int:
        """Run the Fly-in CLI entry point."""
        try:
            args: argparse.Namespace = Main.get_arguments()
            app = Application()
            app.run(
                args.map,
                color=args.color,
                gui=args.gui,
                stats=args.stats,
            )
            return 0
        except KeyboardInterrupt:
            from src.fly_in.utils import Console
            Console.warn(": Interrupted By User")
            return 1
        except Exception as error:
            from src.fly_in.utils import Console
            Console.err(f"Error: {error}")
            return 1


if __name__ == "__main__":
    raise SystemExit(Main.run())
