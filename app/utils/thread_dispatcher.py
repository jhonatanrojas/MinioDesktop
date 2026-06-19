"""
thread_dispatcher.py
Centralised mechanism for safely dispatching UI updates from background threads
to the Tkinter main thread via a queue polled with root.after().
"""
import queue
from typing import Callable

import customtkinter as ctk


class ThreadDispatcher:
    """
    Any background thread calls dispatcher.dispatch(fn) to schedule
    fn() on the Tkinter event loop without race conditions.

    Usage:
        dispatcher = ThreadDispatcher(root)
        # From any thread:
        dispatcher.dispatch(lambda: label.configure(text="done"))
    """

    def __init__(self, root: ctk.CTk, poll_interval_ms: int = 50) -> None:
        self._root = root
        self._queue: queue.Queue[Callable] = queue.Queue()
        self._interval = poll_interval_ms
        self._poll()

    def dispatch(self, fn: Callable) -> None:
        """Thread-safe: enqueue a callable to run on the main thread."""
        self._queue.put_nowait(fn)

    # ------------------------------------------------------------------ #
    #  Internal                                                            #
    # ------------------------------------------------------------------ #

    def _poll(self) -> None:
        """Drain all queued callables then re-schedule self."""
        try:
            while True:
                fn = self._queue.get_nowait()
                fn()
        except queue.Empty:
            pass
        self._root.after(self._interval, self._poll)
