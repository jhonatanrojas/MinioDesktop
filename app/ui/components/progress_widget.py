"""
progress_widget.py
Combined progress bar + percentage label widget.
Thread-safe via ThreadDispatcher injection.
"""
import customtkinter as ctk

from app.utils.thread_dispatcher import ThreadDispatcher


class ProgressWidget(ctk.CTkFrame):
    """
    Displays upload progress as a bar + numeric percentage.

    All public update methods are thread-safe.
    """

    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        dispatcher: ThreadDispatcher,
        **kwargs,
    ) -> None:
        super().__init__(parent, fg_color="transparent", **kwargs)
        self._dispatcher = dispatcher
        self._build()

    # ------------------------------------------------------------------ #
    #  Public API (thread-safe)                                            #
    # ------------------------------------------------------------------ #

    def update_progress(self, value: float, status: str = "") -> None:
        """
        Update bar and label. value must be in [0.0, 1.0].
        Safe to call from any thread.
        """
        self._dispatcher.dispatch(lambda v=value, s=status: self._update_ui(v, s))

    def reset(self, message: str = "Listo") -> None:
        """Reset bar to 0 and update status label. Thread-safe."""
        self._dispatcher.dispatch(lambda m=message: self._reset_ui(m))

    def set_indeterminate(self, active: bool) -> None:
        """Toggle indeterminate (pulsing) mode. Thread-safe."""
        self._dispatcher.dispatch(lambda a=active: self._set_indeterminate_ui(a))

    # ------------------------------------------------------------------ #
    #  Build                                                               #
    # ------------------------------------------------------------------ #

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        # Row 0: status label + percentage
        self._status_label = ctk.CTkLabel(
            self, text="Listo", anchor="w", text_color="#8899aa"
        )
        self._status_label.grid(row=0, column=0, sticky="w", padx=4, pady=(4, 0))

        self._pct_label = ctk.CTkLabel(
            self, text="0%", anchor="e", font=ctk.CTkFont(weight="bold")
        )
        self._pct_label.grid(row=0, column=1, sticky="e", padx=4, pady=(4, 0))

        # Row 1: progress bar
        self._bar = ctk.CTkProgressBar(self, height=14)
        self._bar.set(0)
        self._bar.grid(row=1, column=0, columnspan=2, sticky="ew", padx=4, pady=(2, 4))

    # ------------------------------------------------------------------ #
    #  Internal (main-thread only)                                         #
    # ------------------------------------------------------------------ #

    def _update_ui(self, value: float, status: str) -> None:
        self._bar.configure(mode="determinate")
        self._bar.set(value)
        self._pct_label.configure(text=f"{int(value * 100)}%")
        if status:
            self._status_label.configure(text=status)

    def _reset_ui(self, message: str) -> None:
        self._bar.configure(mode="determinate")
        self._bar.set(0)
        self._pct_label.configure(text="0%")
        self._status_label.configure(text=message)

    def _set_indeterminate_ui(self, active: bool) -> None:
        if active:
            self._bar.configure(mode="indeterminate")
            self._bar.start()
        else:
            self._bar.stop()
            self._bar.configure(mode="determinate")
