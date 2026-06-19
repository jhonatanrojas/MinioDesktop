"""
console_frame.py
Reusable read-only embedded console widget.
Thread-safe via ThreadDispatcher injection.
"""
import customtkinter as ctk

from app.utils.thread_dispatcher import ThreadDispatcher


class ConsoleFrame(ctk.CTkFrame):
    """
    A scrollable, read-only text console.

    All public methods are thread-safe when a ThreadDispatcher is provided.
    """

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        dispatcher: ThreadDispatcher,
        height: int = 180,
        **kwargs,
    ) -> None:
        super().__init__(parent, **kwargs)
        self._dispatcher = dispatcher
        self._build(height)

    # ------------------------------------------------------------------ #
    #  Public API (thread-safe)                                            #
    # ------------------------------------------------------------------ #

    def append(self, text: str) -> None:
        """Append a line to the console. Safe to call from any thread."""
        self._dispatcher.dispatch(lambda t=text: self._write(t))

    def clear(self) -> None:
        """Clear all console text. Safe to call from any thread."""
        self._dispatcher.dispatch(self._clear_ui)

    # ------------------------------------------------------------------ #
    #  Build                                                               #
    # ------------------------------------------------------------------ #

    def _build(self, height: int) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._textbox = ctk.CTkTextbox(
            self,
            state="disabled",
            font=("Consolas", 11),
            wrap="word",
            height=height,
            text_color="#a8d8a8",
            fg_color="#0d1117",
        )
        self._textbox.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)

    # ------------------------------------------------------------------ #
    #  Internal (main-thread only)                                         #
    # ------------------------------------------------------------------ #

    def _write(self, text: str) -> None:
        self._textbox.configure(state="normal")
        self._textbox.insert("end", text + "\n")
        self._textbox.configure(state="disabled")
        self._textbox.see("end")

    def _clear_ui(self) -> None:
        self._textbox.configure(state="normal")
        self._textbox.delete("1.0", "end")
        self._textbox.configure(state="disabled")
