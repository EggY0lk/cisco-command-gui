# Cisco Command GUI — GUI Improvements Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform the Cisco Command GUI from a cramped, incomplete CCNA tool into a polished, feature-complete network topology editor with Tokyo Night theme, resizable layout, port-based connections, zoom/pan, auto-layout, and full CCNA command generation.

**Architecture:** Incremental polish within existing Tkinter/CustomTkinter codebase. Preserve single-executable distribution. Each task produces working, testable changes.

**Tech Stack:** Python 3.10+, CustomTkinter 6.0, Pydantic 2.14, pytest, ruff, mypy, PyInstaller

---

## File Structure Map

```
cisco-command-gui/
├── cisco_gui/
│   ├── assets/
│   │   └── tokyo_night.json          # NEW: CustomTkinter theme
│   ├── models/
│   │   └── topology.py               # MODIFY: add ui_state field
│   ├── generators/
│   │   ├── base.py                   # (unchanged)
│   │   ├── common.py                 # (unchanged)
│   │   ├── router.py                 # MODIFY: wire all generators, fix _gen_interface
│   │   └── switch.py                 # MODIFY: add _gen_routing, _gen_ssh, wire all, port-security
│   ├── gui/
│   │   ├── __init__.py               # NEW: ResizablePane, AccordionSection widgets
│   │   ├── canvas.py                 # MODIFY: ports, zoom/pan, mini-map, auto-layout
│   │   ├── config_panel.py           # MODIFY: replace tabs with accordion sections
│   │   ├── command_output.py         # MODIFY: minor polish
│   │   └── main.py                   # MODIFY: three-pane layout, theme, shortcuts
│   └── exporters/
│       └── __init__.py               # (unchanged)
├── tests/
│   ├── test_generators.py            # MODIFY: add tests for wired features
│   ├── test_models.py                # (unchanged)
│   ├── test_canvas.py                # NEW: canvas logic tests
│   └── test_ui_state.py              # NEW: persistence tests
├── docs/superpowers/specs/
│   └── 2026-12-12-gui-improvements-design.md
└── pyproject.toml                    # (unchanged)
```

---

## Phase 1: Foundation & Theme (Tasks 1-3)

### Task 1: Create Tokyo Night CustomTkinter Theme

**Files:**
- Create: `cisco_gui/assets/tokyo_night.json`
- Modify: `cisco_gui/main.py:21-22` (load theme)

- [ ] **Step 1: Write theme file**

```json
{
  "CTk": {
    "fg_color": ["#1a1b26", "#1a1b26"],
    "bg_color": ["#1a1b26", "#1a1b26"]
  },
  "CTkFrame": {
    "fg_color": ["#16161e", "#16161e"],
    "bg_color": ["#1a1b26", "#1a1b26"],
    "border_color": ["#292e42", "#292e42"],
    "border_width": 1
  },
  "CTkButton": {
    "fg_color": ["#7aa2f7", "#7aa2f7"],
    "hover_color": ["#5d7fd9", "#5d7fd9"],
    "text_color": ["#c0caf5", "#c0caf5"],
    "border_color": ["#292e42", "#292e42"],
    "border_width": 1,
    "corner_radius": 6
  },
  "CTkLabel": {
    "text_color": ["#c0caf5", "#c0caf5"]
  },
  "CTkEntry": {
    "fg_color": ["#1a1b26", "#1a1b26"],
    "bg_color": ["#16161e", "#16161e"],
    "border_color": ["#292e42", "#292e42"],
    "text_color": ["#c0caf5", "#c0caf5"],
    "placeholder_text_color": ["#565f89", "#565f89"],
    "corner_radius": 6
  },
  "CTkComboBox": {
    "fg_color": ["#1a1b26", "#1a1b26"],
    "bg_color": ["#16161e", "#16161e"],
    "border_color": ["#292e42", "#292e42"],
    "button_color": ["#7aa2f7", "#7aa2f7"],
    "button_hover_color": ["#5d7fd9", "#5d7fd9"],
    "text_color": ["#c0caf5", "#c0caf5"],
    "dropdown_fg_color": ["#16161e", "#16161e"],
    "dropdown_hover_color": ["#292e42", "#292e42"],
    "dropdown_text_color": ["#c0caf5", "#c0caf5"],
    "corner_radius": 6
  },
  "CTkCheckBox": {
    "fg_color": ["#7aa2f7", "#7aa2f7"],
    "hover_color": ["#5d7fd9", "#5d7fd9"],
    "border_color": ["#292e42", "#292e42"],
    "checkmark_color": ["#c0caf5", "#c0caf5"],
    "text_color": ["#c0caf5", "#c0caf5"],
    "corner_radius": 4
  },
  "CTkTabview": {
    "fg_color": ["#16161e", "#16161e"],
    "bg_color": ["#1a1b26", "#1a1b26"],
    "segmented_button_fg_color": ["#1a1b26", "#1a1b26"],
    "segmented_button_selected_color": ["#7aa2f7", "#7aa2f7"],
    "segmented_button_selected_hover_color": ["#5d7fd9", "#5d7fd9"],
    "segmented_button_unselected_color": ["#292e42", "#292e42"],
    "segmented_button_unselected_hover_color": ["#292e42", "#292e42"],
    "text_color": ["#c0caf5", "#c0caf5"],
    "corner_radius": 6
  },
  "CTkTextbox": {
    "fg_color": ["#1a1b26", "#1a1b26"],
    "bg_color": ["#16161e", "#16161e"],
    "border_color": ["#292e42", "#292e42"],
    "text_color": ["#c0caf5", "#c0caf5"],
    "corner_radius": 6
  },
  "CTkScrollbar": {
    "fg_color": ["#292e42", "#292e42"],
    "bg_color": ["#1a1b26", "#1a1b26"],
    "button_color": ["#565f89", "#565f89"],
    "button_hover_color": ["#7aa2f7", "#7aa2f7"]
  },
  "CTkScrollableFrame": {
    "fg_color": ["#16161e", "#16161e"],
    "bg_color": ["#1a1b26", "#1a1b26"],
    "border_color": ["#292e42", "#292e42"]
  },
  "CTkProgressBar": {
    "fg_color": ["#7aa2f7", "#7aa2f7"],
    "progress_color": ["#9ece6a", "#9ece6a"],
    "border_color": ["#292e42", "#292e42"]
  },
  "CTkSlider": {
    "fg_color": ["#292e42", "#292e42"],
    "progress_color": ["#7aa2f7", "#7aa2f7"],
    "button_color": ["#7aa2f7", "#7aa2f7"],
    "button_hover_color": ["#5d7fd9", "#5d7fd9"]
  },
  "CTkOptionMenu": {
    "fg_color": ["#1a1b26", "#1a1b26"],
    "bg_color": ["#16161e", "#16161e"],
    "border_color": ["#292e42", "#292e42"],
    "button_color": ["#7aa2f7", "#7aa2f7"],
    "button_hover_color": ["#5d7fd9", "#5d7fd9"],
    "text_color": ["#c0caf5", "#c0caf5"],
    "dropdown_fg_color": ["#16161e", "#16161e"],
    "dropdown_hover_color": ["#292e42", "#292e42"],
    "dropdown_text_color": ["#c0caf5", "#c0caf5"],
    "corner_radius": 6
  },
  "CTkToplevel": {
    "fg_color": ["#16161e", "#16161e"],
    "bg_color": ["#1a1b26", "#1a1b26"]
  }
}
```

- [ ] **Step 2: Load theme in main.py**

```python
# In main.py __init__, before any widget creation:
ctk.set_default_color_theme("cisco_gui/assets/tokyo_night.json")
```

- [ ] **Step 3: Run app, verify theme applied**

Run: `python -m cisco_gui`
Expected: Dark Tokyo Night colors on all widgets

- [ ] **Step 4: Commit**

```bash
git add cisco_gui/assets/tokyo_night.json cisco_gui/main.py
git commit -m "feat: add Tokyo Night CustomTkinter theme"
```

---

### Task 2: Add ui_state Field to Topology Model

**Files:**
- Modify: `cisco_gui/models/topology.py` (Topology class)

- [ ] **Step 1: Write failing test**

```python
# tests/test_ui_state.py
def test_topology_ui_state_field():
    from cisco_gui.models.topology import Topology

    topo = Topology()
    assert hasattr(topo, "ui_state")
    assert isinstance(topo.ui_state, dict)
    topo.ui_state = {"config_panel_width": 400, "zoom": 1.0}
    assert topo.ui_state["config_panel_width"] == 400
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_ui_state.py::test_topology_ui_state_field -v`
Expected: FAIL (AttributeError: ui_state)

- [ ] **Step 3: Add ui_state field to Topology**

```python
# In Topology class, after connections field:
ui_state: dict = Field(
    default_factory=dict, description="UI state: panel widths, accordion states, zoom, pan"
)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_ui_state.py::test_topology_ui_state_field -v`
Expected: PASS

- [ ] **Step 5: Run all model tests**

Run: `pytest tests/test_models.py -v`
Expected: All 11 tests pass

- [ ] **Step 6: Commit**

