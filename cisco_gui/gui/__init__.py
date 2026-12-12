"""GUI package."""

import customtkinter as ctk

from ..main import CiscoGUI
from .canvas import TopologyCanvas
from .command_output import CommandOutput
from .config_panel import ConfigPanel


class ResizablePane(ctk.CTkFrame):
    """A pane with a draggable handle for resizing."""

    def __init__(self, parent, orientation="vertical", min_size=150, max_size=800, **kwargs):
        super().__init__(parent, **kwargs)
        self.orientation = orientation
        self.min_size = min_size
        self.max_size = max_size
        self.dragging = False

        handle_thickness = 4
        if orientation == "vertical":
            self.handle = ctk.CTkFrame(self, width=handle_thickness, cursor="sb_h_double_arrow")
            self.handle.pack(side="left", fill="y")
            self.handle.bind("<Button-1>", self._start_drag)
            self.handle.bind("<B1-Motion>", self._on_drag)
            self.handle.bind("<ButtonRelease-1>", self._stop_drag)
            self.content = ctk.CTkFrame(self)
            self.content.pack(side="left", fill="both", expand=True)
        else:
            self.handle = ctk.CTkFrame(self, height=handle_thickness, cursor="sb_v_double_arrow")
            self.handle.pack(side="top", fill="x")
            self.handle.bind("<Button-1>", self._start_drag)
            self.handle.bind("<B1-Motion>", self._on_drag)
            self.handle.bind("<ButtonRelease-1>", self._stop_drag)
            self.content = ctk.CTkFrame(self)
            self.content.pack(side="top", fill="both", expand=True)

    def _start_drag(self, event):
        self.dragging = True
        self.drag_start = event.x if self.orientation == "vertical" else event.y
        self.start_width = (
            self.winfo_width() if self.orientation == "vertical" else self.winfo_height()
        )

    def _on_drag(self, event):
        if not self.dragging:
            return
        delta = (
            (event.x - self.drag_start)
            if self.orientation == "vertical"
            else (event.y - self.drag_start)
        )
        new_size = max(self.min_size, min(self.max_size, self.start_width + delta))
        if self.orientation == "vertical":
            self.configure(width=new_size)
        else:
            self.configure(height=new_size)

    def _stop_drag(self, event):
        self.dragging = False

    def get_size(self):
        return self.winfo_width() if self.orientation == "vertical" else self.winfo_height()


class AccordionSection(ctk.CTkFrame):
    """Collapsible section with chevron toggle."""

    def __init__(self, parent, title, expanded=True, **kwargs):
        super().__init__(parent, **kwargs)
        self.expanded = expanded
        self.title = title

        self.header = ctk.CTkFrame(self, fg_color="transparent")
        self.header.pack(fill="x", padx=8, pady=4)

        self.chevron = ctk.CTkButton(
            self.header,
            text="▼" if expanded else "▶",
            width=24,
            height=24,
            fg_color="transparent",
            hover_color="#292e42",
            command=self._toggle,
        )
        self.chevron.pack(side="left", padx=(0, 8))

        self.title_label = ctk.CTkLabel(self.header, text=title, font=("Segoe UI", 12, "bold"))
        self.title_label.pack(side="left")

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        if expanded:
            self.content.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    def _toggle(self):
        self.expanded = not self.expanded
        self.chevron.configure(text="▼" if self.expanded else "▶")
        if self.expanded:
            self.content.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        else:
            self.content.pack_forget()

    def add_widget(self, widget):
        widget.pack(in_=self.content, fill="x", pady=2)

    def get_state(self):
        return {"expanded": self.expanded}

    def set_state(self, state):
        if state.get("expanded") != self.expanded:
            self._toggle()


__all__ = [
    "CiscoGUI",
    "TopologyCanvas",
    "ConfigPanel",
    "CommandOutput",
    "ResizablePane",
    "AccordionSection",
]
