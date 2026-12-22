"""Topology canvas for device placement and connections."""

import math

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

# Connection label layout
LABEL_OFFSET = 16          # perpendicular distance from the connection line
LABEL_FILL = "#aaaaaa"
LABEL_FONT = ("Arial", 8)
MAX_LABEL_STAGGER = 12     # max nudge iterations to separate overlapping labels

# Grid
GRID_SPACING = 50
# Padding around the outermost content inside the scrollregion
SCROLL_PADDING = 60
# Minimum scrollregion size so an empty canvas still shows a sane viewport
MIN_VIEW_WIDTH = 600
MIN_VIEW_HEIGHT = 400


class TopologyCanvas(ctk.CTkFrame):
    """Canvas for drawing network topology."""

    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.device_widgets: dict[str, DeviceWidget] = {}
        self.connection_lines: list[int] = []
        self.connection_labels: list[int] = []

        # Canvas with scrollbars. Scrollbars start hidden and are revealed
        # only when content is larger than the viewport.
        self.canvas_frame = ctk.CTkFrame(self)
        self.canvas_frame.pack(fill="both", expand=True)
        self.canvas_frame.grid_rowconfigure(0, weight=1)
        self.canvas_frame.grid_columnconfigure(0, weight=1)

        self.canvas = Canvas(
            self.canvas_frame,
            bg="#1a1b26",
            highlightthickness=0,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")

        self.h_scroll = ctk.CTkScrollbar(
            self.canvas_frame, orientation="horizontal", command=self.canvas.xview
        )
        self.v_scroll = ctk.CTkScrollbar(
            self.canvas_frame, orientation="vertical", command=self.canvas.yview
        )
        self.canvas.configure(xscrollcommand=self.h_scroll.set, yscrollcommand=self.v_scroll.set)
        # Scrollbars start hidden; revealed only when content exceeds the viewport
        self._h_scroll_shown = False
        self._v_scroll_shown = False

        # Bind events
        self.canvas.bind("<Button-1>", self._on_canvas_click)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Configure>", lambda _event: self._update_scrollbars())

        # Drag state
        self.drag_widget: DeviceWidget | None = None
        self.drag_start_x = 0
        self.drag_start_y = 0

        # Initial empty view
        self._fit_scrollregion_to_content()

    def _draw_grid(self, x1: float, y1: float, x2: float, y2: float) -> None:
        """Draw background grid covering the scrollable area, behind content."""
        self.canvas.delete("grid")
        start_x = int(math.floor(x1 / GRID_SPACING)) * GRID_SPACING
        start_y = int(math.floor(y1 / GRID_SPACING)) * GRID_SPACING
        end_x = int(math.ceil(x2 / GRID_SPACING)) * GRID_SPACING
        end_y = int(math.ceil(y2 / GRID_SPACING)) * GRID_SPACING

        for x in range(start_x, end_x + 1, GRID_SPACING):
            self.canvas.create_line(x, y1, x, y2, fill="#222436", tags="grid")
        for y in range(start_y, end_y + 1, GRID_SPACING):
            self.canvas.create_line(x1, y, x2, y, fill="#222436", tags="grid")
        self.canvas.tag_lower("grid")

    @staticmethod
    def _overlaps(a, b) -> bool:
        """True if two (x1, y1, x2, y2) boxes overlap."""
        return not (a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3])

    def _update_scrollbars(self):
        """Show each scrollbar only when content exceeds the canvas viewport."""
        self.canvas.update_idletasks()
        region = self.canvas.cget("scrollregion")
        if not region:
            return
        try:
            parts = [float(v) for v in region.split()]
            if len(parts) != 4:
                return
            _, _, region_w, region_h = parts
        except ValueError:
            return

        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        if canvas_w <= 1 or canvas_h <= 1:
            return

        need_x = region_w > canvas_w + 1
        need_y = region_h > canvas_h + 1

        if need_x and not self._h_scroll_shown:
            self.h_scroll.grid(row=1, column=0, sticky="ew")
            self._h_scroll_shown = True
        elif not need_x and self._h_scroll_shown:
            self.h_scroll.grid_remove()
            self._h_scroll_shown = False

        if need_y and not self._v_scroll_shown:
            self.v_scroll.grid(row=0, column=1, sticky="ns")
            self._v_scroll_shown = True
        elif not need_y and self._v_scroll_shown:
            self.v_scroll.grid_remove()
            self._v_scroll_shown = False

    def _fit_scrollregion_to_content(self):
        """Resize the scrollregion to fit all devices/labels plus padding,
        redraw the grid, and refresh scrollbar visibility."""
        padding = SCROLL_PADDING
        xs: list[float] = []
        ys: list[float] = []

        for widget in self.device_widgets.values():
            xs.extend([widget.x, widget.x + DEVICE_SIZE])
            ys.extend([widget.y, widget.y + DEVICE_SIZE])

        for label_id in self.connection_labels:
            bbox = self.canvas.bbox(label_id)
            if bbox:
                xs.extend([bbox[0], bbox[2]])
                ys.extend([bbox[1], bbox[3]])

        if xs:
            x1 = min(xs) - padding
            y1 = min(ys) - padding
            x2 = max(xs) + padding
            y2 = max(ys) + padding
        else:
            x1, y1 = 0.0, 0.0
            x2, y2 = float(MIN_VIEW_WIDTH), float(MIN_VIEW_HEIGHT)

        if x2 - x1 < MIN_VIEW_WIDTH:
            x2 = x1 + MIN_VIEW_WIDTH
        if y2 - y1 < MIN_VIEW_HEIGHT:
            y2 = y1 + MIN_VIEW_HEIGHT

        self.canvas.configure(scrollregion=(x1, y1, x2, y2))
        self._draw_grid(x1, y1, x2, y2)
        self.canvas.delete("hint")
        if not self.device_widgets:
            self.canvas.create_text(
                300, 200, tags="hint", fill="#c0caf5", justify="center", font=("Arial", 13),
                text="1. Add devices from the toolbar\n2. Connect them\n"
                     "3. Click a device to configure it\n4. Generate commands",
            )
        self._update_scrollbars()

    def add_device(self, device: Device):
        """Add a device widget to the canvas."""
        widget = DeviceWidget(self.canvas, device, self.app)
        self.device_widgets[device.id] = widget
        widget.place(device.position.x, device.position.y)
        self._fit_scrollregion_to_content()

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

        # Add interface label, offset off the line and clear of devices/other labels
        self._place_connection_label(connection, x1, y1, x2, y2)
        self._fit_scrollregion_to_content()

    def _place_connection_label(self, connection: Connection, x1, y1, x2, y2) -> None:
        """Draw the interface label offset off the connection line.

        The label sits on the left normal of the line so it does not collide
        with the connection or the device edge connection points, then is
        nudged until it no longer overlaps other labels or device boxes.
        """
        mid_x = (x1 + x2) / 2
        mid_y = (y1 + y2) / 2

        dx = x2 - x1
        dy = y2 - y1
        length = math.hypot(dx, dy)
        if length == 0:
            normal_x, normal_y = 0.0, 1.0
        else:
            ux, uy = dx / length, dy / length
            normal_x, normal_y = -uy, ux  # left normal

        label_x = mid_x + normal_x * LABEL_OFFSET
        label_y = mid_y + normal_y * LABEL_OFFSET

        label_id = self.canvas.create_text(
            label_x,
            label_y,
            text=f"{connection.from_interface} — {connection.to_interface}",
            fill=LABEL_FILL,
            font=LABEL_FONT,
            tags=("connection", connection.id),
        )
        self.connection_labels.append(label_id)
        self._separate_label(label_id, normal_x, normal_y)

    def _separate_label(self, label_id: int, normal_x: float, normal_y: float) -> None:
        """Nudge the label along the connection normal until it is clear."""
        step = LABEL_OFFSET
        for _ in range(MAX_LABEL_STAGGER * 2):
            bbox = self.canvas.bbox(label_id)
            if not bbox:
                return

            moved = False
            # Clear of any device box
            for widget in self.device_widgets.values():
                dev_box = (
                    widget.x,
                    widget.y,
                    widget.x + DEVICE_SIZE,
                    widget.y + DEVICE_SIZE,
                )
                if self._overlaps(bbox, dev_box):
                    self.canvas.move(label_id, normal_x * step, normal_y * step)
                    moved = True
                    break
            if moved:
                continue

            # Clear of other connection labels
            for other_id in self.connection_labels:
                if other_id == label_id:
                    continue
                other = self.canvas.bbox(other_id)
                if other and self._overlaps(bbox, other):
                    self.canvas.move(label_id, normal_x * step, normal_y * step)
                    moved = True
                    break
            if not moved:
                return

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
        self.device_widgets.clear()
        self.connection_lines.clear()
        self.connection_labels.clear()

        for device in self.app.topology.devices:
            self.add_device(device)

        for connection in self.app.topology.connections:
            self.draw_connection(connection)

        self._fit_scrollregion_to_content()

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
            fill="#24283b",
            outline=color,
            width=2,
            tags=("device", self.device.id),
        )

        # Icon
        self.icon_id = self.canvas.create_text(
            self.x + DEVICE_SIZE // 2,
            self.y + 20,
            text=icon,
            fill=color,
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
        """Handle click on device - select for config only.

        Connection mode is entered via the Connect Devices toolbar button,
        not by clicking a device on the canvas.
        """
        self.app._on_device_select(self.device)
        self.set_selected(True)

        # Start drag
        self.app.canvas.drag_widget = self
        self.app.canvas.drag_start_x = self.canvas.canvasx(event.x) - self.x
        self.app.canvas.drag_start_y = self.canvas.canvasy(event.y) - self.y

    def _on_drag(self, event):
        """Handle drag."""
        if self.app.canvas.drag_widget == self:
            x = self.app.canvas.canvas.canvasx(event.x)
            y = self.app.canvas.canvas.canvasy(event.y)
            new_x = x - self.app.canvas.drag_start_x
            new_y = y - self.app.canvas.drag_start_y
            self.place(new_x, new_y)
            self.canvas.delete("connection")
            self.app.canvas.connection_labels.clear()
            self.app.canvas.connection_lines.clear()
            self.device.position = Position(x=new_x, y=new_y)
            for link in self.app.topology.connections:
                self.app.canvas.draw_connection(link)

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
        outline = "#ffffff" if selected else DEVICE_COLORS[self.device.type]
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