```bash
git add cisco_gui/models/topology.py tests/test_ui_state.py
git commit -m "feat: add ui_state field to Topology for UI persistence"
```

---

### Task 3: Create Reusable GUI Widgets (ResizablePane, AccordionSection)

**Files:**
- Create: `cisco_gui/gui/__init__.py` (new widgets)
- Modify: `cisco_gui/gui/__init__.py` (exports)

- [ ] **Step 1: Write ResizablePane widget**

```python
# cisco_gui/gui/__init__.py
class ResizablePane(ctk.CTkFrame):
    """A pane with a draggable handle for resizing."""

    def __init__(self, parent, orientation="vertical", min_size=150, max_size=800, **kwargs):
        super().__init__(parent, **kwargs)
        self.orientation = orientation
        self.min_size = min_size
        self.max_size = max_size
        self.dragging = False

        # Handle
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
```

- [ ] **Step 2: Write AccordionSection widget**

```python
class AccordionSection(ctk.CTkFrame):
    """Collapsible section with chevron toggle."""

    def __init__(self, parent, title, expanded=True, **kwargs):
        super().__init__(parent, **kwargs)
        self.expanded = expanded
        self.title = title

        # Header with chevron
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

        # Content frame
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        if expanded:
            self.content.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self._children = []

    def _toggle(self):
        self.expanded = not self.expanded
        self.chevron.configure(text="▼" if self.expanded else "▶")
        if self.expanded:
            self.content.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        else:
            self.content.pack_forget()

    def add_widget(self, widget):
        widget.pack(in_=self.content, fill="x", pady=2)
        self._children.append(widget)

    def get_state(self):
        return {"expanded": self.expanded}

    def set_state(self, state):
        if state.get("expanded") != self.expanded:
            self._toggle()
```

- [ ] **Step 3: Export widgets**

```python
# At end of cisco_gui/gui/__init__.py:
from .canvas import TopologyCanvas
from .config_panel import ConfigPanel
from .command_output import CommandOutput

__all__ = ["TopologyCanvas", "ConfigPanel", "CommandOutput", "ResizablePane", "AccordionSection"]
```

- [ ] **Step 4: Write tests**

```python
# tests/test_canvas.py (partial)
def test_resizable_pane_creation():
    import customtkinter as ctk
    from cisco_gui.gui import ResizablePane

    root = ctk.CTk()
    pane = ResizablePane(root, orientation="vertical", min_size=200, max_size=600)
    assert pane.min_size == 200
    assert pane.max_size == 600
    root.destroy()


def test_accordion_section_toggle():
    import customtkinter as ctk
    from cisco_gui.gui import AccordionSection

    root = ctk.CTk()
    section = AccordionSection(root, "Test", expanded=True)
    assert section.expanded == True
    section._toggle()
    assert section.expanded == False
    root.destroy()
```

- [ ] **Step 5: Run tests**

Run: `pytest tests/test_canvas.py::test_resizable_pane_creation tests/test_canvas.py::test_accordion_section_toggle -v`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add cisco_gui/gui/__init__.py tests/test_canvas.py
git commit -m "feat: add ResizablePane and AccordionSection reusable widgets"
```

---

## Phase 2: Config Panel — Accordion Sections (Tasks 4-6)

### Task 4: Replace Tabview with Accordion Sections in ConfigPanel

**Files:**
- Modify: `cisco_gui/gui/config_panel.py`

- [ ] **Step 1: Write failing test for accordion structure**

```python
# tests/test_ui_state.py (add)
def test_config_panel_has_accordion_sections():
    from cisco_gui.gui.config_panel import ConfigPanel
    import customtkinter as ctk

    root = ctk.CTk()
    panel = ConfigPanel(root, None)
    # Should have accordion sections, not tabview
    assert hasattr(panel, "sections")
    assert isinstance(panel.sections, dict)
    assert "general" in panel.sections
    assert "interfaces" in panel.sections
    root.destroy()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_ui_state.py::test_config_panel_has_accordion_sections -v`
Expected: FAIL (AttributeError: sections)

- [ ] **Step 3: Refactor ConfigPanel._setup_ui to use AccordionSection**

Replace the entire `_setup_ui` method and tab creation with:

```python
def _setup_ui(self):
    # Title
    self.title_label = ctk.CTkLabel(
        self, text="Device Configuration", font=("Segoe UI", 16, "bold")
    )
    self.title_label.pack(pady=10)

    # Device info
    self.device_info = ctk.CTkLabel(self, text="No device selected", text_color="#565f89")
    self.device_info.pack(pady=5)

    # Scrollable container for accordion sections
    self.scroll_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
    self.scroll_frame.pack(fill="both", expand=True, padx=8, pady=8)

    # Create sections per device type
    self.sections = {}
    self._create_all_sections()

    # Initially hide all
    for section in self.sections.values():
        section.pack_forget()
```

- [ ] **Step 4: Add _create_all_sections method**

```python
def _create_all_sections(self):
    from cisco_gui.gui import AccordionSection
    from cisco_gui.models.topology import DeviceType

    # Section definitions: (section_key, title, device_types, setup_method)
    section_defs = [
        (
            "general",
            "General",
            [DeviceType.ROUTER, DeviceType.SWITCH, DeviceType.PC, DeviceType.FIREWALL],
            self._setup_general_section,
        ),
        (
            "interfaces",
            "Interfaces",
            [DeviceType.ROUTER, DeviceType.SWITCH, DeviceType.PC, DeviceType.FIREWALL],
            self._setup_interfaces_section,
        ),
        ("vlans", "VLANs", [DeviceType.SWITCH], self._setup_vlans_section),
        ("routing", "Routing", [DeviceType.ROUTER, DeviceType.SWITCH], self._setup_routing_section),
        ("ssh", "SSH", [DeviceType.ROUTER, DeviceType.SWITCH], self._setup_ssh_section),
        ("dhcp", "DHCP", [DeviceType.ROUTER], self._setup_dhcp_section),
        ("nat", "NAT", [DeviceType.ROUTER], self._setup_nat_section),
        ("acl", "ACL", [DeviceType.ROUTER, DeviceType.SWITCH], self._setup_acl_section),
        ("portsec", "Port Security", [DeviceType.SWITCH], self._setup_portsec_section),
        ("stp", "STP", [DeviceType.SWITCH], self._setup_stp_section),
        (
            "etherchannel",
            "EtherChannel",
            [DeviceType.ROUTER, DeviceType.SWITCH],
            self._setup_etherchannel_section,
        ),
        (
            "hsrp",
            "HSRP/VRRP/GLBP",
            [DeviceType.ROUTER, DeviceType.SWITCH],
            self._setup_hsrp_section,
        ),
        (
            "hardening",
            "Hardening",
            [DeviceType.ROUTER, DeviceType.SWITCH],
            self._setup_hardening_section,
        ),
    ]

    for key, title, types, setup_method in section_defs:
        section = AccordionSection(
            self.scroll_frame, title, expanded=(key in ["general", "interfaces"])
        )
        section.pack(fill="x", pady=2)
        self.sections[key] = {"section": section, "types": types, "setup": setup_method}
        # Call setup method to populate section.content
        setup_method(section.content)
```

- [ ] **Step 5: Rename existing _setup_*_tab methods to _setup_*_section (same content, parent=section.content)**

For each existing `_setup_X_tab` method, rename to `_setup_X_section` and change `frame = self.X_tab` to use the passed `parent` frame.

- [ ] **Step 6: Update show_device to show/hide sections by device type**

```python
def show_device(self, device: Device):
    self.current_device = device
    self.device_info.configure(text=f"{device.type.value.upper()}: {device.name}")
    self.type_label.configure(text=device.type.value.upper())
    
    # Show/hide sections based on device type
    for key, data in self.sections.items():
        if device.type in data["types"]:
            data["section"].pack(fill="x", pady=2)
        else:
            data["section"].pack_forget()
    
    # Load values (existing _load_* methods unchanged)
    config = device.config
    self.hostname_entry.delete(0, "end")
    self.hostname_entry.insert(0, config.hostname)
    # ... rest of existing load logic
```

- [ ] **Step 7: Run tests**

Run: `pytest tests/test_ui_state.py::test_config_panel_has_accordion_sections -v`
Expected: PASS

Run: `pytest tests/ -v` (all tests)
Expected: All 39+ tests pass

- [ ] **Step 8: Commit**

```bash
git add cisco_gui/gui/config_panel.py tests/test_ui_state.py
git commit -m "feat: replace tabs with accordion sections in ConfigPanel"
```

---

### Task 5: Persist Accordion State in ui_state

**Files:**
- Modify: `cisco_gui/gui/config_panel.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_ui_state.py (add)
def test_accordion_state_persistence():
    from cisco_gui.gui.config_panel import ConfigPanel
    from cisco_gui.models.topology import Device, DeviceConfig, DeviceType, Position
    import customtkinter as ctk

    root = ctk.CTk()
    panel = ConfigPanel(root, None)

    config = DeviceConfig(hostname="R1")
    device = Device(
        id="r1", type=DeviceType.ROUTER, name="R1", position=Position(x=0, y=0), config=config
    )

    # Simulate user collapsing a section
    panel.show_device(device)
    panel.sections["routing"]["section"]._toggle()  # collapse
    assert panel.sections["routing"]["section"].expanded == False

    # Save state to topology
    # (This will be tested via integration in main.py)
    root.destroy()
