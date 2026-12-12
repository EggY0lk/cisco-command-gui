# Cisco Command GUI — GUI Improvements Design

**Date:** 2026-12-12  
**Status:** Draft for review  
**Scope:** Incremental polish of existing Tkinter/CustomTkinter desktop app (Approach A)

---

## Problem Summary

The current GUI has four interconnected issues:

1. **Cramped configuration panel** — 13 tabs in a fixed 350px right panel; only ~4 tabs visible at once
2. **Incomplete command generation** — Models support ACL, HSRP, EtherChannel, NAT, DHCP, Port Security, STP, Hardening but generators don't fully emit them; SwitchGenerator missing SSH/routing
3. **Basic canvas UX** — No zoom/pan, manual connection dialog, no auto-layout, no visual connection ports
4. **Visual inconsistency** — Default CustomTkinter blue theme, no design system, fixed spacing

---

## Approach: Incremental Polish (Approach A)

Stay within Tkinter/CustomTkinter. Address all four issues incrementally. Preserve single-executable distribution (`pyinstaller --onefile`).

---

## Design Sections

### 1. Layout & Responsiveness

**Current:** `ConfigPanel` fixed width=350, `CTkTabview` with 13 tabs.

**Target:** Dockable, resizable three-pane layout (left=canvas, right=config, bottom=output) with collapse/expand handles.

**Implementation:**
- Replace `pack(side="right", fill="y")` with a **custom `ResizablePane`** widget (thin `CTkFrame` with horizontal drag handle)
- Config panel: **Accordion sections** instead of tabs — one `CTkFrame` per feature group, collapsible with chevron button
- Show only relevant sections per device type:
  - Router: General, Interfaces, Routing, SSH, DHCP, NAT, ACL, HSRP, EtherChannel, Hardening
  - Switch: General, Interfaces, VLANs, STP, Port Security, ACL, HSRP, EtherChannel, Hardening
  - PC/Firewall: General, Interfaces only
- Bottom output: same resizable pane, collapsible to thin bar

**Acceptance:**
- Drag handle resizes config panel 200–600px smoothly
- Accordion sections expand/collapse independently
- Panel state persists in topology JSON (`ui_state` field)

---

### 2. Command Generator Completeness (CCNA Coverage)

**Current state vs. target:**

| Feature | RouterGenerator | SwitchGenerator | Action |
|---------|-----------------|-----------------|--------|
| Static/OSPF/EIGRP/RIP | ✅ | ❌ | Add `_gen_routing` to SwitchGenerator (SVI routing) |
| VLAN database | N/A | ✅ | — |
| Access/trunk interfaces | ❌ | ✅ | RouterGenerator: support `mode`+`vlan`/`trunk_allowed_vlans` |
| SSH | ✅ | ❌ | Add `_gen_ssh` to SwitchGenerator |
| **ACL (std/ext)** | ✅ (code) | ✅ (code) | Wire ConfigPanel → Generator (already wired in models) |
| **HSRP/VRRP/GLBP** | ✅ (code) | ✅ (code) | Wire ConfigPanel → Generator |
| **EtherChannel (LACP/PAgP/on)** | ✅ (code) | ✅ (code) | Wire ConfigPanel → Generator |
| **NAT/PAT** | ✅ (code) | N/A | Wire ConfigPanel → Generator |
| **DHCP** | ✅ (code) | N/A | Wire ConfigPanel → Generator |
| **Port Security** | N/A | Template only | Implement per-interface in SwitchGenerator `_gen_interface` |
| **STP (PVST/Rapid-PVST/MST)** | N/A | ✅ (code) | Wire ConfigPanel → Generator |
| **Device Hardening** | ✅ (code) | ✅ (code) | Wire ConfigPanel → Generator |

**RouterGenerator additions:**
- `_gen_interface`: respect `iface.mode` (access/trunk/routed), `iface.vlan`, `iface.trunk_allowed_vlans`
- Add `_gen_ssh`, `_gen_acl`, `_gen_hsrp`, `_gen_etherchannel`, `_gen_nat`, `_gen_dhcp`, `_gen_hardening` (already exist — just wire them)

