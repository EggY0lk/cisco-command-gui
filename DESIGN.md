# Cisco Command GUI - Design Exploration

## Problem Statement
Build a GUI tool for CCNA-level network configuration where users can:
1. Describe/configure network topology (devices, connections)
2. Input IP addressing, VLANs, routing requirements
3. Auto-generate Cisco IOS CLI commands per device
4. Export commands for device configuration

## Candidate 1: Web App (React + TypeScript + FastAPI)

### Caller Usage
```typescript
// User opens http://localhost:5173
// 1. Drag-drop devices (Router, Switch, PC) onto canvas
// 2. Connect devices with links
// 3. Click device → configure interfaces, VLANs, routing
// 4. Click "Generate Commands" → per-device CLI output
// 5. Copy/download commands
```

### Type Sketch
```typescript
// shared/types.ts (generated from Python Pydantic models)
type DeviceType = 'router' | 'switch' | 'pc' | 'firewall';

interface Device {
  id: string;
  type: DeviceType;
  name: string;
  position: { x: number; y: number };
  config: DeviceConfig;
}

interface Interface {
  name: string;           // GigabitEthernet0/0
  ipAddress?: string;     // 192.168.1.1/24
  vlan?: number;          // access vlan
  trunkAllowedVlans?: number[];
  mode: 'access' | 'trunk' | 'routed';
  description?: string;
}

interface VLAN {
  id: number;
  name: string;
  interfaces: string[];   // interface names
}

interface RoutingProtocol {
  type: 'static' | 'ospf' | 'eigrp' | 'rip';
  networks: string[];     // network statements
  processId?: number;
}

interface DeviceConfig {
  hostname: string;
  interfaces: Interface[];
  vlans: VLAN[];
  routing: RoutingProtocol[];
  enablePassword?: string;
  sshConfig?: SSHConfig;
}

interface Topology {
  devices: Device[];
  connections: Connection[];
}

interface Connection {
  id: string;
  from: { deviceId: string; interface: string };
  to: { deviceId: string; interface: string };
}
```

### Function Signatures
```python
# backend/generators/base.py
class CommandGenerator(ABC):
    @abstractmethod
    def generate(self, config: DeviceConfig) -> List[str]: ...

# backend/generators/router.py
class RouterGenerator(CommandGenerator):
    def generate(self, config: DeviceConfig) -> List[str]: ...

# backend/generators/switch.py
class SwitchGenerator(CommandGenerator):
    def generate(self, config: DeviceConfig) -> List[str]: ...

# backend/api/routes.py
@app.post("/api/generate")
async def generate_commands(topology: Topology) -> Dict[str, List[str]]:
    """Returns {device_name: [commands]}"""

@app.get("/api/templates")
async def get_templates() -> List[DeviceTemplate]:
    """Pre-built device templates"""

# frontend/hooks/useTopology.ts
function useTopology(): {
  topology: Topology;
  addDevice: (type: DeviceType) => void;
  connectDevices: (from, to) => void;
  updateDeviceConfig: (id, config) => void;
  generateCommands: () => Promise<Record<string, string[]>>;
}
```

### Module Map
```
cisco-command-gui/
├── backend/
│   ├── generators/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── router.py
│   │   ├── switch.py
│   │   └── common.py       # shared command builders
│   ├── models/
│   │   ├── __init__.py
│   │   ├── topology.py     # Pydantic models
│   │   └── commands.py     # command output types
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── schemas.py      # request/response models
│   ├── main.py             # FastAPI app
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Canvas.tsx
│   │   │   ├── DeviceNode.tsx
│   │   │   ├── ConfigPanel.tsx
│   │   │   └── CommandOutput.tsx
│   │   ├── hooks/
│   │   │   └── useTopology.ts
│   │   ├── types/
│   │   │   └── index.ts
│   │   ├── services/
│   │   │   └── api.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── shared/
│   └── types.ts            # generated from backend models
├── docker-compose.yml
├── README.md
└── .gitignore
```

### Rationale
- **Separation of concerns**: GUI (React) separate from logic (Python)
- **Type safety**: Shared types via codegen (Pydantic → TypeScript)
- **Extensible**: Easy to add new device types/generators
- **Deployable**: Can run locally or deploy to web
- **Modern UX**: Canvas-based topology editor (reactflow/d3)

---

## Candidate 2: Python Desktop App (Tkinter + CustomTkinter)

### Caller Usage
```python
# python -m cisco_gui
# 1. Main window: toolbar (add device, connect, generate)
# 2. Canvas area: click to place devices, drag to connect
# 3. Right panel: device configuration forms
# 4. Bottom panel: generated commands per device (tabs)
# 5. Menu: File → Export Commands, Save/Load Topology
```

