"""Tests for UI state persistence."""

import pytest
from cisco_gui.models.topology import Topology


def test_topology_ui_state_field():
    """Test that Topology has ui_state field for UI persistence."""
    topo = Topology()
    assert hasattr(topo, 'ui_state')
    assert isinstance(topo.ui_state, dict)
    topo.ui_state = {"config_panel_width": 400, "zoom": 1.0}
    assert topo.ui_state["config_panel_width"] == 400
    assert topo.ui_state["zoom"] == 1.0
