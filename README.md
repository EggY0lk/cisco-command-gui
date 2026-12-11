# Cisco Command GUI

A CCNA-level network topology editor and Cisco IOS command generator. Design your network visually, configure devices, and automatically generate ready-to-paste CLI configurations.

![Cisco Command GUI Screenshot](docs/screenshot.png)

## Features

- **Visual Topology Editor** — Drag-and-drop routers, switches, PCs, and firewalls
- **Device Configuration** — Configure interfaces, VLANs, routing protocols, SSH
- **Command Generation** — Auto-generates Cisco IOS CLI commands per device
- **CCNA Coverage** — Static routing, OSPF, EIGRP, RIP, VLANs, trunking, SSH
- **Import/Export** — Save topologies as JSON, export commands as text files
- **Cross-Platform** — Runs on Windows, macOS, Linux (Python + Tkinter)

## Supported Device Types

| Device | Features |
|--------|----------|
| **Router** | Routed interfaces, static/OSPF/EIGRP/RIP, SSH |
| **Switch** | Access/trunk ports, VLAN database, SVIs, VTP transparent |
| **PC** | Placeholder for topology completeness |
| **Firewall** | Basic interface config (extensible) |

## Supported Protocols

- **Static Routes** — Default routes, specific networks
- **OSPF** — Process ID, network statements, area 0
- **EIGRP** — Autonomous system, network statements, no auto-summary
- **RIP v2** — Classful network statements, no auto-summary
- **VLANs** — Access ports, trunk ports, allowed VLAN lists
- **SSH** — Domain, RSA keys, user accounts, vty config

## Installation

### From Source (Development)

```bash
git clone https://github.com/EggY0lk/cisco-command-gui.git
cd cisco-command-gui
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .[dev]
```

### Run from Source

```bash
python -m cisco_gui
# or
cisco-gui
```

### Build Standalone Executable

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name cisco-gui cisco_gui/main.py
# Output: dist/cisco-gui.exe (Windows) or dist/cisco-gui (Linux/macOS)
```

## Usage

### 1. Create a Topology

1. Click **Router**, **Switch**, **PC**, or **Firewall** in the toolbar to add devices
2. Drag devices to position them on the canvas
3. Click **Connect Devices**, then click two devices to link them

### 2. Configure Devices

1. Click a device to select it (shows config panel on right)
2. **General** tab: Set hostname, enable secret
3. **Interfaces** tab: Add interfaces, set IP addresses, mode (routed/access/trunk), VLANs
4. **VLANs** tab: Create VLANs with names (switches only)
5. **Routing** tab: Add static routes, OSPF, EIGRP, or RIP
6. **SSH** tab: Enable SSH with username/password

### 3. Generate Commands

Click **Generate Commands** — output appears in tabs at bottom, one per device.

### 4. Export

- **Copy All** — Copy all device configs to clipboard
- **Export** — Save each device's config as separate `.txt` files

### 5. Save/Load Topology

- **Save** — Save topology as `.json` for later editing
- **Open** — Load a saved topology

## Example: Basic Router-on-a-Stick

```
Topology:
  Router1 (G0/0: 192.168.1.1/24, G0/1: 192.168.2.1/24)
  Switch1 (VLAN 10: Users, VLAN 20: Servers)
  PC1, PC2 connected to Switch1
```

Generated Router1 config:
```cisco
hostname Router1
enable secret cisco
!
interface GigabitEthernet0/0
 description Link to Switch1
 ip address 192.168.1.1 0.0.0.255
 no shutdown
 exit
!
interface GigabitEthernet0/1
 description Link to Switch1
 ip address 192.168.2.1 0.0.0.255
 no shutdown
 exit
!
end
write memory
```

## Project Structure

```
cisco-command-gui/
├── cisco_gui/
│   ├── __init__.py
│   ├── main.py              # Entry point
│   ├── models/
│   │   └── topology.py      # Pydantic data models
│   ├── generators/
│   │   ├── base.py          # Abstract base generator
│   │   ├── router.py        # Router command generation
│   │   ├── switch.py        # Switch command generation
│   │   └── common.py        # Shared helpers
│   ├── gui/
│   │   ├── canvas.py        # Topology canvas & device widgets
│   │   ├── config_panel.py  # Right-side configuration forms
│   │   └── command_output.py# Bottom command output tabs
│   └── exporters/
│       └── __init__.py      # JSON/text export functions
├── tests/
│   ├── test_models.py
│   └── test_generators.py
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Development

### Run Tests

```bash
pytest -v
# With coverage
pytest --cov=cisco_gui --cov-report=term-missing
```

### Code Quality

```bash
ruff check .
ruff format .
mypy cisco_gui
```

### Add New Device Type

1. Add to `DeviceType` enum in `models/topology.py`
2. Add color/icon in `gui/canvas.py`
3. Create generator in `generators/` (subclass `CommandGenerator`)
4. Register in `main.py` generators dict

### Add New Routing Protocol

1. Add to `RoutingProtocol.type` Literal in `models/topology.py`
2. Implement in `RouterGenerator._gen_routing()` and `SwitchGenerator` if needed

## Requirements

- Python 3.10+
- pydantic ≥ 2.0
- customtkinter ≥ 5.2

## License

MIT License — see [LICENSE](LICENSE) for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Run `pytest` and `ruff check .`
5. Submit a pull request

## Roadmap

- [ ] Auto-layout for topology (spring/force-directed)
- [ ] Packet Tracer (.pkt) export
- [ ] GNS3 project export
- [ ] IPv6 support
- [ ] BGP, IS-IS routing protocols
- [ ] ACL generator
- [ ] HSRP/VRRP/GLBP
- [ ] Dark/light theme toggle
- [ ] Multi-language support

---

**Built for CCNA students and network engineers** — simplify your lab configurations!