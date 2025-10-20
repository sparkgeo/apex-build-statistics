import threading
import time
from contextlib import contextmanager

from rich.console import Console

console = Console(stderr=True)


def _spinner_worker(stop_event: threading.Event, text: str, spinner: str) -> None:
    with console.status(text, spinner=spinner):
        while not stop_event.is_set():
            time.sleep(0.1)

    console.print(f"[green]✓[/green] {text}")


@contextmanager
def background_spinner(text="Working…", spinner="dots"):
    stop = threading.Event()
    t = threading.Thread(
        target=_spinner_worker, args=(stop, text, spinner), daemon=True
    )
    t.start()
    try:
        yield
    finally:
        stop.set()
        t.join()
