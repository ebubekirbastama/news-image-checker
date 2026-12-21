"""Desktop entry point with local diagnostic logging."""
from pathlib import Path
import logging
import os
import sys
import traceback


def log_directory() -> Path:
    if os.name == "nt":
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "NewsImageChecker"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / "NewsImageChecker"
    return Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local" / "state")) / "news-image-checker"


def launch() -> int:
    log_dir = log_directory()
    log_path = log_dir / "desktop.log"
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            filename=str(log_path), level=logging.WARNING, encoding="utf-8",
            format="%(asctime)s %(levelname)s %(message)s",
        )
    except OSError:
        pass
    try:
        from app import main
        return main()
    except Exception:
        message = traceback.format_exc()
        logging.error("Could not start the application:\n%s", message)
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                None, "Could not start the application.\n\n" + message[-2000:]
                + "\n\nLog: " + str(log_path), "News Image Checker", 0x10,
            )
        else:
            print(message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(launch())