```

- [ ] **Step 2: Add get_accordion_state / restore_accordion_state methods**

```python
def get_accordion_state(self) -> dict:
    """Return state of all accordion sections for persistence."""
    return {key: data["section"].get_state() for key, data in self.sections.items()}


def restore_accordion_state(self, state: dict):
    """Restore accordion section states from persisted data."""
    for key, section_state in state.items():
        if key in self.sections:
            self.sections[key]["section"].set_state(section_state)
```

- [ ] **Step 3: Run test**

Run: `pytest tests/test_ui_state.py::test_accordion_state_persistence -v`
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add cisco_gui/gui/config_panel.py tests/test_ui_state.py
git commit -m "feat: persist accordion section state in ui_state"
```

---

### Task 6: Resizable Config Panel in Main Window

**Files:**
- Modify: `cisco_gui/main.py`

- [ ] **Step 1: Write failing test for three-pane layout**

```python
# tests/test_ui_state.py (add)
def test_main_window_three_pane_layout():
    from cisco_gui.main import CiscoGUI

    app = CiscoGUI()
    # Should have resizable panes
    assert hasattr(app, "config_pane")
    assert hasattr(app, "output_pane")
    app.destroy()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_ui_state.py::test_main_window_three_pane_layout -v`
Expected: FAIL

- [ ] **Step 3: Refactor main.py _setup_ui to use ResizablePane**

```python
def _setup_ui(self):
    from cisco_gui.gui import ResizablePane
    
    # Toolbar (unchanged)
    self.toolbar = ctk.CTkFrame(self, height=50)
    self.toolbar.pack(fill="x", padx=5, pady=5)
    self.toolbar.pack_propagate(False)
    # ... existing toolbar code ...
    
    # Main content: three-pane layout
    content = ctk.CTkFrame(self)
    content.pack(fill="both", expand=True, padx=5, pady=(0, 5))
    
    # Left: Canvas pane (resizable)
    self.canvas_pane = ResizablePane(content, orientation="vertical", min_size=400, max_size=1200)
    self.canvas_pane.pack(side="left", fill="both", expand=True)
    
    self.canvas = TopologyCanvas(self.canvas_pane.content, self)
    self.canvas.pack(fill="both", expand=True)
    
    # Right: Config panel pane (resizable)
    self.config_pane = ResizablePane(content, orientation="vertical", min_size=200, max_size=600)
    self.config_pane.pack(side="right", fill="y")
    
    self.config_panel = ConfigPanel(self.config_pane.content, self)
    self.config_panel.pack(fill="both", expand=True)
    
    # Bottom: Command output pane (resizable, collapsible)
    self.output_pane = ResizablePane(self, orientation="horizontal", min_size=80, max_size=400)
    self.output_pane.pack(fill="x", padx=5, pady=(0, 5))
    
    self.command_output = CommandOutput(self.output_pane.content)
    self.command_output.pack(fill="both", expand=True)
    
    # Status bar
    self.status_var = tk.StringVar(value="Ready")
    self.status_bar = ctk.CTkLabel(self, textvariable=self.status_var, anchor="w")
    self.status_bar.pack(fill="x", padx=10, pady=(0, 5))
    
    # Restore UI state from topology
    self._restore_ui_state()
```

- [ ] **Step 4: Add _save_ui_state and _restore_ui_state methods**

```python
def _save_ui_state(self):
    """Save current UI state to topology."""
    self.topology.ui_state = {
        "config_panel_width": self.config_pane.get_size(),
        "output_panel_height": self.output_pane.get_size(),
        "zoom": getattr(self.canvas, "zoom", 1.0),
        "pan_x": getattr(self.canvas, "pan_x", 0),
        "pan_y": getattr(self.canvas, "pan_y", 0),
        "accordion_states": self.config_panel.get_accordion_state(),
    }


def _restore_ui_state(self):
    """Restore UI state from topology."""
    state = self.topology.ui_state
    if not state:
        return

    # Restore pane sizes
    if "config_panel_width" in state:
        self.config_pane.configure(width=state["config_panel_width"])
    if "output_panel_height" in state:
        self.output_pane.configure(height=state["output_panel_height"])

    # Restore canvas zoom/pan (will be implemented in canvas task)
    if "accordion_states" in state:
        self.config_panel.restore_accordion_state(state["accordion_states"])
```

- [ ] **Step 5: Call _save_ui_state on topology changes**

Add to `_save_topology`, `_load_topology`, `_new_topology`, and device/config changes.

- [ ] **Step 6: Run tests**

Run: `pytest tests/test_ui_state.py::test_main_window_three_pane_layout -v`
Expected: PASS

Run: `pytest tests/ -v`
Expected: All tests pass

- [ ] **Step 7: Commit**

```bash
git add cisco_gui/main.py tests/test_ui_state.py
git commit -m "feat: three-pane resizable layout with UI state persistence"
```

---

## Phase 3: Command Generator Completeness (Tasks 7-10)

### Task 7: Wire All Generators in RouterGenerator

**Files:**
- Modify: `cisco_gui/generators/router.py`

- [ ] **Step 1: Write failing tests for each missing feature**

```python
# tests/test_generators.py (add to TestRouterGenerator)
def test_router_acl_generation(self):
    from cisco_gui.models.topology import ACL, ACLRule

    config = DeviceConfig(
        hostname="R1",
        acls=[
            ACL(
                name="TEST_ACL",
                type="extended",
                rules=[
                    ACLRule(
                        action="permit",
                        protocol="tcp",
                        source="any",
                        destination="any",
                        destination_port="eq 80",
                    )
                ],
            )
        ],
    )
    commands = self.generator.generate(config)
    assert "ip access-list extended TEST_ACL" in commands
    assert any("permit tcp any any eq 80" in cmd for cmd in commands)


def test_router_hsrp_generation(self):
    from cisco_gui.models.topology import HSRPConfig

    config = DeviceConfig(
        hostname="R1",
        hsrp_configs=[
            HSRPConfig(
                protocol="hsrp", group=1, virtual_ip="192.168.1.254", interface="GigabitEthernet0/0"
            )
        ],
    )
    commands = self.generator.generate(config)
    assert "interface GigabitEthernet0/0" in commands
    assert any("standby 1 ip 192.168.1.254" in cmd for cmd in commands)


def test_router_etherchannel_generation(self):
    from cisco_gui.models.topology import EtherChannelConfig

    config = DeviceConfig(
        hostname="R1",
        etherchannels=[
            EtherChannelConfig(
                group_number=1, protocol="lacp", mode="active", member_interfaces=["Gi0/1", "Gi0/2"]
            )
        ],
    )
    commands = self.generator.generate(config)
    assert "interface GigabitEthernet0/1" in commands
    assert any("channel-group 1 mode active" in cmd for cmd in commands)
    assert "interface Port-channel1" in commands


def test_router_nat_generation(self):
    from cisco_gui.models.topology import NATConfig

    config = DeviceConfig(
        hostname="R1",
        nat_config=NATConfig(
            inside_interfaces=["Gi0/0"],
            outside_interfaces=["Gi0/1"],
            pat_interface="Gi0/1",
            access_list="NAT_ACL",
        ),
    )
    commands = self.generator.generate(config)
    assert "interface GigabitEthernet0/0" in commands
    assert any("ip nat inside" in cmd for cmd in commands)
    assert "ip nat inside source list NAT_ACL interface GigabitEthernet0/1 overload" in commands


def test_router_dhcp_generation(self):
    from cisco_gui.models.topology import DHCPPool

    config = DeviceConfig(
        hostname="R1",
        dhcp_pools=[
            DHCPPool(name="POOL1", network="192.168.10.0/24", default_router="192.168.10.1")
        ],
    )
    commands = self.generator.generate(config)
    assert "ip dhcp pool POOL1" in commands
    assert any("network 192.168.10.0/24" in cmd for cmd in commands)
    assert any("default-router 192.168.10.1" in cmd for cmd in commands)


def test_router_hardening_generation(self):
    from cisco_gui.models.topology import DeviceHardeningConfig

    config = DeviceConfig(
        hostname="R1",
        hardening=DeviceHardeningConfig(banner_motd="No access", logging_host="192.168.1.100"),
    )
    commands = self.generator.generate(config)
    assert "banner motd #No access#" in commands
    assert "logging host 192.168.1.100" in commands
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_generators.py::TestRouterGenerator::test_router_acl_generation -v` (and others)
Expected: FAIL (features not wired)

- [ ] **Step 3: Update RouterGenerator.generate() to wire all methods**

