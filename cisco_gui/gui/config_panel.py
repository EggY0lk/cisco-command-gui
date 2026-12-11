"""Configuration panel for device settings."""

import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
from typing import Optional, List

from cisco_gui.models.topology import (
    Device, DeviceConfig, Interface, InterfaceMode, VLAN, RoutingProtocol
)


class ConfigPanel(ctk.CTkFrame):
    """Right-side configuration panel for selected device."""

    def __init__(self, parent, app):
        super().__init__(parent, width=350)
        self.pack_propagate(False)
        self.app = app
        self.current_device: Optional[Device] = None

        self._setup_ui()

    def _setup_ui(self):
        # Title
        self.title_label = ctk.CTkLabel(
            self, text="Device Configuration",
            font=("Arial", 16, "bold")
        )
        self.title_label.pack(pady=10)

        # Device info
        self.device_info = ctk.CTkLabel(self, text="No device selected", text_color="gray")
        self.device_info.pack(pady=5)

        # Notebook for tabs
        self.notebook = ctk.CTkTabview(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # Tabs
        self.general_tab = self.notebook.add("General")
        self.interfaces_tab = self.notebook.add("Interfaces")
        self.vlans_tab = self.notebook.add("VLANs")
        self.routing_tab = self.notebook.add("Routing")
        self.ssh_tab = self.notebook.add("SSH")

        self._setup_general_tab()
        self._setup_interfaces_tab()
        self._setup_vlans_tab()
        self._setup_routing_tab()
        self._setup_ssh_tab()

    def _setup_general_tab(self):
        frame = self.general_tab

        # Hostname
        ctk.CTkLabel(frame, text="Hostname:").pack(anchor="w", padx=10, pady=(10, 0))
        self.hostname_entry = ctk.CTkEntry(frame, placeholder_text="Router1")
        self.hostname_entry.pack(fill="x", padx=10, pady=5)
        self.hostname_entry.bind("<KeyRelease>", self._on_hostname_change)

        # Enable password
        ctk.CTkLabel(frame, text="Enable Secret:").pack(anchor="w", padx=10, pady=(10, 0))
        self.enable_entry = ctk.CTkEntry(frame, placeholder_text="cisco", show="*")
        self.enable_entry.pack(fill="x", padx=10, pady=5)
        self.enable_entry.bind("<KeyRelease>", self._on_enable_change)

        # Device type display
        ctk.CTkLabel(frame, text="Device Type:").pack(anchor="w", padx=10, pady=(10, 0))
        self.type_label = ctk.CTkLabel(frame, text="—", text_color="gray")
        self.type_label.pack(anchor="w", padx=10, pady=5)

    def _setup_interfaces_tab(self):
        frame = self.interfaces_tab

        # Toolbar
        toolbar = ctk.CTkFrame(frame)
        toolbar.pack(fill="x", padx=5, pady=5)

        ctk.CTkButton(toolbar, text="+ Add Interface", width=120,
                      command=self._add_interface).pack(side="left", padx=5)
        ctk.CTkButton(toolbar, text="− Remove", width=80,
                      command=self._remove_interface).pack(side="left", padx=5)

        # Interface list
        self.interface_listbox = tk.Listbox(
            frame, bg="#2b2b2b", fg="white",
            selectbackground="#3B8ED0", activestyle="none",
            font=("Consolas", 10)
        )
        self.interface_listbox.pack(fill="both", expand=True, padx=5, pady=5)
        self.interface_listbox.bind("<<ListboxSelect>>", self._on_interface_select)

        # Interface config frame
        self.iface_config = ctk.CTkFrame(frame)
        self.iface_config.pack(fill="x", padx=5, pady=5)

        self._setup_interface_config()

    def _setup_interface_config(self):
        """Setup interface configuration form."""
        frame = self.iface_config

        # Name
        ctk.CTkLabel(frame, text="Interface Name:").grid(row=0, column=0, sticky="w", padx=5, pady=2)
        self.iface_name = ctk.CTkEntry(frame, placeholder_text="GigabitEthernet0/0")
        self.iface_name.grid(row=0, column=1, sticky="ew", padx=5, pady=2)
        self.iface_name.bind("<KeyRelease>", self._on_iface_change)

        # Description
        ctk.CTkLabel(frame, text="Description:").grid(row=1, column=0, sticky="w", padx=5, pady=2)
        self.iface_desc = ctk.CTkEntry(frame, placeholder_text="Link to Switch1")
        self.iface_desc.grid(row=1, column=1, sticky="ew", padx=5, pady=2)
        self.iface_desc.bind("<KeyRelease>", self._on_iface_change)

        # Mode
        ctk.CTkLabel(frame, text="Mode:").grid(row=2, column=0, sticky="w", padx=5, pady=2)
        self.iface_mode = ctk.CTkComboBox(frame, values=["routed", "access", "trunk"])
        self.iface_mode.grid(row=2, column=1, sticky="ew", padx=5, pady=2)
        self.iface_mode.bind("<<ComboboxSelected>>", self._on_iface_change)

        # IP Address (for routed)
        ctk.CTkLabel(frame, text="IP Address (CIDR):").grid(row=3, column=0, sticky="w", padx=5, pady=2)
        self.iface_ip = ctk.CTkEntry(frame, placeholder_text="192.168.1.1/24")
        self.iface_ip.grid(row=3, column=1, sticky="ew", padx=5, pady=2)
        self.iface_ip.bind("<KeyRelease>", self._on_iface_change)

        # Access VLAN
        ctk.CTkLabel(frame, text="Access VLAN:").grid(row=4, column=0, sticky="w", padx=5, pady=2)
        self.iface_access_vlan = ctk.CTkEntry(frame, placeholder_text="10")
        self.iface_access_vlan.grid(row=4, column=1, sticky="ew", padx=5, pady=2)
        self.iface_access_vlan.bind("<KeyRelease>", self._on_iface_change)

        # Trunk Allowed VLANs
        ctk.CTkLabel(frame, text="Trunk Allowed VLANs:").grid(row=5, column=0, sticky="w", padx=5, pady=2)
        self.iface_trunk_vlans = ctk.CTkEntry(frame, placeholder_text="10,20,30")
        self.iface_trunk_vlans.grid(row=5, column=1, sticky="ew", padx=5, pady=2)
        self.iface_trunk_vlans.bind("<KeyRelease>", self._on_iface_change)

        frame.columnconfigure(1, weight=1)

    def _setup_vlans_tab(self):
        frame = self.vlans_tab

        toolbar = ctk.CTkFrame(frame)
        toolbar.pack(fill="x", padx=5, pady=5)

        ctk.CTkButton(toolbar, text="+ Add VLAN", width=100,
                      command=self._add_vlan).pack(side="left", padx=5)
        ctk.CTkButton(toolbar, text="− Remove", width=80,
                      command=self._remove_vlan).pack(side="left", padx=5)

        # VLAN tree
        columns = ("ID", "Name", "Interfaces")
        self.vlan_tree = ttk.Treeview(frame, columns=columns, show="headings", height=10)
        for col in columns:
            self.vlan_tree.heading(col, text=col)
            self.vlan_tree.column(col, width=80, anchor="center")
        self.vlan_tree.pack(fill="both", expand=True, padx=5, pady=5)

        # VLAN config
        vlan_config = ctk.CTkFrame(frame)
        vlan_config.pack(fill="x", padx=5, pady=5)

        ctk.CTkLabel(vlan_config, text="VLAN ID:").grid(row=0, column=0, padx=5, pady=2)
        self.vlan_id = ctk.CTkEntry(vlan_config, width=80)
        self.vlan_id.grid(row=0, column=1, padx=5, pady=2)
        self.vlan_id.bind("<KeyRelease>", self._on_vlan_change)

        ctk.CTkLabel(vlan_config, text="Name:").grid(row=1, column=0, padx=5, pady=2)
        self.vlan_name = ctk.CTkEntry(vlan_config)
        self.vlan_name.grid(row=1, column=1, sticky="ew", padx=5, pady=2)
        self.vlan_name.bind("<KeyRelease>", self._on_vlan_change)

        vlan_config.columnconfigure(1, weight=1)

    def _setup_routing_tab(self):
        frame = self.routing_tab

        toolbar = ctk.CTkFrame(frame)
        toolbar.pack(fill="x", padx=5, pady=5)

        ctk.CTkButton(toolbar, text="+ Add Route", width=100,
                      command=self._add_route).pack(side="left", padx=5)
        ctk.CTkButton(toolbar, text="− Remove", width=80,
                      command=self._remove_route).pack(side="left", padx=5)

        # Routing list
        columns = ("Type", "Networks", "Process/AS")
        self.route_tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        for col in columns:
            self.route_tree.heading(col, text=col)
            self.route_tree.column(col, width=100, anchor="center")
        self.route_tree.pack(fill="both", expand=True, padx=5, pady=5)

        # Route config
        route_config = ctk.CTkFrame(frame)
        route_config.pack(fill="x", padx=5, pady=5)

        ctk.CTkLabel(route_config, text="Type:").grid(row=0, column=0, padx=5, pady=2)
        self.route_type = ctk.CTkComboBox(route_config, values=["static", "ospf", "eigrp", "rip"])
        self.route_type.grid(row=0, column=1, sticky="ew", padx=5, pady=2)
        self.route_type.bind("<<ComboboxSelected>>", self._on_route_change)

        ctk.CTkLabel(route_config, text="Network(s):").grid(row=1, column=0, padx=5, pady=2)
        self.route_networks = ctk.CTkEntry(route_config, placeholder_text="192.168.1.0/24, 10.0.0.0/8")
        self.route_networks.grid(row=1, column=1, sticky="ew", padx=5, pady=2)
        self.route_networks.bind("<KeyRelease>", self._on_route_change)

        ctk.CTkLabel(route_config, text="Process ID / AS:").grid(row=2, column=0, padx=5, pady=2)
        self.route_process = ctk.CTkEntry(route_config, placeholder_text="1 (OSPF) or 100 (EIGRP)")
        self.route_process.grid(row=2, column=1, sticky="ew", padx=5, pady=2)
        self.route_process.bind("<KeyRelease>", self._on_route_change)

        route_config.columnconfigure(1, weight=1)

    def _setup_ssh_tab(self):
        frame = self.ssh_tab

        ctk.CTkLabel(frame, text="SSH Configuration", font=("Arial", 14, "bold")).pack(pady=10)

        # Enable SSH checkbox
        self.ssh_enabled = ctk.CTkCheckBox(frame, text="Enable SSH", command=self._on_ssh_toggle)
        self.ssh_enabled.pack(anchor="w", padx=20, pady=5)

        ssh_frame = ctk.CTkFrame(frame)
        ssh_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(ssh_frame, text="Username:").grid(row=0, column=0, padx=5, pady=5)
        self.ssh_user = ctk.CTkEntry(ssh_frame, placeholder_text="admin")
        self.ssh_user.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        self.ssh_user.bind("<KeyRelease>", self._on_ssh_change)

        ctk.CTkLabel(ssh_frame, text="Password:").grid(row=1, column=0, padx=5, pady=5)
        self.ssh_pass = ctk.CTkEntry(ssh_frame, placeholder_text="cisco", show="*")
        self.ssh_pass.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        self.ssh_pass.bind("<KeyRelease>", self._on_ssh_change)

        ctk.CTkLabel(ssh_frame, text="Domain:").grid(row=2, column=0, padx=5, pady=5)
        self.ssh_domain = ctk.CTkEntry(ssh_frame, placeholder_text="local")
        self.ssh_domain.grid(row=2, column=1, sticky="ew", padx=5, pady=5)
        self.ssh_domain.bind("<KeyRelease>", self._on_ssh_change)

        ctk.CTkLabel(ssh_frame, text="Key Modulus:").grid(row=3, column=0, padx=5, pady=5)
        self.ssh_modulus = ctk.CTkComboBox(ssh_frame, values=["1024", "2048", "4096"])
        self.ssh_modulus.grid(row=3, column=1, sticky="ew", padx=5, pady=5)
        self.ssh_modulus.bind("<<ComboboxSelected>>", self._on_ssh_change)

        ssh_frame.columnconfigure(1, weight=1)

    def show_device(self, device: Device):
        """Display configuration for a device."""
        self.current_device = device
        self.device_info.configure(text=f"{device.type.value.upper()}: {device.name}")
        self.type_label.configure(text=device.type.value.upper())

        # Load values
        config = device.config

        self.hostname_entry.delete(0, "end")
        self.hostname_entry.insert(0, config.hostname)

        self.enable_entry.delete(0, "end")
        if config.enable_password:
            self.enable_entry.insert(0, config.enable_password)

        self._load_interfaces()
        self._load_vlans()
        self._load_routing()
        self._load_ssh()

    def clear(self):
        """Clear the panel."""
        self.current_device = None
        self.device_info.configure(text="No device selected")
        self.type_label.configure(text="—")

        self.hostname_entry.delete(0, "end")
        self.enable_entry.delete(0, "end")
        self.interface_listbox.delete(0, "end")
        self._clear_interface_form()
        self.vlan_tree.delete(*self.vlan_tree.get_children())
        self._clear_vlan_form()
        self.route_tree.delete(*self.route_tree.get_children())
        self._clear_route_form()
        self._clear_ssh_form()
        self.ssh_enabled.deselect()

    def _load_interfaces(self):
        self.interface_listbox.delete(0, "end")
        for iface in self.current_device.config.interfaces:
            self.interface_listbox.insert("end", f"{iface.name} ({iface.mode.value})")

    def _load_vlans(self):
        self.vlan_tree.delete(*self.vlan_tree.get_children())
        for vlan in self.current_device.config.vlans:
            ifaces = ", ".join(vlan.interfaces) if vlan.interfaces else "—"
            self.vlan_tree.insert("", "end", values=(vlan.id, vlan.name, ifaces))

    def _load_routing(self):
        self.route_tree.delete(*self.route_tree.get_children())
        for route in self.current_device.config.routing:
            networks = ", ".join(route.networks) if route.networks else "—"
            process = str(route.process_id) if route.process_id else "—"
            self.route_tree.insert("", "end", values=(route.type, networks, process))

    def _load_ssh(self):
        if self.current_device.config.ssh_config:
            ssh = self.current_device.config.ssh_config
            self.ssh_enabled.select()
            self.ssh_user.delete(0, "end")
            self.ssh_user.insert(0, ssh.username)
            self.ssh_pass.delete(0, "end")
            self.ssh_pass.insert(0, ssh.password)
            self.ssh_domain.delete(0, "end")
            self.ssh_domain.insert(0, ssh.domain_name)
            self.ssh_modulus.set(str(ssh.key_modulus))
        else:
            self.ssh_enabled.deselect()
            self._clear_ssh_form()

    def _clear_interface_form(self):
        self.iface_name.delete(0, "end")
        self.iface_desc.delete(0, "end")
        self.iface_mode.set("routed")
        self.iface_ip.delete(0, "end")
        self.iface_access_vlan.delete(0, "end")
        self.iface_trunk_vlans.delete(0, "end")

    def _clear_vlan_form(self):
        self.vlan_id.delete(0, "end")
        self.vlan_name.delete(0, "end")

    def _clear_route_form(self):
        self.route_type.set("static")
        self.route_networks.delete(0, "end")
        self.route_process.delete(0, "end")

    def _clear_ssh_form(self):
        self.ssh_user.delete(0, "end")
        self.ssh_pass.delete(0, "end")
        self.ssh_domain.delete(0, "end")
        self.ssh_modulus.set("2048")

    # Event handlers
    def _on_hostname_change(self, event=None):
        if self.current_device:
            self.current_device.config.hostname = self.hostname_entry.get()
            self.current_device.name = self.hostname_entry.get()
            self.app.canvas.device_widgets[self.current_device.id].update_name(self.current_device.name)
            self.device_info.configure(text=f"{self.current_device.type.value.upper()}: {self.current_device.name}")

    def _on_enable_change(self, event=None):
        if self.current_device:
            val = self.enable_entry.get()
            self.current_device.config.enable_password = val if val else None

    def _add_interface(self):
        if not self.current_device:
            return
        iface = Interface(name=f"GigabitEthernet0/{len(self.current_device.config.interfaces)}")
        self.current_device.config.interfaces.append(iface)
        self._load_interfaces()

    def _remove_interface(self):
        if not self.current_device:
            return
        sel = self.interface_listbox.curselection()
        if sel:
            idx = sel[0]
            self.current_device.config.interfaces.pop(idx)
            self._load_interfaces()
            self._clear_interface_form()

    def _on_interface_select(self, event=None):
        if not self.current_device:
            return
        sel = self.interface_listbox.curselection()
        if sel:
            idx = sel[0]
            iface = self.current_device.config.interfaces[idx]
            self._fill_interface_form(iface)

    def _fill_interface_form(self, iface: Interface):
        self.iface_name.delete(0, "end")
        self.iface_name.insert(0, iface.name)
        self.iface_desc.delete(0, "end")
        if iface.description:
            self.iface_desc.insert(0, iface.description)
        self.iface_mode.set(iface.mode.value)
        self.iface_ip.delete(0, "end")
        if iface.ip_address:
            self.iface_ip.insert(0, iface.ip_address)
        self.iface_access_vlan.delete(0, "end")
        if iface.vlan:
            self.iface_access_vlan.insert(0, str(iface.vlan))
        self.iface_trunk_vlans.delete(0, "end")
        if iface.trunk_allowed_vlans:
            self.iface_trunk_vlans.insert(0, ",".join(str(v) for v in iface.trunk_allowed_vlans))

    def _on_iface_change(self, event=None):
        if not self.current_device:
            return
        sel = self.interface_listbox.curselection()
        if sel:
            idx = sel[0]
            iface = self.current_device.config.interfaces[idx]
            iface.name = self.iface_name.get()
            iface.description = self.iface_desc.get() or None
            iface.mode = InterfaceMode(self.iface_mode.get())
            iface.ip_address = self.iface_ip.get() or None
            iface.vlan = int(self.iface_access_vlan.get()) if self.iface_access_vlan.get() else None
            iface.trunk_allowed_vlans = [
                int(v.strip()) for v in self.iface_trunk_vlans.get().split(",") if v.strip()
            ]
            self._load_interfaces()

    def _add_vlan(self):
        if not self.current_device:
            return
        vlan = VLAN(id=1, name="VLAN1")
        self.current_device.config.vlans.append(vlan)
        self._load_vlans()

    def _remove_vlan(self):
        if not self.current_device:
            return
        sel = self.vlan_tree.selection()
        if sel:
            item = sel[0]
            idx = self.vlan_tree.index(item)
            self.current_device.config.vlans.pop(idx)
            self._load_vlans()
            self._clear_vlan_form()

    def _on_vlan_change(self, event=None):
        if not self.current_device:
            return
        sel = self.vlan_tree.selection()
        if sel:
            item = sel[0]
            idx = self.vlan_tree.index(item)
            vlan = self.current_device.config.vlans[idx]
            vlan.id = int(self.vlan_id.get()) if self.vlan_id.get() else 1
            vlan.name = self.vlan_name.get()
            self._load_vlans()

    def _add_route(self):
        if not self.current_device:
            return
        route = RoutingProtocol(type="static", networks=[])
        self.current_device.config.routing.append(route)
        self._load_routing()

    def _remove_route(self):
        if not self.current_device:
            return
        sel = self.route_tree.selection()
        if sel:
            item = sel[0]
            idx = self.route_tree.index(item)
            self.current_device.config.routing.pop(idx)
            self._load_routing()
            self._clear_route_form()

    def _on_route_change(self, event=None):
        if not self.current_device:
            return
        sel = self.route_tree.selection()
        if sel:
            item = sel[0]
            idx = self.route_tree.index(item)
            route = self.current_device.config.routing[idx]
            route.type = self.route_type.get()
            route.networks = [n.strip() for n in self.route_networks.get().split(",") if n.strip()]
            route.process_id = int(self.route_process.get()) if self.route_process.get() else None
            self._load_routing()

    def _on_ssh_toggle(self):
        if not self.current_device:
            return
        if self.ssh_enabled.get():
            from ..models.topology import SSHConfig
            self.current_device.config.ssh_config = SSHConfig(username="admin", password="cisco")
            self._load_ssh()
        else:
            self.current_device.config.ssh_config = None
            self._clear_ssh_form()

    def _on_ssh_change(self, event=None):
        if not self.current_device or not self.current_device.config.ssh_config:
            return
        ssh = self.current_device.config.ssh_config
        ssh.username = self.ssh_user.get()
        ssh.password = self.ssh_pass.get()
        ssh.domain_name = self.ssh_domain.get()
        ssh.key_modulus = int(self.ssh_modulus.get())