### Type Sketch
```python
# models/topology.py
from pydantic import BaseModel
from enum import Enum
from typing import List, Optional, Dict
from dataclasses import dataclass


class DeviceType(str, Enum):
    ROUTER = "router"
    SWITCH = "switch"
    PC = "pc"
    FIREWALL = "firewall"


class InterfaceMode(str, Enum):
    ACCESS = "access"
    TRUNK = "trunk"
    ROUTED = "routed"


@dataclass
class Position:
    x: float
    y: float


class Interface(BaseModel):
    name: str
    ip_address: Optional[str] = None  # CIDR notation
    vlan: Optional[int] = None
    trunk_allowed_vlans: List[int] = []
    mode: InterfaceMode = InterfaceMode.ROUTED
    description: Optional[str] = None


class VLAN(BaseModel):
    id: int
    name: str
    interfaces: List[str] = []


class RoutingProtocol(BaseModel):
    type: Literal["static", "ospf", "eigrp", "rip"]
    networks: List[str] = []
    process_id: Optional[int] = None


class DeviceConfig(BaseModel):
    hostname: str
    interfaces: List[Interface] = []
    vlans: List[VLAN] = []
    routing: List[RoutingProtocol] = []
    enable_password: Optional[str] = None
    ssh_config: Optional[SSHConfig] = None


class Device(BaseModel):
    id: str
    type: DeviceType
    name: str
    position: Position
    config: DeviceConfig


class Connection(BaseModel):
    id: str
    from_device: str
    from_interface: str
    to_device: str
    to_interface: str


class Topology(BaseModel):
    devices: List[Device] = []
    connections: List[Connection] = []
```

### Function Signatures
```python
# generators/base.py
from abc import ABC, abstractmethod
from models.topology import DeviceConfig
from typing import List


class CommandGenerator(ABC):
    @abstractmethod
    def generate(self, config: DeviceConfig) -> List[str]: ...


# generators/router.py
class RouterGenerator(CommandGenerator):
    def generate(self, config: DeviceConfig) -> List[str]:
        commands = [f"hostname {config.hostname}"]
        for iface in config.interfaces:
            commands.extend(self._gen_interface(iface))
        for route in config.routing:
            commands.extend(self._gen_routing(route))
        return commands


# generators/switch.py
class SwitchGenerator(CommandGenerator):
    def generate(self, config: DeviceConfig) -> List[str]:
        commands = [f"hostname {config.hostname}"]
        commands.extend(self._gen_vlans(config.vlans))
        for iface in config.interfaces:
            commands.extend(self._gen_interface(iface))
        return commands


# gui/app.py
class CiscoGUI:
    def __init__(self):
        self.topology = Topology()
        self.generators = {
            DeviceType.ROUTER: RouterGenerator(),
            DeviceType.SWITCH: SwitchGenerator(),
        }

    def generate_all_commands(self) -> Dict[str, List[str]]:
        return {
            device.name: self.generators[device.type].generate(device.config)
            for device in self.topology.devices
        }
```

### Module Map
```
cisco-command-gui/
├── cisco_gui/
│   ├── __init__.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── topology.py
│   │   └── commands.py
│   ├── generators/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── router.py
│   │   ├── switch.py
│   │   └── common.py
│   ├── gui/
│   │   ├── __init__.py
│   │   ├── app.py           # main window
│   │   ├── canvas.py        # topology canvas (tkinter.Canvas)
│   │   ├── device_node.py   # draggable device widgets
│   │   ├── config_panel.py  # right-side config forms
│   │   └── command_output.py # bottom tabbed output
│   ├── exporters/
│   │   ├── __init__.py
│   │   ├── text.py          # plain text export
│   │   └── json.py          # topology save/load
│   └── main.py              # entry point
├── tests/
│   ├── test_generators.py
│   └── test_models.py
├── requirements.txt
├── pyproject.toml
├── README.md
└── .gitignore
```

### Rationale
- **Single codebase**: Pure Python, easier to distribute as .exe (PyInstaller)
- **No external services**: Runs completely offline
- **Simpler deployment**: `pip install` or download executable
- **CCNA-friendly**: Students can run on any Windows/Mac/Linux without Docker/Node
- **Built-in canvas**: Tkinter Canvas sufficient for basic topology drawing

---

## Comparison

| Aspect | Candidate 1 (Web) | Candidate 2 (Desktop) |
|--------|-------------------|----------------------|
| **Distribution** | Requires Node + Python or Docker | Single .exe or `pip install` |
| **Topology UX** | Rich (reactflow, drag-drop, zoom) | Basic (Tkinter Canvas) |
| **Type Sharing** | Codegen needed | Native (Pydantic) |
| **Extensibility** | High (separate frontend/backend) | Moderate |
| **Offline Use** | Needs local servers | Native |
| **Student Access** | Browser only | Any Python install |
| **Dev Complexity** | Higher (2 stacks) | Lower (1 stack) |

## Recommendation: **Candidate 2 (Python Desktop)**

**Why:**
1. **CCNA students** often have Python but not Node/Docker
2. **Single executable** via PyInstaller = zero-install for users
3. **Simpler architecture** = faster to build, fewer moving parts
4. **Tkinter Canvas** is sufficient for CCNA-scale topologies (5-10 devices)
5. **Native Pydantic models** = no codegen step, types stay in sync
6. **Easier to test** = single pytest suite

**Tradeoffs accepted:**
- Basic topology rendering (no auto-layout, limited zoom/pan)
- Manual connection drawing (click device A, click device B)
- No web deployment option (can add later if needed)

---

## Next Steps

1. Initialize repo with `pyproject.toml`, `requirements.txt`
2. Implement `models/topology.py` with Pydantic models
3. Implement `generators/base.py`, `router.py`, `switch.py`
4. Build minimal Tkinter GUI: canvas + device palette + config panel
5. Wire generators to GUI, add command output tabs
6. Add save/load topology (JSON)
7. Add PyInstaller build script
8. Write README with screenshots
9. Push to GitHub