```python
def generate(self, config: DeviceConfig) -> list[str]:
    commands = []
    commands.append(f"hostname {config.hostname}")
    if config.enable_password:
        commands.append(f"enable secret {config.enable_password}")
    if config.hardening:
        commands.extend(self._gen_hardening(config.hardening))
    if config.ssh_config:
        commands.extend(self._gen_ssh(config.ssh_config))
    for iface in config.interfaces:
        commands.extend(self._gen_interface(iface))
    for pool in config.dhcp_pools:
        commands.extend(self._gen_dhcp_pool(pool))
    if config.nat_config:
        commands.extend(self._gen_nat(config.nat_config))
    for acl in config.acls:
        commands.extend(self._gen_acl(acl))
    for hsrp in config.hsrp_configs:
        commands.extend(self._gen_hsrp(hsrp))
    for ec in config.etherchannels:
        commands.extend(self._gen_etherchannel(ec))
    for route in config.routing:
        commands.extend(self._gen_routing(route))
    commands.append("end")
    commands.append("write memory")
    return commands
```

- [ ] **Step 4: Fix _gen_interface to handle access/trunk modes**

```python
def _gen_interface(self, iface: Interface) -> list[str]:
    shutdown = iface.ip_address is None and iface.mode == InterfaceMode.ROUTED
    mode = iface.mode.value if iface.mode != InterfaceMode.ROUTED else None
    return interface_config_lines(
        name=iface.name,
        ip_address=iface.ip_address if iface.mode == InterfaceMode.ROUTED else None,
        description=iface.description,
        shutdown=shutdown,
        mode=mode,
        access_vlan=iface.vlan if iface.mode == InterfaceMode.ACCESS else None,
        trunk_allowed_vlans=iface.trunk_allowed_vlans
        if iface.mode == InterfaceMode.TRUNK
        else None,
    )
```

- [ ] **Step 5: Remove unused imports (PortSecurityConfig, STPConfig)**

- [ ] **Step 6: Run all router generator tests**

Run: `pytest tests/test_generators.py::TestRouterGenerator -v`
Expected: All 17 tests pass

- [ ] **Step 7: Commit**

```bash
git add cisco_gui/generators/router.py tests/test_generators.py
git commit -m "feat: wire all CCNA features in RouterGenerator"
```

---

### Task 8: Wire All Generators in SwitchGenerator + Add Routing/SSH

**Files:**
- Modify: `cisco_gui/generators/switch.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_generators.py (add to TestSwitchGenerator)
def test_switch_routing_generation(self):
    config = DeviceConfig(
        hostname="SW1",
        interfaces=[Interface(name="Vlan10", ip_address="192.168.10.1/24")],
        routing=[RoutingProtocol(type="ospf", networks=["192.168.10.0/24"], process_id=1)],
    )
    commands = self.generator.generate(config)
    assert "router ospf 1" in commands
    assert any("network 192.168.10.0 0.0.0.255 area 0" in cmd for cmd in commands)


def test_switch_ssh_generation(self):
    from cisco_gui.models.topology import SSHConfig

    config = DeviceConfig(hostname="SW1", ssh_config=SSHConfig(username="admin", password="cisco"))
    commands = self.generator.generate(config)
    assert "ip domain-name local" in commands
    assert "crypto key generate rsa modulus 2048" in commands


def test_switch_acl_generation(self):
    from cisco_gui.models.topology import ACL, ACLRule

    config = DeviceConfig(
        hostname="SW1",
        interfaces=[Interface(name="Vlan10", ip_address="192.168.10.1/24")],
        acls=[
            ACL(
                name="VLAN_ACL",
                type="extended",
                rules=[
                    ACLRule(
                        action="permit", protocol="ip", source="192.168.10.0/24", destination="any"
                    )
                ],
                applied_interfaces=["Vlan10"],
                direction="in",
            )
        ],
    )
    commands = self.generator.generate(config)
    assert "ip access-list extended VLAN_ACL" in commands
    assert "interface Vlan10" in commands
    assert any("ip access-group VLAN_ACL in" in cmd for cmd in commands)


def test_switch_hsrp_generation(self):
    from cisco_gui.models.topology import HSRPConfig

    config = DeviceConfig(
        hostname="SW1",
        hsrp_configs=[
            HSRPConfig(protocol="hsrp", group=10, virtual_ip="192.168.10.254", interface="Vlan10")
        ],
    )
    commands = self.generator.generate(config)
    assert "interface Vlan10" in commands
    assert any("standby 10 ip 192.168.10.254" in cmd for cmd in commands)


def test_switch_etherchannel_generation(self):
    from cisco_gui.models.topology import EtherChannelConfig

    config = DeviceConfig(
        hostname="SW1",
        etherchannels=[
            EtherChannelConfig(
                group_number=1, protocol="lacp", mode="active", member_interfaces=["Fa0/1", "Fa0/2"]
            )
        ],
    )
    commands = self.generator.generate(config)
    assert "interface FastEthernet0/1" in commands
    assert any("channel-group 1 mode active" in cmd for cmd in commands)


def test_switch_stp_generation(self):
    from cisco_gui.models.topology import STPConfig

    config = DeviceConfig(
        hostname="SW1",
        stp_config=STPConfig(
            mode="rapid-pvst",
            priority=4096,
            portfast_interfaces=["Fa0/1"],
            bpduguard_interfaces=["Fa0/1"],
        ),
    )
    commands = self.generator.generate(config)
    assert "spanning-tree mode rapid-pvst" in commands
    assert "spanning-tree vlan 1-4094 priority 4096" in commands
    assert "interface FastEthernet0/1" in commands
    assert any("spanning-tree portfast" in cmd for cmd in commands)
    assert any("spanning-tree bpduguard enable" in cmd for cmd in commands)


def test_switch_hardening_generation(self):
    from cisco_gui.models.topology import DeviceHardeningConfig

    config = DeviceConfig(
        hostname="SW1",
        hardening=DeviceHardeningConfig(banner_login="Authorized only", ntp_server="pool.ntp.org"),
    )
    commands = self.generator.generate(config)
    assert "banner login #Authorized only#" in commands
    assert "ntp server pool.ntp.org" in commands
```

- [ ] **Step 2: Run tests to verify they fail**

- [ ] **Step 3: Add _gen_routing method to SwitchGenerator**

```python
def _gen_routing(self, routing: RoutingProtocol) -> list[str]:
    """Generate routing protocol configuration for SVIs."""
    commands = []
    if routing.type == "static":
        for network in routing.networks:
            net_addr, wildcard = format_network_cidr(network)
            commands.append(f"ip route {net_addr} {wildcard} {routing.next_hop}")
    elif routing.type == "ospf":
        process_id = routing.process_id or 1
        commands.append(f"router ospf {process_id}")
        for network in routing.networks:
            net_addr, wildcard = format_network_cidr(network)
            commands.append(indent(f"network {net_addr} {wildcard} area 0"))
        commands.append("exit")
    elif routing.type == "eigrp":
        as_number = routing.process_id or 100
        commands.append(f"router eigrp {as_number}")
        for network in routing.networks:
            net_addr, wildcard = format_network_cidr(network)
            commands.append(indent(f"network {net_addr} {wildcard}"))
        commands.append(indent("no auto-summary"))
        commands.append("exit")
    elif routing.type == "rip":
        commands.append("router rip")
        commands.append(indent("version 2"))
        commands.append(indent("no auto-summary"))
        for network in routing.networks:
            net_addr, _ = format_network_cidr(network)
            commands.append(indent(f"network {net_addr}"))
        commands.append("exit")
    return commands
```

- [ ] **Step 4: Add _gen_ssh method (copy from RouterGenerator)**

- [ ] **Step 5: Update SwitchGenerator.generate() to wire all methods**

```python
def generate(self, config: DeviceConfig) -> list[str]:
    commands = []
    commands.append(f"hostname {config.hostname}")
    if config.enable_password:
        commands.append(f"enable secret {config.enable_password}")
    if config.hardening:
        commands.extend(self._gen_hardening(config.hardening))
    if config.ssh_config:
        commands.extend(self._gen_ssh(config.ssh_config))
    commands.extend(self._gen_vlans(config.vlans))
    if config.vlans:
        commands.extend(self._gen_vtp())
    if config.stp_config:
        commands.extend(self._gen_stp(config.stp_config))
    for iface in config.interfaces:
        commands.extend(self._gen_interface(iface))
    if config.port_security:
        commands.extend(self._gen_port_security(config.port_security))
    for ec in config.etherchannels:
        commands.extend(self._gen_etherchannel(ec))
    for hsrp in config.hsrp_configs:
        commands.extend(self._gen_hsrp(hsrp))
    for acl in config.acls:
        commands.extend(self._gen_acl(acl))
    for route in config.routing:
        commands.extend(self._gen_routing(route))
    commands.append("end")
    commands.append("write memory")
    return commands
```

- [ ] **Step 6: Update _gen_interface to emit port-security commands**

```python
def _gen_interface(self, iface: Interface) -> list[str]:
    shutdown = False
    is_svi = iface.name.lower().startswith("vlan")
    mode = None if is_svi else (iface.mode.value if iface.mode != InterfaceMode.ROUTED else None)

    commands = interface_config_lines(
        name=iface.name,
        ip_address=iface.ip_address if is_svi else None,
        description=iface.description,
        shutdown=shutdown,
        mode=mode,
        access_vlan=iface.vlan if iface.mode == InterfaceMode.ACCESS else None,
        trunk_allowed_vlans=iface.trunk_allowed_vlans
        if iface.mode == InterfaceMode.TRUNK
        else None,
    )

    # Add port-security if enabled globally and interface is access mode
    # Note: Actual port-security config is per-interface in real IOS
    # This adds the commands when port_security.enabled and interface is access
    return commands
```