**SwitchGenerator additions:**
- Add `_gen_routing` for SVI routing (OSPF/EIGRP/RIP/static on VLAN interfaces)
- Add `_gen_ssh`
- `_gen_interface`: add `switchport port-security` commands when `port_security.enabled` and interface is access mode
- Wire `_gen_acl`, `_gen_hsrp`, `_gen_etherchannel`, `_gen_stp`, `_gen_hardening` (already exist)

**Validation:** All 39 existing tests pass + new tests for each wired feature.

---

### 3. Canvas Improvements

**Current:** Click device → click device → dialog for interface selection.

**Target:** Port-based connection, zoom/pan, auto-layout, mini-map.

**Features:**

| Feature | Implementation |
|---------|----------------|
| **Connection ports** | 4 small circles (N/E/S/W) on each device widget; click port → drag → click target port = connection |
| **Orthogonal routing** | Connections draw as Manhattan lines (horizontal → vertical) with jump-overs at crossings |
| **Zoom** | Ctrl+mousewheel (0.5x–3x), zoom indicator in status bar |
| **Pan** | Middle-mouse drag or Space+drag |
| **Mini-map** | 150×150px corner overlay showing full topology, viewport rectangle, click to jump |
| **Auto-layout** | Button in toolbar → force-directed (Fruchterman-Reingold) or grid layout; respects existing manual positions as "pinned" |
| **Device templates** | Toolbar dropdown: "Router (2×GigE)", "Switch (24×FE + 4×GE)", "Router-on-Stick", "L3 Switch" — pre-populates interfaces |

**DeviceWidget changes:**
- Add `port_items` dict: `{"N": item_id, "E": item_id, "S": item_id, "W": item_id}`
- `_get_connection_point` uses nearest port to target
- Connection drag preview line follows cursor

**Acceptance:**
- Connect two devices in ≤3 clicks (no dialog)
- Zoom/pan smooth at 10+ devices
- Auto-layout produces readable topology in ≤2s

---

### 4. Visual Design System (Tokyo Night)

**Color palette (Tokyo Night Storm):**
```python
TOKYO_NIGHT = {
    "bg": "#1a1b26",  # Main background
    "bg_alt": "#16161e",  # Panel background
    "fg": "#c0caf5",  # Primary text
    "fg_muted": "#565f89",  # Secondary text
    "accent": "#7aa2f7",  # Primary accent (buttons, focus)
    "accent_hover": "#5d7fd9",
    "success": "#9ece6a",  # Connected, valid
    "warning": "#e0af68",  # Partial config
    "error": "#f7768e",  # Error, disconnected
    "border": "#292e42",  # Borders, dividers
    "border_focus": "#7aa2f7",
    "device_router": "#2ac3de",  # Cyan
    "device_switch": "#73daca",  # Teal
    "device_pc": "#e0af68",  # Yellow
    "device_firewall": "#f7768e",  # Red
}
```

**Spacing system:** 8px base unit (`--space-1 = 8px`, `--space-2 = 16px`, etc.)

**Typography:**
- UI: `Segoe UI` / `Inter` 12px base
- Code output: `Consolas` / `JetBrains Mono` 10px
- Headings: 14px semibold

**CustomTkinter theme file:** `cisco_gui/assets/tokyo_night.json` loaded at startup.

**Device badges:** Small colored pills on device widget showing:
- ✅ Interfaces configured
- ✅ Routing configured
- ✅ SSH enabled
- ⚠️ Warnings (duplicate VLAN, missing next-hop, etc.)

---

### 5. Export & UX Enhancements

