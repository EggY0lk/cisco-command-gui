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


def test_resizable_pane_creation():
    """Test ResizablePane widget creation."""
    import customtkinter as ctk
    from cisco_gui.gui import ResizablePane
    root = ctk.CTk()
    pane = ResizablePane(root, orientation="vertical", min_size=200, max_size=600)
    assert pane.min_size == 200
    assert pane.max_size == 600
    assert pane.orientation == "vertical"
    root.destroy()


def test_resizable_pane_horizontal():
    """Test ResizablePane horizontal orientation."""
    import customtkinter as ctk
    from cisco_gui.gui import ResizablePane
    root = ctk.CTk()
    pane = ResizablePane(root, orientation="horizontal", min_size=100, max_size=400)
    assert pane.orientation == "horizontal"
    assert pane.min_size == 100
    assert pane.max_size == 400
    root.destroy()


def test_accordion_section_creation():
    """Test AccordionSection widget creation."""
    import customtkinter as ctk
    from cisco_gui.gui import AccordionSection
    root = ctk.CTk()
    section = AccordionSection(root, "Test Section", expanded=True)
    assert section.expanded == True
    assert section.title == "Test Section"
    root.destroy()


def test_accordion_section_toggle():
    """Test AccordionSection toggle functionality."""
    import customtkinter as ctk
    from cisco_gui.gui import AccordionSection
    root = ctk.CTk()
    section = AccordionSection(root, "Test", expanded=True)
    assert section.expanded == True
    section._toggle()
    assert section.expanded == False
    section._toggle()
    assert section.expanded == True
    root.destroy()


def test_accordion_section_state():
    """Test AccordionSection state persistence."""
    import customtkinter as ctk
    from cisco_gui.gui import AccordionSection
    root = ctk.CTk()
    section = AccordionSection(root, "Test", expanded=True)
    state = section.get_state()
    assert state["expanded"] == True
    section._toggle()
    section.set_state(state)
    assert section.expanded == True
    root.destroy()