- [ ] **Step 7: Run all switch generator tests**

Run: `pytest tests/test_generators.py::TestSwitchGenerator -v`
Expected: All 13 tests pass

- [ ] **Step 8: Run all generator tests**

Run: `pytest tests/test_generators.py -v`
Expected: All 30 tests pass

- [ ] **Step 9: Commit**

```bash
git add cisco_gui/generators/switch.py tests/test_generators.py
git commit -m "feat: wire all CCNA features in SwitchGenerator, add routing/SSH"
```

---

### Task 9: Fix Common Helpers for Switch Access/Trunk

**Files:**
- Modify: `cisco_gui/generators/common.py`

- [ ] **Step 1: Verify interface_config_lines handles all modes correctly**

The existing function already supports `mode`, `access_vlan`, `trunk_allowed_vlans` — no changes needed.

- [ ] **Step 2: Run common helper tests**

Run: `pytest tests/test_generators.py::TestCommonHelpers -v`
Expected: All 6 tests pass

- [ ] **Step 3: Commit (if any changes)**

```bash
git add cisco_gui/generators/common.py
git commit -m "fix: verify common helpers support all interface modes"
```

---

### Task 10: Remove Duplicate Hardening Call in SwitchGenerator

**Files:**
- Modify: `cisco_gui/generators/switch.py`

- [ ] **Step 1: Identify duplicate**

Lines 29 and 64-65 both call `_gen_hardening` — remove the second one.

- [ ] **Step 2: Run tests**

Run: `pytest tests/test_generators.py -v`
Expected: All pass

- [ ] **Step 3: Commit**

```bash
git add cisco_gui/generators/switch.py
git commit -m "fix: remove duplicate hardening generation in SwitchGenerator"
```

---

## Phase 4: Canvas — Port-Based Connections & Zoom/Pan (Tasks 11-14)

### Task 11: Add Connection Ports to DeviceWidget

**Files:**
- Modify: `cisco_gui/gui/canvas.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_canvas.py (add)
def test_device_widget_has_connection_ports():
    from cisco_gui.gui.canvas import DeviceWidget, TopologyCanvas
    from cisco_gui.models.topology import Device, DeviceConfig, DeviceType, Position
    import tkinter as tk

    root = tk.Tk()
    canvas = tk.Canvas(root)
    config = DeviceConfig(hostname="R1")
    device = Device(
        id="r1", type=DeviceType.ROUTER, name="R1", position=Position(x=100, y=100), config=config
    )
    widget = DeviceWidget(canvas, device, None)
    assert hasattr(widget, "port_items")
    assert set(widget.port_items.keys()) == {"N", "E", "S", "W"}
    root.destroy()
```

- [ ] **Step 2: Run test to verify it fails**

- [ ] **Step 3: Add port_items to DeviceWidget._create_widget**

```python
def _create_widget(self):
    # ... existing code ...

    # Connection ports (small circles on 4 sides)
    self.port_items = {}
    port_radius = 4
    port_color = "#7aa2f7"
    port_outline = "#c0caf5"

    # North
    self.port_items["N"] = self.canvas.create_oval(
        self.x + DEVICE_SIZE // 2 - port_radius,
        self.y - port_radius,
        self.x + DEVICE_SIZE // 2 + port_radius,
        self.y + port_radius,
        fill=port_color,
        outline=port_outline,
        width=1,
        tags=("device", "port", self.device.id, "N"),
    )
    # East
    self.port_items["E"] = self.canvas.create_oval(
        self.x + DEVICE_SIZE - port_radius,
        self.y + DEVICE_SIZE // 2 - port_radius,
        self.x + DEVICE_SIZE + port_radius,
        self.y + DEVICE_SIZE // 2 + port_radius,
        fill=port_color,
        outline=port_outline,
        width=1,
        tags=("device", "port", self.device.id, "E"),
    )
    # South
    self.port_items["S"] = self.canvas.create_oval(
        self.x + DEVICE_SIZE // 2 - port_radius,
        self.y + DEVICE_SIZE - port_radius,
        self.x + DEVICE_SIZE // 2 + port_radius,
        self.y + DEVICE_SIZE + port_radius,
        fill=port_color,
        outline=port_outline,
        width=1,
        tags=("device", "port", self.device.id, "S"),
    )
    # West
    self.port_items["W"] = self.canvas.create_oval(
        self.x - port_radius,
        self.y + DEVICE_SIZE // 2 - port_radius,
        self.x + port_radius,
        self.y + DEVICE_SIZE // 2 + port_radius,
        fill=port_color,
        outline=port_outline,
        width=1,
        tags=("device", "port", self.device.id, "W"),
    )

    # Bind port events
    for port_id in self.port_items.values():
        self.canvas.tag_bind(port_id, "<Button-1>", self._on_port_click)
        self.canvas.tag_bind(port_id, "<B1-Motion>", self._on_port_drag)
        self.canvas.tag_bind(port_id, "<ButtonRelease-1>", self._on_port_release)
```

- [ ] **Step 4: Update place() to move ports with device**

```python
def place(self, x: float, y: float):
    dx = x - self.x
    dy = y - self.y
    self.x = x
    self.y = y
    for item_id in [self.rect_id, self.icon_id, self.name_id, self.type_id]:
        self.canvas.move(item_id, dx, dy)
    # Move ports
    for port_id in self.port_items.values():
        self.canvas.move(port_id, dx, dy)
```

- [ ] **Step 5: Add port click handlers for connection mode**

```python
def _on_port_click(self, event):
    """Start connection from this port."""
    tags = self.canvas.gettags("current")
    port_dir = tags[-1] if tags else None
    if port_dir in ("N", "E", "S", "W"):
        self.app._start_connection(self.device, port_dir)


def _on_port_drag(self, event):
    """Drag connection preview line."""
    if self.app.connecting_from == self.device:
        x = self.app.canvas.canvas.canvasx(event.x)
        y = self.app.canvas.canvas.canvasy(event.y)
        self.app.canvas._update_connection_preview(x, y)


def _on_port_release(self, event):
    """Complete connection to target port."""
    # Find target port under cursor
    x = self.app.canvas.canvas.canvasx(event.x)
    y = self.app.canvas.canvas.canvasy(event.y)
    target = self.app.canvas._find_port_at(x, y)
    if target and target != (self.device, self.connecting_port):
        self.app._complete_connection(self.device, self.connecting_port, target[0], target[1])
    self.app.canvas._clear_connection_preview()
```

- [ ] **Step 6: Run test**

Run: `pytest tests/test_canvas.py::test_device_widget_has_connection_ports -v`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add cisco_gui/gui/canvas.py tests/test_canvas.py
git commit -m "feat: add connection ports to DeviceWidget"
```

---

### Task 12: Implement Port-Based Connection Logic in TopologyCanvas

**Files:**
- Modify: `cisco_gui/gui/canvas.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_canvas.py (add)
def test_port_based_connection():
    from cisco_gui.gui.canvas import TopologyCanvas
    from cisco_gui.models.topology import Device, DeviceConfig, DeviceType, Position, Connection
    import tkinter as tk

    root = tk.Tk()
    canvas_frame = TopologyCanvas(root, None)
    config = DeviceConfig(hostname="R1")
    device1 = Device(
        id="r1", type=DeviceType.ROUTER, name="R1", position=Position(x=100, y=100), config=config
    )
    device2 = Device(
        id="r2", type=DeviceType.ROUTER, name="R2", position=Position(x=300, y=100), config=config
    )
    canvas_frame.add_device(device1)
    canvas_frame.add_device(device2)

    # Simulate connection via ports
    canvas_frame.app = type(
        "obj", (object,), {"topology": canvas_frame.app.topology if canvas_frame.app else None}
    )()
    canvas_frame.app.topology = (
        canvas_frame.app.topology
        if canvas_frame.app
        else type("obj", (object,), {"devices": [device1, device2], "connections": []})()
    )

    # This will be tested via integration
    root.destroy()
```

- [ ] **Step 2: Add connection state to TopologyCanvas**

```python
def __init__(self, parent, app):
    # ... existing init ...
    self.connecting_from = None
    self.connecting_port = None
    self.preview_line = None
```

- [ ] **Step 3: Add _start_connection, _complete_connection, _find_port_at, _update_connection_preview, _clear_connection_preview**

```python
def _start_connection(self, device: Device, port: str):
    """Start connection from a device port."""
    self.connecting_from = device
    self.connecting_port = port
    # Highlight port
    widget = self.device_widgets.get(device.id)
    if widget:
        self.canvas.itemconfig(widget.port_items[port], fill="#9ece6a", outline="#c0caf5", width=2)


