"""Topology canvas for device placement and connections."""

from tkinter import Canvas

import customtkinter as ctk

from cisco_gui.models.topology import Connection, Device, DeviceType, Position

DEVICE_COLORS = {
    DeviceType.ROUTER: "#2E86C1",
    DeviceType.SWITCH: "#27AE60",
    DeviceType.PC: "#F39C12",
    DeviceType.FIREWALL: "#E74C3C",
}

DEVICE_ICONS = {
    DeviceType.ROUTER: "⬟",
    DeviceType.SWITCH: "▢",
    DeviceType.PC: "⬜",
    DeviceType.FIREWALL: "⬡",
}

DEVICE_SIZE = 80


class TopologyCanvas(ctk.CTkFrame):
    """Canvas for drawing network topology."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.device_widgets: dict[str, DeviceWidget] = {}
        self.connection_lines: list[int] = []

        # Canvas with scrollbars
        self.canvas_frame = ctk.CTkFrame(self)
        self.canvas_frame.pack(fill="both", expand=True)

        h_scroll = ctk.CTkScrollbar(self.canvas_frame, orientation="horizontal")
        h_scroll.pack(side="bottom", fill="x")

        v_scroll = ctk.CTkScrollbar(self.canvas_frame, orientation="vertical")
        v_scroll.pack(side="right", fill="y")

        self.canvas = Canvas(
            self.canvas_frame,
            bg="#1a1a2e",
            highlightthickness=0,
            xscrollcommand=h_scroll.set,
            yscrollcommand=v_scroll.set,
        )
        self.canvas.pack(fill="both", expand=True)

        h_scroll.configure(command=self.canvas.xview)
        v_scroll.configure(command=self.canvas.yview)

        # Bind events
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)

        # Drag state
        self.drag_widget: DeviceWidget | None = None
        self.drag_start_x = 0
        self.drag_start_y = 0

        # Grid
        self._draw_grid()

    def _draw_grid(self):
        """Draw background grid covering full scrollable area."""
        self.canvas.delete("grid")
        # Use a large fixed canvas size for grid coverage
        # The canvas scrollregion will be updated when devices are added
        width = 5000
        height = 5000

        for x in range(0, width, 50):
            self.canvas.create_line(x, 0, x, height, fill="#2a2a4a", tags="grid")
        for y in range(0, height, 50):
            self.canvas.create_line(0, y, width, y, fill="#2a2a4a", tags="grid")
        # Set scrollregion to cover the full grid
        self.canvas.configure(scrollregion=(0, 0, width, height))

    def add_device(self, device: Device):
        """Add a device widget to the canvas."""
        widget = DeviceWidget(self.canvas, device, self.app)
        self.device_widgets[device.id] = widget
        widget.place(device.position.x, device.position.y)

    def draw_connection(self, connection: Connection):
        """Draw a connection line between two devices."""
        from_widget = self.device_widgets.get(connection.from_device)
        to_widget = self.device_widgets.get(connection.to_device)

        if not from_widget or not to_widget:
            return

        x1, y1 = from_widget.get_center()
        x2, y2 = to_widget.get_center()

        # Find connection points on device edges
        x1, y1 = self._get_connection_point(from_widget, x2, y2)
        x2, y2 = self._get_connection_point(to_widget, x1, y1)

        line_id = self.canvas.create_line(
            x1, y1, x2, y2, fill="#888888", width=2, dash=(5, 3), tags=("connection", connection.id)
        )
        self.connection_lines.append(line_id)

        # Add interface labels
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2
        self.canvas.create_text(
            mid_x,
            mid_y - 10,
            text=f"{connection.from_interface} — {connection.to_interface}",
            fill="#aaaaaa",
            font=("Arial", 8),
            tags=("connection", connection.id),
        )

    def _get_connection_point(
        self, widget: "DeviceWidget", target_x: float, target_y: float
    ) -> tuple:
        """Calculate connection point on device edge."""
        cx, cy = widget.get_center()
        hw = DEVICE_SIZE / 2
        hh = DEVICE_SIZE / 2

        dx = target_x - cx
        dy = target_y - cy

        if abs(dx) > abs(dy):
            # Connect from left or right
            if dx > 0:
                return cx + hw, cy
            else:
                return cx - hw, cy
        else:
            # Connect from top or bottom
            if dy > 0:
                return cx, cy + hh
            else:
                return cx, cy - hh

    def redraw(self):
        """Redraw all devices and connections."""
        self.canvas.delete("all")
        self._draw_grid()
        self.device_widgets.clear()
        self.connection_lines.clear()

        for device in self.app.topology.devices:
            self.add_device(device)

        for connection in self.app.topology.connections:
            self.draw_connection(connection)

    def _on_canvas_click(self, event):
        """Handle canvas click (deselect)."""
        # Convert to canvas coordinates
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)

        # Check if clicked on empty space
        clicked_widget = None
        for widget in self.device_widgets.values():
            if widget.contains_point(x, y):
                clicked_widget = widget
                break

        if not clicked_widget:
            self.app.selected_device = None
            self.app.config_panel.clear()
            self.app.status_var.set("Ready")

    def _on_drag(self, event):
        """Handle drag of device widget."""
        if self.drag_widget:
            x = self.canvas.canvasx(event.x)
            y = self.canvas.canvasy(event.y)

            new_x = x - self.drag_start_x
            new_y = y - self.drag_start_y

            self.drag_widget.place(new_x, new_y)

    def _on_release(self, event):
        """Handle drag release."""
        if self.drag_widget:
            # Update device position in model (create new Position instance)
            device = self.drag_widget.device
            device.position = Position(x=self.drag_widget.x, y=self.drag_widget.y)

            # Redraw connections
            self._redraw_connections_for_device(device)

            self.drag_widget = None

    def _redraw_connections_for_device(self, device: Device):
        """Redraw connections for a specific device."""
        # Remove old connection lines for this device
        self.canvas.delete("connection")

        # Redraw all connections
        for connection in self.app.topology.connections:
            self.draw_connection(connection)


class DeviceWidget:
    """Visual representation of a device on the canvas."""

    def __init__(self, canvas: Canvas, device: Device, app):
        self.canvas = canvas
        self.device = device
        self.app = app
        self.x = device.position.x
        self.y = device.position.y
        self.selected = False

        self._create_widget()

    def _create_widget(self):
        """Create the visual elements."""
        color = DEVICE_COLORS.get(self.device.type, "#888888")
        icon = DEVICE_ICONS.get(self.device.type, "?")

        # Main rectangle
        self.rect_id = self.canvas.create_rectangle(
            self.x,
            self.y,
            self.x + DEVICE_SIZE,
            self.y + DEVICE_SIZE,
            fill=color,
            outline="#ffffff",
            width=2,
            tags=("device", self.device.id),
        )

        # Icon
        self.icon_id = self.canvas.create_text(
            self.x + DEVICE_SIZE // 2,
            self.y + 20,
            text=icon,
            fill="white",
            font=("Arial", 24),
            tags=("device", self.device.id),
        )

        # Name
        self.name_id = self.canvas.create_text(
            self.x + DEVICE_SIZE // 2,
            self.y + DEVICE_SIZE - 15,
            text=self.device.name,
            fill="white",
            font=("Arial", 10, "bold"),
            tags=("device", self.device.id),
        )

        # Type label
        self.type_id = self.canvas.create_text(
            self.x + DEVICE_SIZE // 2,
            self.y + 45,
            text=self.device.type.value.upper(),
            fill="#cccccc",
            font=("Arial", 8),
            tags=("device", self.device.id),
        )

        # Bind events
        for item_id in [self.rect_id, self.icon_id, self.name_id, self.type_id]:
            self.canvas.tag_bind(item_id, "<Button-1>", self._on_click)
            self.canvas.tag_bind(item_id, "<B1-Motion>", self._on_drag)
            self.canvas.tag_bind(item_id, "<ButtonRelease-1>", self._on_release)
            self.canvas.tag_bind(item_id, "<Double-Button-1>", self._on_double_click)

    def _on_click(self, event):
        """Handle click on device."""
        self.app._on_device_click(self.device)
        self.app._on_device_select(self.device)
        self.set_selected(True)

        # Start drag
        self.app.canvas.drag_widget = self
        self.app.canvas.drag_start_x = event.x - self.x
        self.app.canvas.drag_start_y = event.y - self.y

    def _on_drag(self, event):
        """Handle drag."""
        if self.app.canvas.drag_widget == self:
            x = self.app.canvas.canvas.canvasx(event.x)
            y = self.app.canvas.canvas.canvasy(event.y)
            new_x = x - self.app.canvas.drag_start_x
            new_y = y - self.app.canvas.drag_start_y
            self.place(new_x, new_y)

    def _on_release(self, event):
        """Handle release."""
        if self.app.canvas.drag_widget == self:
            # Create new Position instance (frozen dataclass)
            self.device.position = Position(x=self.x, y=self.y)
            self.app.canvas._redraw_connections_for_device(self.device)
            self.app.canvas.drag_widget = None

    def _on_double_click(self, event):
        """Handle double-click - open config."""
        self.app._on_device_select(self.device)

    def place(self, x: float, y: float):
        """Move widget to new position."""
        dx = x - self.x
        dy = y - self.y
        self.x = x
        self.y = y

        for item_id in [self.rect_id, self.icon_id, self.name_id, self.type_id]:
            self.canvas.move(item_id, dx, dy)

    def get_center(self) -> tuple:
        """Get center coordinates."""
        return self.x + DEVICE_SIZE // 2, self.y + DEVICE_SIZE // 2

    def contains_point(self, x: float, y: float) -> bool:
        """Check if point is inside widget."""
        return self.x <= x <= self.x + DEVICE_SIZE and self.y <= y <= self.y + DEVICE_SIZE

    def set_selected(self, selected: bool):
        """Update selection visual state."""
        self.selected = selected
        outline = "#ffff00" if selected else "#ffffff"
        width = 3 if selected else 2
        self.canvas.itemconfig(self.rect_id, outline=outline, width=width)

    def update_name(self, name: str):
        """Update device name display."""
        self.device.name = name
        self.canvas.itemconfig(self.name_id, text=name)

    def destroy(self):
        """Remove widget from canvas."""
        for item_id in [self.rect_id, self.icon_id, self.name_id, self.type_id]:
            self.canvas.delete(item_id)
