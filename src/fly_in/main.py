"Entry point of Fly-in"
from .simulation.runner import Application


def main() -> int:
    try:
        app = Application()
        app.run()
        return 0
    except Exception as e:
        print(f"Erreur lors de l'exécution : {e}")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())