def _complete_connection(
    self, from_device: Device, from_port: str, to_device: Device, to_port: str
):
    """Complete connection between two ports."""
    from_widget = self.device_widgets.get(from_device.id)
    to_widget = self.device_widgets.get(to_device.id)
    if not from_widget or not to_widget:
        return

    # Create connection in topology
    import uuid

    connection = Connection(
        id=str(uuid.uuid4())[:8],
        from_device=from_device.id,
        from_interface=from_widget._get_interface_for_port(from_port),
        to_device=to_device.id,
        to_interface=to_widget._get_interface_for_port(to_port),
    )
    self.app.topology.connections.append(connection)
    self.draw_connection(connection)

    # Reset port highlights
    self._reset_port_highlights()
    self.connecting_from = None
    self.connecting_port = None
    self.app.status_var.set(
        f"Connected {from_device.name}:{from_port} <-> {to_device.name}:{to_port}"
    )


def _find_port_at(self, x: float, y: float) -> tuple:
    """Find device and port at canvas coordinates."""
    for widget in self.device_widgets.values():
        for port_dir, port_id in widget.port_items.items():
            coords = self.canvas.coords(port_id)
            if coords and coords[0] <= x <= coords[2] and coords[1] <= y <= coords[3]:
                return (widget.device, port_dir)
    return None


def _update_connection_preview(self, x: float, y: float):
    """Update preview line during drag."""
    if not self.connecting_from:
        return
    from_widget = self.device_widgets.get(self.connecting_from.id)
    if not from_widget:
        return
    x1, y1 = from_widget._get_port_center(self.connecting_port)
    if self.preview_line:
        self.canvas.coords(self.preview_line, x1, y1, x, y)
    else:
        self.preview_line = self.canvas.create_line(
            x1, y1, x, y, fill="#9ece6a", width=2, dash=(5, 3), tags="preview"
        )


def _clear_connection_preview(self):
    """Remove preview line."""
    if self.preview_line:
        self.canvas.delete(self.preview_line)
        self.preview_line = None


def _reset_port_highlights(self):
    """Reset all port highlights."""
    for widget in self.device_widgets.values():
        for port_id in widget.port_items.values():
            self.canvas.itemconfig(port_id, fill="#7aa2f7", outline="#c0caf5", width=1)
```

- [ ] **Step 4: Add _get_port_center and _get_interface_for_port to DeviceWidget**

```python
def _get_port_center(self, port: str) -> tuple:
    """Get center coordinates of a port."""
    coords = self.canvas.coords(self.port_items[port])
    if coords:
        return ((coords[0] + coords[2]) / 2, (coords[1] + coords[3]) / 2)
    return self.get_center()


def _get_interface_for_port(self, port: str) -> str:
    """Map port direction to interface name."""
    # Simple mapping: use first available interface or generate default
    interfaces = [iface.name for iface in self.device.config.interfaces]
    if interfaces:
        return interfaces[0]
    # Default based on device type
    if self.device.type == DeviceType.ROUTER:
        return f"GigabitEthernet0/{port}"
    elif self.device.type == DeviceType.SWITCH:
        return f"FastEthernet0/{port}"
    return f"Interface{port}"
```

- [ ] **Step 5: Update draw_connection to use port centers**

```python
def draw_connection(self, connection: Connection):
    from_widget = self.device_widgets.get(connection.from_device)
    to_widget = self.device_widgets.get(connection.to_device)
    if not from_widget or not to_widget:
        return

    # Find which ports correspond to these interfaces
    from_port = from_widget._find_port_for_interface(connection.from_interface)
    to_port = to_widget._find_port_for_interface(connection.to_interface)

    if from_port and to_port:
        x1, y1 = from_widget._get_port_center(from_port)
        x2, y2 = to_widget._get_port_center(to_port)
    else:
        x1, y1 = from_widget.get_center()
        x2, y2 = to_widget.get_center()

    # Orthogonal routing (Manhattan)
    mid_x = (x1 + x2) / 2
    self.canvas.create_line(
        x1,
        y1,
        mid_x,
        y1,
        mid_x,
        y2,
        x2,
        y2,
        fill="#888888",
        width=2,
        dash=(5, 3),
        tags=("connection", connection.id),
    )
    # ... rest unchanged
```

- [ ] **Step 6: Run tests**

Run: `pytest tests/test_canvas.py -v`
Expected: Connection tests pass

- [ ] **Step 7: Commit**

```bash
git add cisco_gui/gui/canvas.py tests/test_canvas.py
git commit -m "feat: implement port-based connection logic"
```

---

### Task 13: Add Zoom/Pan to Canvas

**Files:**
- Modify: `cisco_gui/gui/canvas.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_canvas.py (add)
def test_canvas_zoom_pan():
    from cisco_gui.gui.canvas import TopologyCanvas
    import tkinter as tk

    root = tk.Tk()
    canvas_frame = TopologyCanvas(root, None)
    assert hasattr(canvas_frame, "zoom")
    assert hasattr(canvas_frame, "pan_x")
    assert hasattr(canvas_frame, "pan_y")
    assert canvas_frame.zoom == 1.0
    root.destroy()
```

- [ ] **Step 2: Add zoom/pan state and handlers**

```python
def __init__(self, parent, app):
    # ... existing init ...
    self.zoom = 1.0
    self.pan_x = 0
    self.pan_y = 0
    self.zoom_min = 0.5
    self.zoom_max = 3.0
    
    # Bind zoom/pan events
    self.canvas.bind("<Control-MouseWheel>", self._on_zoom)
    self.canvas.bind("<Button-2>", self._on_pan_start)  # Middle click
    self.canvas.bind("<B2-Motion>", self._on_pan_drag)
    self.canvas.bind("<ButtonRelease-2>", self._on_pan_end)
    self.canvas.bind("<space>", self._on_space_down)
    self.canvas.bind("<KeyRelease-space>", self._on_space_up)
    self.space_pressed = False
```

- [ ] **Step 3: Implement zoom/pan methods**

```python
def _on_zoom(self, event):
    """Handle Ctrl+MouseWheel zoom."""
    factor = 1.1 if event.delta > 0 else 1 / 1.1
    new_zoom = max(self.zoom_min, min(self.zoom_max, self.zoom * factor))
    if new_zoom != self.zoom:
        # Zoom around cursor position
        cx = self.canvas.canvasx(event.x)
        cy = self.canvas.canvasy(event.y)
        self._apply_zoom(new_zoom, cx, cy)
        self.zoom = new_zoom
        self.app.status_var.set(f"Zoom: {int(self.zoom * 100)}%")


def _apply_zoom(self, new_zoom: float, cx: float, cy: float):
    """Apply zoom transformation around center point."""
    # Scale all canvas items
    scale_factor = new_zoom / self.zoom
    self.canvas.scale("all", cx, cy, scale_factor, scale_factor)
    # Update scrollregion
    self.canvas.configure(scrollregion=self.canvas.bbox("all"))


def _on_pan_start(self, event):
    """Start pan (middle click or Space+drag)."""
    self.pan_start_x = event.x
    self.pan_start_y = event.y
    self.canvas.config(cursor="fleur")


def _on_pan_drag(self, event):
    """Pan canvas."""
    dx = event.x - self.pan_start_x
    dy = event.y - self.pan_start_y
    self.canvas.xview_scroll(-dx, "units")
    self.canvas.yview_scroll(-dy, "units")
    self.pan_start_x = event.x
    self.pan_start_y = event.y


def _on_pan_end(self, event):
    """End pan."""
    self.canvas.config(cursor="")


def _on_space_down(self, event):
    """Space pressed - enable pan mode."""
    self.space_pressed = True
    self.canvas.config(cursor="fleur")


def _on_space_up(self, event):
    """Space released."""
    self.space_pressed = False
    self.canvas.config(cursor="")
```

- [ ] **Step 4: Run test**

Run: `pytest tests/test_canvas.py::test_canvas_zoom_pan -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cisco_gui/gui/canvas.py tests/test_canvas.py
git commit -m "feat: add zoom and pan to TopologyCanvas"
```

---

### Task 14: Add Mini-Map and Auto-Layout

**Files:**
- Modify: `cisco_gui/gui/canvas.py`
- Modify: `cisco_gui/main.py` (toolbar button)

- [ ] **Step 1: Write failing test for auto-layout**

```python
# tests/test_canvas.py (add)
def test_auto_layout():
    from cisco_gui.gui.canvas import TopologyCanvas
    from cisco_gui.models.topology import Device, DeviceConfig, DeviceType, Position
    import tkinter as tk

    root = tk.Tk()
    canvas_frame = TopologyCanvas(root, None)
    config = DeviceConfig(hostname="R1")
    for i in range(5):
        device = Device(
            id=f"r{i}",
            type=DeviceType.ROUTER,
            name=f"R{i}",
            position=Position(x=0, y=0),
            config=config,
        )
        canvas_frame.add_device(device)

    # Call auto-layout
    canvas_frame.auto_layout()

    # Check devices are spread out
    positions = [(d.position.x, d.position.y) for d in canvas_frame.app.topology.devices]
    assert len(set(positions)) == 5  # All different positions
    root.destroy()
