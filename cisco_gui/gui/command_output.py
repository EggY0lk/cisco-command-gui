"""Command output panel with tabs for each device."""

import contextlib

import customtkinter as ctk


class CommandOutput(ctk.CTkFrame):
    """Bottom panel showing generated commands per device."""

    def __init__(self, parent):
        super().__init__(parent, height=250)
        self.pack_propagate(False)
        self.results: dict[str, list[str]] = {}

        self._setup_ui()

    def _setup_ui(self):
        # Header
        header = ctk.CTkFrame(self)
        header.pack(fill="x", padx=5, pady=(4, 0))

        ctk.CTkLabel(header, text="Generated Commands", font=("Arial", 14, "bold")).pack(
            side="left", padx=10
        )

        # Buttons
        ctk.CTkButton(header, text="Copy All", width=80, command=self._copy_all).pack(
            side="right", padx=5
        )
        ctk.CTkButton(header, text="Clear", width=60, command=self.clear).pack(side="right", padx=5)

        # Tabview for devices
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=5, pady=(0, 5))

        # Add initial empty tab with placeholder
        initial_tab = self.tabview.add("Output")
        self.placeholder = ctk.CTkLabel(
            initial_tab,
            text="Generate commands to see output",
            font=("Arial", 12),
        )
        self.placeholder.pack(expand=True)

        self.device_tabs: dict[str, ctk.CTkTextbox] = {}

    def show_results(self, results: dict[str, list[str]]):
        """Display generated commands for each device."""
        self.results = results

        # Clear existing tabs
        for tab_name in list(self.device_tabs.keys()):
            self.tabview.delete(tab_name)
        self.device_tabs.clear()

        if not results:
            # Re-add placeholder tab
            placeholder_tab = self.tabview.add("Output")
            self.placeholder = ctk.CTkLabel(
                placeholder_tab,
                text="Generate commands to see output",
                text_color="gray",
                font=("Arial", 12),
            )
            self.placeholder.pack(expand=True)
            return

        # Remove placeholder if it exists
        with contextlib.suppress(ValueError):
            self.tabview.delete("Output")

        # Create tab for each device
        for device_name, commands in results.items():
            tab = self.tabview.add(device_name)
            textbox = ctk.CTkTextbox(tab, font=("Consolas", 13), wrap="none")
            textbox.pack(fill="both", expand=True, padx=5, pady=5)

            # Insert commands
            textbox.insert("1.0", "\n".join(commands))
            textbox.configure(state="disabled")

            self.device_tabs[device_name] = textbox

    def has_results(self) -> bool:
        """Check if there are results to export."""
        return bool(self.results)

    def get_results(self) -> dict[str, list[str]]:
        """Get current results."""
        return self.results

    def clear(self):
        """Clear all results."""
        self.results.clear()
        for tab_name in list(self.device_tabs.keys()):
            self.tabview.delete(tab_name)
        if not self.device_tabs:
            return  # placeholder is already showing
        self.device_tabs.clear()
        # Add back placeholder
        placeholder_tab = self.tabview.add("Output")
        self.placeholder = ctk.CTkLabel(
            placeholder_tab,
            text="Generate commands to see output",
            font=("Arial", 12),
        )
        self.placeholder.pack(expand=True)

    def _copy_all(self):
        """Copy all commands to clipboard."""
        if not self.results:
            return

        all_text = []
        for device_name, commands in self.results.items():
            all_text.append(f"! {device_name}")
            all_text.append("!" + "=" * 50)
            all_text.extend(commands)
            all_text.append("")

        full_text = "\n".join(all_text)
        self.clipboard_clear()
        self.clipboard_append(full_text)
