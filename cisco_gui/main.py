"""Main application window."""

import json
import tkinter as tk
import uuid
from pathlib import Path
from tkinter import ttk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from cisco_gui.generators.router import RouterGenerator
from cisco_gui.generators.switch import SwitchGenerator
from cisco_gui.gui.canvas import TopologyCanvas
from cisco_gui.gui.command_output import CommandOutput
from cisco_gui.gui.config_panel import ConfigPanel
from cisco_gui.models.topology import (
    Connection,
    Device,
    DeviceConfig,
    DeviceType,
    Interface,
    Position,
    Topology,
)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme(str(Path(__file__).parent / "assets" / "tokyo_night.json"))

class InterfaceSelectionDialog(ctk.CTkToplevel):
    """Dialog for selecting interfaces when connecting two devices."""

    def __init__(
        self,
        parent,
        from_device: Device,
        to_device: Device,
        from_interfaces: list[str],
        to_interfaces: list[str],
    ):
        super().__init__(parent)
        self.title("Select Interfaces to Connect")
        self.geometry("450x350")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.result = None

        # Center on parent
        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() // 2) - (450 // 2)
        y = parent.winfo_y() + (parent.winfo_height() // 2) - (350 // 2)
        self.geometry(f"+{x}+{y}")

        self._setup_ui(from_device, to_device, from_interfaces, to_interfaces)

    def _setup_ui(
        self,
        from_device: Device,
        to_device: Device,
        from_interfaces: list[str],
        to_interfaces: list[str],
    ):
        # From device
        from_frame = ctk.CTkFrame(self)
        from_frame.pack(fill="x", padx=20, pady=15)

        ctk.CTkLabel(
            from_frame,
            text=f"From: {from_device.name} ({from_device.type.value})",
            font=("Arial", 12, "bold"),
        ).pack(anchor="w", padx=10, pady=5)

        ctk.CTkLabel(from_frame, text="Select Interface:").pack(anchor="w", padx=10, pady=(5, 0))
        self.from_combo = ctk.CTkComboBox(from_frame, values=from_interfaces, width=300)
        self.from_combo.pack(fill="x", padx=10, pady=5)
        if from_interfaces:
            self.from_combo.set(from_interfaces[0])

        # To device
        to_frame = ctk.CTkFrame(self)
        to_frame.pack(fill="x", padx=20, pady=15)

        ctk.CTkLabel(
            to_frame,
            text=f"To: {to_device.name} ({to_device.type.value})",
            font=("Arial", 12, "bold"),
        ).pack(anchor="w", padx=10, pady=5)

        ctk.CTkLabel(to_frame, text="Select Interface:").pack(anchor="w", padx=10, pady=(5, 0))
        self.to_combo = ctk.CTkComboBox(to_frame, values=to_interfaces, width=300)
        self.to_combo.pack(fill="x", padx=10, pady=5)
        if to_interfaces:
            self.to_combo.set(to_interfaces[0])

        # Buttons
        btn_frame = ctk.CTkFrame(self)
        btn_frame.pack(fill="x", padx=20, pady=20)

        ctk.CTkButton(btn_frame, text="Connect", width=100, command=self._on_connect).pack(
            side="right", padx=10
        )
        ctk.CTkButton(btn_frame, text="Cancel", width=100, command=self._on_cancel).pack(
            side="right", padx=10
        )

    def _on_connect(self):
        from_iface = self.from_combo.get()
        to_iface = self.to_combo.get()
        if from_iface and to_iface:
            self.result = (from_iface, to_iface)
        self.destroy()

    def _on_cancel(self):
        self.result = None
        self.destroy()


class CiscoGUI(ctk.CTk):
    """Main Cisco Command GUI application."""

    def __init__(self):
        super().__init__()

        self.title("Cisco Command GUI - CCNA Network Configurator")
        self.geometry("1400x900")
        self.minsize(1000, 700)

        self.topology = Topology()
        self.selected_device: Device | None = None
        self.connecting_from: Device | None = None
        self.connecting_interface: str | None = None
        self.connect_mode = False

        # Generators
        self.generators = {
            DeviceType.ROUTER: RouterGenerator(),
            DeviceType.SWITCH: SwitchGenerator(),
        }

        self._setup_ui()
        self._bind_shortcuts()

        # Dark theme for native ttk widgets (Treeview) so ConfigPanel
        # accordion sections match the CustomTkinter Tokyo Night dark theme.
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background="#16161e",
            foreground="#c0caf5",
            fieldbackground="#16161e",
            bordercolor="#292e42",
        )
        style.configure(
            "Treeview.Heading",
            background="#292e42",
            foreground="#c0caf5",
            bordercolor="#292e42",
        )
        style.map(
            "Treeview",
            background=[("selected", "#7aa2f7")],
            foreground=[("selected", "#1a1b26")],
        )

    def _setup_ui(self):
        # Main layout: toolbar | canvas | config_panel
        # Bottom: command_output

        # Toolbar
        self.toolbar = ctk.CTkFrame(self, height=50)
        self.toolbar.pack(fill="x", padx=5, pady=5)
        self.toolbar.pack_propagate(False)

        # Device palette
        device_frame = ctk.CTkFrame(self.toolbar)
        device_frame.pack(side="left", padx=10, pady=5)

        ctk.CTkLabel(device_frame, text="Devices:", font=("Arial", 12, "bold")).pack(
            side="left", padx=5
        )

        for dtype, label in [
            (DeviceType.ROUTER, "Router"),
            (DeviceType.SWITCH, "Switch"),
            (DeviceType.PC, "PC"),
            (DeviceType.FIREWALL, "Firewall"),
        ]:
            btn = ctk.CTkButton(
                device_frame, text=label, width=80, command=lambda dt=dtype: self._add_device(dt)
            )
            btn.pack(side="left", padx=2)

        # Tool buttons
        tool_frame = ctk.CTkFrame(self.toolbar)
        tool_frame.pack(side="left", padx=20, pady=5)

        self.connect_btn = ctk.CTkButton(
            tool_frame, text="Connect devices", width=120, command=self._toggle_connect_mode
        )
        self.connect_btn.pack(side="left", padx=5)

        ctk.CTkButton(
            tool_frame, text="Generate commands", width=160, fg_color="#9ece6a", hover_color="#b4e07f", text_color="#1a1b26", command=self._generate_commands
        ).pack(side="left", padx=5)

        # File operations
        file_frame = ctk.CTkFrame(self.toolbar)
        file_frame.pack(side="right", padx=10, pady=5)

        ctk.CTkButton(file_frame, text="New", width=60, command=self._new_topology).pack(
            side="left", padx=2
        )
        ctk.CTkButton(file_frame, text="Open", width=60, command=self._load_topology).pack(
            side="left", padx=2
        )
        ctk.CTkButton(file_frame, text="Save", width=60, command=self._save_topology).pack(
            side="left", padx=2
        )
        ctk.CTkButton(file_frame, text="Export", width=70, command=self._export_commands).pack(
            side="left", padx=2
        )

        # Main content area
        content = ctk.CTkFrame(self)
        content.pack(fill="both", expand=True, padx=5, pady=(0, 5))

        # Canvas (left) + Config Panel (right)
        self.canvas = TopologyCanvas(content, self)
        self.canvas.pack(side="left", fill="both", expand=True)

        self.config_panel = ConfigPanel(content, self)
        self.config_panel.pack(side="right", fill="y", padx=(5, 0))

        # Command output (bottom)
        self.command_output = CommandOutput(self)
        self.command_output.pack(fill="x", padx=5, pady=(0, 5))

        # Status bar
        self.status_var = tk.StringVar(value="Start by adding a router or switch from the toolbar")
        self.status_bar = ctk.CTkLabel(self, textvariable=self.status_var, anchor="w")
        self.status_bar.pack(fill="x", padx=10, pady=(0, 5))

    def _bind_shortcuts(self):
        self.bind("<Escape>", lambda e: self._set_connect_mode(False))
        self.bind("<Delete>", lambda e: self._delete_selected())
        self.bind("<Control-s>", lambda e: self._save_topology())
        self.bind("<Control-o>", lambda e: self._load_topology())
        self.bind("<Control-n>", lambda e: self._new_topology())

    def _add_device(self, device_type: DeviceType):
        """Add a new device to the canvas."""
        # Default position (cascading)
        offset = len(self.topology.devices) * 30
        x = 100 + offset
        y = 100 + offset

        # Create default config
        hostname = f"{device_type.value}{len([d for d in self.topology.devices if d.type == device_type]) + 1}"
        config = DeviceConfig(hostname=hostname)

        device = Device(
            id=str(uuid.uuid4())[:8],
            type=device_type,
            name=hostname,
            position=Position(x=x, y=y),
            config=config,
        )

        self.topology.devices.append(device)
        self.canvas.add_device(device)
        self.status_var.set(f"Added {device_type.value}: {hostname}")

    def _toggle_connect_mode(self):
        """Toggle connection mode."""
        self._set_connect_mode(not self.connect_mode)

    def _set_connect_mode(self, on: bool):
        self.connect_mode = on
        self.connecting_from = None
        self.connect_btn.configure(text="Cancel (Esc)" if on else "Connect devices")
        self.status_var.set("Click the first device" if on else "Ready")

    def _on_device_click(self, device: Device):
        """Pick the two ends of a new link."""
        if self.connecting_from is None:
            self.connecting_from = device
            self.status_var.set(f"{device.name} selected. Now click the device to link it to")
        elif self.connecting_from.id != device.id:
            first = self.connecting_from
            self._set_connect_mode(False)
            self._create_connection(first, device)

    def _create_connection(self, from_device: Device, to_device: Device):
        """Create a connection between two devices with interface selection."""
        # Get available interfaces for both devices
        from_interfaces = self._get_available_interfaces(from_device)
        to_interfaces = self._get_available_interfaces(to_device)

        if not from_interfaces or not to_interfaces:
            messagebox.showerror("Error", "No available interfaces on one or both devices")
            return

        # Show interface selection dialog
        dialog = InterfaceSelectionDialog(
            self, from_device, to_device, from_interfaces, to_interfaces
        )
        self.wait_window(dialog)

        if dialog.result:
            from_iface, to_iface = dialog.result
            connection = Connection(
                id=str(uuid.uuid4())[:8],
                from_device=from_device.id,
                from_interface=from_iface,
                to_device=to_device.id,
                to_interface=to_iface,
            )

            self.topology.connections.append(connection)
            self.canvas.draw_connection(connection)
            for dev, port, peer in ((from_device, from_iface, to_device), (to_device, to_iface, from_device)):
                if dev.type in self.generators and all(i.name != port for i in dev.config.interfaces):
                    mode = "access" if dev.type == DeviceType.SWITCH else "routed"
                    if dev.type == peer.type == DeviceType.SWITCH:
                        mode = "trunk"
                    dev.config.interfaces.append(
                        Interface(name=port, mode=mode, description=f"Link to {peer.name}"))
            if self.selected_device:
                self.config_panel.show_device(self.selected_device)
            self.status_var.set(
                f"Connected {from_device.name}:{from_iface} <-> {to_device.name}:{to_iface}"
            )

    def _get_available_interfaces(self, device: Device) -> list[str]:
        """Get list of available (unused) interfaces for a device."""
        used = set()
        for conn in self.topology.connections:
            if conn.from_device == device.id:
                used.add(conn.from_interface)
            if conn.to_device == device.id:
                used.add(conn.to_interface)

        available = []
        if device.type == DeviceType.ROUTER:
            for i in range(4):
                name = f"GigabitEthernet0/{i}"
                if name not in used:
                    available.append(name)
        elif device.type == DeviceType.SWITCH:
            for i in range(1, 25):
                name = f"FastEthernet0/{i}"
                if name not in used:
                    available.append(name)
            available += [f"GigabitEthernet0/{i}" for i in (1, 2) if f"GigabitEthernet0/{i}" not in used]
        elif device.type == DeviceType.PC:
            available += [] if "FastEthernet0" in used else ["FastEthernet0"]
        elif device.type == DeviceType.FIREWALL:
            for i in range(4):
                name = f"GigabitEthernet0/{i}"
                if name not in used:
                    available.append(name)
        return available

    def _get_next_interface(self, device: Device) -> str | None:
        """Get next available interface name for a device (legacy fallback)."""
        available = self._get_available_interfaces(device)
        return available[0] if available else None

    def _on_device_select(self, device: Device):
        """Handle device selection for configuration."""
        if self.connect_mode:
            self._on_device_click(device)
            return
        self.canvas.canvas.focus_set()
        for widget in self.canvas.device_widgets.values():
            widget.set_selected(widget.device.id == device.id)
        self.selected_device = device
        self.config_panel.show_device(device)
        self.status_var.set(f"Configuring: {device.name}")

    def _delete_selected(self):
        """Delete selected device or connection."""
        if isinstance(self.focus_get(), (tk.Entry, tk.Text)):
            return  # Delete is editing text, not removing a device
        if self.selected_device and messagebox.askyesno(
            "Delete device", f"Delete {self.selected_device.name} and its links?"
        ):
            # Remove connections first
            self.topology.connections = [
                c
                for c in self.topology.connections
                if c.from_device != self.selected_device.id
                and c.to_device != self.selected_device.id
            ]
            # Remove device
            self.topology.devices = [
                d for d in self.topology.devices if d.id != self.selected_device.id
            ]
            self.canvas.redraw()
            self.config_panel.clear()
            self.selected_device = None
            self.status_var.set("Device deleted")

    def _generate_commands(self):
        """Generate commands for all devices."""
        results = {}
        for device in self.topology.devices:
            generator = self.generators.get(device.type)
            if generator:
                try:
                    commands = generator.generate(device.config)
                    results[device.name] = commands
                except Exception as e:
                    results[device.name] = [f"Error: {e}"]
            else:
                results[device.name] = [f"! {device.name} is a {device.type.value}: no IOS commands needed or supported"]

        self.command_output.show_results(results)
        self.status_var.set(f"Generated commands for {len(results)} devices")

    def _new_topology(self):
        """Create a new empty topology."""
        if messagebox.askyesno("New Topology", "Discard current topology?"):
            self.topology = Topology()
            self.canvas.redraw()
            self.config_panel.clear()
            self.command_output.clear()
            self.selected_device = None
            self.status_var.set("New topology created")

    def _save_topology(self):
        """Save topology to JSON file."""
        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Save Topology",
        )
        if filepath:
            try:
                data = self.topology.model_dump()
                with Path(filepath).open("w") as f:
                    json.dump(data, f, indent=2)
                self.status_var.set(f"Saved to {filepath}")
            except Exception as e:
                messagebox.showerror("Save Error", str(e))

    def _load_topology(self):
        """Load topology from JSON file."""
        filepath = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")], title="Load Topology"
        )
        if filepath:
            try:
                with Path(filepath).open() as f:
                    data = json.load(f)
                self.topology = Topology.model_validate(data)
                self.canvas.redraw()
                self.config_panel.clear()
                self.command_output.clear()
                self.selected_device = None
                self.status_var.set(f"Loaded from {filepath}")
            except Exception as e:
                messagebox.showerror("Load Error", str(e))

    def _export_commands(self):
        """Export generated commands to text files."""
        if not self.command_output.has_results():
            messagebox.showwarning("No Commands", "Generate commands first")
            return

        directory = filedialog.askdirectory(title="Select Export Directory")
        if directory:
            try:
                results = self.command_output.get_results()
                for name, commands in results.items():
                    filepath = f"{directory}/{name}.txt"
                    with Path(filepath).open("w") as f:
                        f.write("!\n")
                        f.write(f"! Configuration for {name}\n")
                        f.write("!\n\n")
                        f.write("\n".join(commands))
                self.status_var.set(f"Exported {len(results)} device configs to {directory}")
            except Exception as e:
                messagebox.showerror("Export Error", str(e))

    def run(self):
        """Run the application."""
        self.mainloop()


def main():
    """Entry point."""
    app = CiscoGUI()
    app.run()


if __name__ == "__main__":
    main()