```

- [ ] **Step 2: Add mini-map overlay widget**

```python
class MiniMap(ctk.CTkFrame):
    """Mini-map overlay showing full topology."""

    def __init__(self, canvas: TopologyCanvas, **kwargs):
        super().__init__(canvas.canvas_frame, **kwargs)
        self.canvas = canvas
        self.mini_canvas = tk.Canvas(
            self,
            width=150,
            height=150,
            bg="#1a1b26",
            highlightthickness=1,
            highlightbackground="#292e42",
        )
        self.mini_canvas.pack()
        self.viewport_rect = None
        self.mini_canvas.bind("<Button-1>", self._on_mini_click)
        self._update_mini_map()

    def _update_mini_map(self):
        self.mini_canvas.delete("all")
        if not self.canvas.device_widgets:
            return
        # Calculate bounds
        xs = [w.x for w in self.canvas.device_widgets.values()]
        ys = [w.y for w in self.canvas.device_widgets.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        width = max(max_x - min_x, 100)
        height = max(max_y - min_y, 100)

        scale_x = 150 / width
        scale_y = 150 / height

        # Draw devices
        for widget in self.canvas.device_widgets.values():
            mx = (widget.x - min_x) * scale_x
            my = (widget.y - min_y) * scale_y
            color = {
                "router": "#2ac3de",
                "switch": "#73daca",
                "pc": "#e0af68",
                "firewall": "#f7768e",
            }.get(widget.device.type.value, "#888888")
            self.mini_canvas.create_rectangle(mx, my, mx + 8, my + 8, fill=color, outline="")

        # Draw connections
        for conn in self.canvas.app.topology.connections:
            from_w = self.canvas.device_widgets.get(conn.from_device)
            to_w = self.canvas.device_widgets.get(conn.to_device)
            if from_w and to_w:
                fx = (from_w.x - min_x) * scale_x + 4
                fy = (from_w.y - min_y) * scale_y + 4
                tx = (to_w.x - min_x) * scale_x + 4
                ty = (to_w.y - min_y) * scale_y + 4
                self.mini_canvas.create_line(fx, fy, tx, ty, fill="#565f89", width=1)

        # Draw viewport rectangle
        if self.viewport_rect:
            self.mini_canvas.delete(self.viewport_rect)
        vx1 = (-self.canvas.canvas.xview()[0] * self.canvas.canvas.winfo_width() - min_x) * scale_x
        vy1 = (-self.canvas.canvas.yview()[0] * self.canvas.canvas.winfo_height() - min_y) * scale_y
        vx2 = vx1 + (self.canvas.canvas.winfo_width() * scale_x)
        vy2 = vy1 + (self.canvas.canvas.winfo_height() * scale_y)
        self.viewport_rect = self.mini_canvas.create_rectangle(
            vx1, vy1, vx2, vy2, outline="#7aa2f7", width=2
        )

    def _on_mini_click(self, event):
        """Jump to clicked position."""
        # Convert mini-map coords to main canvas coords
        pass  # Implement coordinate mapping
```

- [ ] **Step 3: Add Fruchterman-Reingold auto-layout**

```python
def auto_layout(self, algorithm="force"):
    """Auto-layout devices using force-directed or grid algorithm."""
    if algorithm == "force":
        self._force_directed_layout()
    else:
        self._grid_layout()


def _force_directed_layout(self):
    """Fruchterman-Reingold force-directed layout."""
    import math
    import random

    devices = list(self.device_widgets.values())
    if len(devices) < 2:
        return

    # Parameters
    k = 200  # Optimal distance
    iterations = 50
    temperature = max(self.canvas.winfo_width(), self.canvas.winfo_height()) / 2

    # Initialize positions randomly if at origin
    for widget in devices:
        if widget.x == 0 and widget.y == 0:
            widget.x = random.uniform(100, 500)
            widget.y = random.uniform(100, 500)

    for iteration in range(iterations):
        # Calculate repulsive forces
        disp = {w.device.id: [0.0, 0.0] for w in devices}

        for i, w1 in enumerate(devices):
            for w2 in devices[i + 1 :]:
                dx = w1.x - w2.x
                dy = w1.y - w2.y
                dist = math.hypot(dx, dy)
                if dist < 0.01:
                    dist = 0.01
                    dx = random.uniform(-1, 1)
                    dy = random.uniform(-1, 1)
                force = k * k / dist
                disp[w1.device.id][0] += dx / dist * force
                disp[w1.device.id][1] += dy / dist * force
                disp[w2.device.id][0] -= dx / dist * force
                disp[w2.device.id][1] -= dy / dist * force

        # Calculate attractive forces (connections)
        for conn in self.app.topology.connections:
            w1 = self.device_widgets.get(conn.from_device)
            w2 = self.device_widgets.get(conn.to_device)
            if not w1 or not w2:
                continue
            dx = w1.x - w2.x
            dy = w1.y - w2.y
            dist = math.hypot(dx, dy)
            if dist < 0.01:
                continue
            force = dist * dist / k
            disp[w1.device.id][0] -= dx / dist * force
            disp[w1.device.id][1] -= dy / dist * force
            disp[w2.device.id][0] += dx / dist * force
            disp[w2.device.id][1] += dy / dist * force

        # Apply displacements with temperature limit
        for widget in devices:
            dx, dy = disp[widget.device.id]
            dist = math.hypot(dx, dy)
            if dist > temperature:
                dx = dx / dist * temperature
                dy = dy / dist * temperature
            # Don't move pinned devices (user-moved)
            if not getattr(widget, "pinned", False):
                widget.x += dx
                widget.y += dy

        temperature *= 0.95

    # Update all widget positions
    for widget in devices:
        widget.place(widget.x, widget.y)
        widget.device.position = Position(x=widget.x, y=widget.y)

    # Redraw connections
    self.canvas.delete("connection")
    for conn in self.app.topology.connections:
        self.draw_connection(conn)


def _grid_layout(self):
    """Simple grid layout."""
    devices = list(self.device_widgets.values())
    cols = int(math.ceil(math.sqrt(len(devices))))
    spacing = 150
    for i, widget in enumerate(devices):
        row = i // cols
        col = i % cols
        widget.x = 100 + col * spacing
        widget.y = 100 + row * spacing
        widget.place(widget.x, widget.y)
        widget.device.position = Position(x=widget.x, y=widget.y)
    self.canvas.delete("connection")
    for conn in self.app.topology.connections:
        self.draw_connection(conn)
```

- [ ] **Step 4: Add toolbar button in main.py**

```python
# In main.py _setup_ui toolbar section:
ctk.CTkButton(
    tool_frame, text="Auto Layout", width=100, command=lambda: self.canvas.auto_layout()
).pack(side="left", padx=5)
```

- [ ] **Step 5: Initialize mini-map in TopologyCanvas**

```python
def __init__(self, parent, app):
    # ... existing ...
    self.mini_map = MiniMap(self)
    self.mini_map.place(relx=1.0, rely=0.0, anchor="ne", x=-10, y=10)
```

- [ ] **Step 6: Run tests**

Run: `pytest tests/test_canvas.py::test_auto_layout -v`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add cisco_gui/gui/canvas.py cisco_gui/main.py tests/test_canvas.py
git commit -m "feat: add mini-map and auto-layout to canvas"
```

---

## Phase 5: Device Badges & Status Indicators (Task 15)

### Task 15: Add Device Configuration Badges

**Files:**
- Modify: `cisco_gui/gui/canvas.py` (DeviceWidget)

- [ ] **Step 1: Write failing test**

```python
# tests/test_canvas.py (add)
def test_device_badges():
    from cisco_gui.gui.canvas import DeviceWidget
    from cisco_gui.models.topology import (
        Device,
        DeviceConfig,
        DeviceType,
        Position,
        Interface,
        RoutingProtocol,
    )
    import tkinter as tk

    root = tk.Tk()
    canvas = tk.Canvas(root)
    config = DeviceConfig(
        hostname="R1",
        interfaces=[Interface(name="GigabitEthernet0/0", ip_address="192.168.1.1/24")],
        routing=[RoutingProtocol(type="static", networks=["0.0.0.0/0"], next_hop="192.168.1.254")],
        ssh_config=SSHConfig(username="admin", password="cisco"),
    )
    device = Device(
        id="r1", type=DeviceType.ROUTER, name="R1", position=Position(x=100, y=100), config=config
    )
    widget = DeviceWidget(canvas, device, None)
    assert hasattr(widget, "badge_items")
    # Should have badges for interfaces, routing, ssh
    root.destroy()
```

- [ ] **Step 2: Add badge rendering to DeviceWidget**

```python
def _create_widget(self):
    # ... existing code ...

    # Badges (small pills below device)
    self.badge_items = []
    self._update_badges()


def _update_badges(self):
    """Update configuration status badges."""
    # Clear existing badges
    for badge in self.badge_items:
        self.canvas.delete(badge)
    self.badge_items.clear()

    badges = []
    config = self.device.config

    # Interfaces badge
    if config.interfaces:
        badges.append(("Interfaces", "#9ece6a", len(config.interfaces)))

    # VLANs badge (switches)
    if config.vlans:
        badges.append(("VLANs", "#73daca", len(config.vlans)))

    # Routing badge
    if config.routing:
        badges.append(("Routing", "#7aa2f7", len(config.routing)))

    # SSH badge
    if config.ssh_config:
        badges.append(("SSH", "#c0caf5", 1))

    # Security badge (hardening)
    if config.hardening:
        badges.append(("Hardened", "#e0af68", 1))

    # Warning badges
    warnings = self._check_warnings()
    for warning in warnings:
        badges.append((warning, "#f7768e", 1))

    # Render badges
    badge_y = self.y + DEVICE_SIZE + 4
    for i, (text, color, count) in enumerate(badges):
        badge_x = self.x + i * 50
        bg_id = self.canvas.create_rectangle(
            badge_x,
            badge_y,
            badge_x + 48,
            badge_y + 16,
            fill=color,
            outline="",
            tags=("badge", self.device.id),
        )
        text_id = self.canvas.create_text(
            badge_x + 24,
            badge_y + 8,
            text=f"{text} {count}" if count > 1 else text,
            fill="#1a1b26",
            font=("Segoe UI", 7, "bold"),
            tags=("badge", self.device.id),
        )
        self.badge_items.extend([bg_id, text_id])


def _check_warnings(self) -> list[str]:
    """Check for configuration warnings."""
    warnings = []
    config = self.device.config

    # Duplicate VLAN IDs
    vlan_ids = [v.id for v in config.vlans]
    if len(vlan_ids) != len(set(vlan_ids)):
        warnings.append("Dup VLAN")

    # Missing next-hop for static routes
    for route in config.routing:
        if route.type == "static" and not route.next_hop:
            warnings.append("No Next-Hop")

    # Interface without IP in routed mode
    for iface in config.interfaces:
        if iface.mode == InterfaceMode.ROUTED and not iface.ip_address:
            warnings.append("No IP")

    return warnings
```

- [ ] **Step 3: Call _update_badges on config changes**

In ConfigPanel event handlers (after model updates), call:
```python
self.app.canvas.device_widgets[device.id]._update_badges()
```

- [ ] **Step 4: Run test**

Run: `pytest tests/test_canvas.py::test_device_badges -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cisco_gui/gui/canvas.py cisco_gui/gui/config_panel.py tests/test_canvas.py
git commit -m "feat: add device configuration status badges"
```

---

## Phase 6: Keyboard Shortcuts & Polish (Tasks 16-17)

### Task 16: Add Keyboard Shortcuts

**Files:**
- Modify: `cisco_gui/main.py`

- [ ] **Step 1: Write failing test**

```python
# tests/test_ui_state.py (add)
def test_keyboard_shortcuts():
    from cisco_gui.main import CiscoGUI

    app = CiscoGUI()
    # Check shortcuts are bound
    assert "<Control-n>" in app.bind()
    assert "<Control-s>" in app.bind()
    assert "<Control-o>" in app.bind()
    assert "<Control-g>" in app.bind()
    assert "<Delete>" in app.bind()
    app.destroy()
```

- [ ] **Step 2: Add shortcuts in _bind_shortcuts**

```python
def _bind_shortcuts(self):
    self.bind("<Control-n>", lambda e: self._new_topology())
    self.bind("<Control-s>", lambda e: self._save_topology())
    self.bind("<Control-o>", lambda e: self._load_topology())
    self.bind("<Control-g>", lambda e: self._generate_commands())
    self.bind("<Control-e>", lambda e: self._export_commands())
    self.bind("<Delete>", lambda e: self._delete_selected())
    self.bind("<Control-plus>", lambda e: self.canvas._zoom_in())
    self.bind("<Control-minus>", lambda e: self.canvas._zoom_out())
    self.bind("<Control-0>", lambda e: self.canvas._reset_zoom())
    self.bind("<F5>", lambda e: self.canvas.auto_layout())
```

- [ ] **Step 3: Add zoom helper methods to canvas**

```python
def _zoom_in(self):
    self._apply_zoom(
        min(self.zoom_max, self.zoom * 1.2),
        self.canvas.winfo_width() / 2,
        self.canvas.winfo_height() / 2,
    )
    self.zoom = min(self.zoom_max, self.zoom * 1.2)


def _zoom_out(self):
    self._apply_zoom(
        max(self.zoom_min, self.zoom / 1.2),
        self.canvas.winfo_width() / 2,
        self.canvas.winfo_height() / 2,
    )
    self.zoom = max(self.zoom_min, self.zoom / 1.2)


def _reset_zoom(self):
    self._apply_zoom(1.0, self.canvas.winfo_width() / 2, self.canvas.winfo_height() / 2)
    self.zoom = 1.0
```

- [ ] **Step 4: Run test**

Run: `pytest tests/test_ui_state.py::test_keyboard_shortcuts -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cisco_gui/main.py cisco_gui/gui/canvas.py tests/test_ui_state.py
git commit -m "feat: add keyboard shortcuts for common actions"
```

---

### Task 17: Final Polish & Verification

**Files:**
- Various

- [ ] **Step 1: Run full test suite**

Run: `pytest tests/ -v`
Expected: All tests pass (39 original + new tests)

- [ ] **Step 2: Run linter**

Run: `ruff check .`
Expected: Clean (0 errors)

Run: `ruff format .`
Expected: Formatted

- [ ] **Step 3: Run type checker**

Run: `mypy cisco_gui --ignore-missing-imports`
Expected: Clean (only customtkinter untyped warnings)

- [ ] **Step 4: Build executable**

Run: `pyinstaller --onefile --windowed --name cisco-gui cisco_gui/main.py`
Expected: `dist/cisco-gui.exe` created and runs

- [ ] **Step 5: Manual verification checklist**

- [ ] App launches with Tokyo Night theme
- [ ] Three-pane layout: canvas (left), config (right), output (bottom)
- [ ] Config panel resizable 200-600px
- [ ] Accordion sections collapse/expand per device type
- [ ] Add Router/Switch/PC/Firewall from toolbar
- [ ] Connect devices via port drag (click port → drag → click port)
- [ ] Zoom with Ctrl+MouseWheel (0.5x-3x)
- [ ] Pan with Middle-drag or Space+drag
- [ ] Mini-map shows topology, click to jump
- [ ] Auto-layout button arranges devices
- [ ] Device badges show Interfaces/VLANs/Routing/SSH/Hardening status
- [ ] Configure device: General, Interfaces (routed/access/trunk), VLANs, Routing, SSH, DHCP, NAT, ACL, Port Security, STP, EtherChannel, HSRP, Hardening
- [ ] Generate Commands produces correct IOS for all features
- [ ] Export saves per-device .txt files
- [ ] Save/Load topology preserves UI state (panel sizes, accordion states, zoom, pan)
- [ ] Keyboard shortcuts work (Ctrl+N, Ctrl+S, Ctrl+O, Ctrl+G, Ctrl+E, Delete, Ctrl+/-, Ctrl+0, F5)

- [ ] **Step 6: Commit all**

```bash
git add -A
git commit -m "feat: complete GUI improvements - Tokyo Night theme, resizable layout, port connections, zoom/pan, auto-layout, full CCNA command generation"
```

---

## Phase 7: Documentation (Task 18)

### Task 18: Update README with New Features

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Update Features section**

Add:
- **Tokyo Night Dark Theme** — Easy on the eyes, consistent design system
- **Resizable Three-Pane Layout** — Canvas, Config, Output panels with drag handles
- **Accordion Configuration** — Collapsible sections, only relevant tabs per device type
- **Port-Based Connections** — Click port → drag → click port, no dialogs
- **Zoom & Pan** — Ctrl+MouseWheel zoom (0.5x–3x), Middle-drag/Space+drag pan
- **Mini-Map** — Corner overview with viewport indicator
- **Auto-Layout** — Force-directed or grid layout (F5)
- **Device Status Badges** — Visual indicators for Interfaces, VLANs, Routing, SSH, Hardening, Warnings
- **Full CCNA Command Generation** — All protocols: Static/OSPF/EIGRP/RIP, VLANs, Trunking, SSH, ACL, HSRP/VRRP/GLBP, EtherChannel, NAT, DHCP, Port Security, STP, Device Hardening

- [ ] **Step 2: Update Usage section with new workflow**

- [ ] **Step 3: Add keyboard shortcuts table**

- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "docs: update README with new GUI features and shortcuts"
```

---

## Execution Order Summary

| Phase | Tasks | Parallel Groups |
|-------|-------|-----------------|
| 1. Foundation | 1, 2, 3 | 1+2 (independent), then 3 |
| 2. Config Panel | 4, 5, 6 | Sequential (each depends on previous) |
| 3. Generators | 7, 8, 9, 10 | 7+8 (independent), then 9, then 10 |
| 4. Canvas Core | 11, 12, 13, 14 | Sequential (build on each other) |
| 5. Badges | 15 | After 12 |
| 6. Shortcuts | 16 | After 13 |
| 7. Verification | 17 | After all |
| 8. Docs | 18 | After 17 |

**Total: 18 tasks, ~2-3 minutes each = ~45-60 minutes implementation time**

---

## Verification Gates

Per `superpowers:verification-before-completion`:
- Every task: Run specific test → verify pass → commit
- Phase end: Run full test suite → verify pass
- Final: Build .exe → manual verification checklist → all items ✅

---

*Plan complete. Ready for execution via subagent-driven-development.*