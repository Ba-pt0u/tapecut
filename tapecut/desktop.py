"""Entry point of the packaged application: a window where possible, else the browser."""

import os
import sys
import threading
import webbrowser

from . import cli, config, server


def _log_to_file():
    """A windowed application has no console: keep its output readable."""
    if sys.stdout is None or sys.stderr is None or os.environ.get("TAPECUT_LOG"):
        path = os.environ.get("TAPECUT_LOG") or config.data_dir() / "tapecut.log"
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        sys.stdout = sys.stderr = open(path, "a", encoding="utf-8", buffering=1)


def _restore_library_path():
    """The bundle's libraries must not leak into the system browser we start."""
    if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
        original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
        if original is None:
            os.environ.pop("LD_LIBRARY_PATH", None)
        else:
            os.environ["LD_LIBRARY_PATH"] = original


def run(window: bool | None = None) -> int:
    app = server.Server(desktop=True)
    if window is None:
        window = sys.platform in ("win32", "darwin")
    if window:
        try:
            import webview
        except ImportError:
            window = False
    threading.Thread(target=app.serve_forever, daemon=True).start()
    print(f"tapecut is running at {app.url}", flush=True)
    try:
        if window:
            view = webview.create_window("tapecut", app.url, width=1200, height=850)
            app.on_quit = view.destroy
            webview.start()
        else:
            _restore_library_path()
            stop = threading.Event()
            app.on_quit = stop.set
            webbrowser.open(app.url)
            stop.wait()
    except KeyboardInterrupt:
        pass
    finally:
        app.shutdown()
        app.server_close()
    return 0


def main() -> int:
    _log_to_file()
    arguments = [a for a in sys.argv[1:] if not a.startswith("-psn")]  # macOS Finder
    return cli.main(arguments) if arguments else run()