| Feature | Status | Implementation |
|---------|--------|----------------|
| Per-device `.txt` | ✅ | Keep |
| Combined `.txt` | ✅ | Keep |
| **Topology JSON + UI state** | New | Add `ui_state` field to `Topology` model (panel widths, accordion states, zoom, pan) |
| **Packet Tracer `.pkt` export** | Stretch | JSON → `.pkt` converter (separate skill/PR) |
| **GNS3 project export** | Stretch | Generate `.gns3` project with appliance mappings |
| **Keyboard shortcuts** | New | `Ctrl+N` new, `Ctrl+S` save, `Ctrl+O` open, `Ctrl+E` export, `Ctrl+G` generate, `Delete` delete, `Ctrl++/-` zoom, `0` reset zoom |
| **Undo/Redo** | Stretch | Command pattern on topology mutations |

---

## Files to Modify

### Core Models (`cisco_gui/models/topology.py`)
- Add `ui_state: dict = Field(default_factory=dict)` to `Topology`
- Ensure all generator-relevant fields already exist (they do)

### Generators
- `cisco_gui/generators/router.py`:
  - Update `_gen_interface` to handle access/trunk modes
  - Wire `_gen_ssh`, `_gen_acl`, `_gen_hsrp`, `_gen_etherchannel`, `_gen_nat`, `_gen_dhcp`, `_gen_hardening` in `generate()`
- `cisco_gui/generators/switch.py`:
  - Add `_gen_routing` method
  - Add `_gen_ssh` method
  - Update `_gen_interface` to emit port-security commands
  - Wire `_gen_acl`, `_gen_hsrp`, `_gen_etherchannel`, `_gen_stp`, `_gen_hardening` in `generate()`

### GUI — Config Panel (`cisco_gui/gui/config_panel.py`)
- Replace `CTkTabview` with **accordion sections** (collapsible `CTkFrame`s)
- Dynamic section visibility per `DeviceType`
- Persist accordion state in `device.config.ui_state` or `topology.ui_state`

### GUI — Canvas (`cisco_gui/gui/canvas.py`)
- Add connection ports (N/E/S/W) to `DeviceWidget`
- Implement port-based connection drag (no dialog)
- Add zoom/pan handlers
- Add mini-map overlay widget
- Add auto-layout button + algorithm (Fruchterman-Reingold)

### GUI — Main Window (`cisco_gui/main.py`)
- Replace fixed layout with `ResizablePane` three-pane layout
- Load Tokyo Night theme at startup
- Add keyboard shortcuts
- Wire toolbar auto-layout button

### GUI — Theme (`cisco_gui/assets/tokyo_night.json`)
- CustomTkinter theme file

### Tests
- Extend `tests/test_generators.py` for each newly-wired feature
- Add `tests/test_canvas.py` for connection/zoom/pan logic
- Add `tests/test_ui_state.py` for persistence

---

## Non-Goals (Explicitly Deferred)

- Web/Electron migration (Candidate 1 in DESIGN.md)
- Real-time collaboration
- Plugin system for generators
- 3D topology view
- Simulation/emulation integration

---

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| CustomTkinter canvas zoom/pan performance | Medium | High | Limit to 50 devices; use canvas scaling not widget scaling |
| Accordion state persistence conflicts | Low | Medium | Store in topology JSON, version with schema |
| Generator wiring misses edge cases | Medium | Medium | TDD: write test for each feature before wiring |
| Auto-layout breaks manual positions | Medium | High | Pin moved devices; only layout unpinned |

---

## Acceptance Criteria

1. **Layout:** Config panel resizable 200–600px; accordion sections collapse/expand; state persists across save/load
2. **Generators:** All CCNA features in models emit correct IOS commands (verified by tests)
3. **Canvas:** Connect devices via ports in ≤3 clicks; zoom 0.5x–3x; pan; mini-map; auto-layout button works
4. **Visual:** Tokyo Night theme applied consistently; device badges show config status
5. **Tests:** All 39 existing + new tests pass; `ruff check .` clean; `mypy cisco_gui` clean (allow untyped customtkinter)
6. **Build:** `pyinstaller --onefile --windowed` produces working `.exe`

---

## Next Steps

1. **You review this design** — request changes or approve
2. **I invoke `writing-plans`** to create bite-sized implementation plan
3. **Execute via `subagent-driven-development`** (parallel where independent)
4. **Verify with `verification-before-completion`** at each stage

---

*Design complete. Awaiting your review.*