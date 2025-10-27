#!/usr/bin/env python3
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional, List

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk

# Constants
APP_ID = "com.warpcord.launcher"
CONFIG_DIR = Path.home() / ".config" / "warpcord"
CONFIG_FILE = CONFIG_DIR / "config.json"
DISCORD_PATH = "/opt/discord/Discord"

PROXY_TYPES = ["None", "SOCKS5", "HTTP"]
PROXY_SCHEMES = ["", "socks5", "http"]


class ProxyConfig:
    """Handle proxy configuration."""

    def __init__(self, name: str, proxy_type: str = "None", ip: str = "", port: str = "", username: str = "", password: str = ""):
        self.name = name
        self.proxy_type = proxy_type
        self.ip = ip
        self.port = port
        self.username = username
        self.password = password

    @classmethod
    def from_dict(cls, data: dict) -> "ProxyConfig":
        name = data.get("name", "Default")
        proxy_type = data.get("proxy_type", "None")
        if proxy_type not in PROXY_TYPES:
            proxy_type = "None"
        return cls(
            name=name,
            proxy_type=proxy_type,
            ip=data.get("ip", ""),
            port=data.get("port", ""),
            username=data.get("username", ""),
            password=data.get("password", ""),
        )

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "proxy_type": self.proxy_type,
            "ip": self.ip,
            "port": self.port,
            "username": self.username,
            "password": self.password,
        }

    def validate(self) -> Optional[str]:
        """Validate proxy configuration. Returns error message or None."""
        if self.proxy_type == "None":
            return None

        if not self.ip:
            return "IP address is required when a proxy is selected."

        if not self.port.isdigit():
            return "Port must be a valid number."

        port_num = int(self.port)
        if not (0 < port_num <= 65535):
            return "Port must be between 1 and 65535."

        return None

    def get_proxy_url(self) -> Optional[str]:
        """Get the proxy URL string, or None if no proxy."""
        if self.proxy_type == "None":
            return None

        idx = PROXY_TYPES.index(self.proxy_type)
        scheme = PROXY_SCHEMES[idx]
        auth = ""
        if self.username:
            auth = f"{self.username}:{self.password}@" if self.password else f"{self.username}@"
        return f"{scheme}://{auth}{self.ip}:{self.port}"


class AppConfig:
    """Handle application configuration loading and saving."""

    def __init__(self, profiles: List[ProxyConfig], current_name: str):
        self.profiles = profiles or [ProxyConfig("Default")]
        self.current = next((p for p in self.profiles if p.name == current_name), self.profiles[0])

    @classmethod
    def load(cls) -> "AppConfig":
        """Load configuration from file."""
        if not CONFIG_FILE.exists():
            return cls([], "Default")

        try:
            with open(CONFIG_FILE, "r") as f:
                data = json.load(f)
                profiles = [ProxyConfig.from_dict(p) for p in data.get("profiles", [])]
                current_name = data.get("current_profile", "Default")
                return cls(profiles, current_name)
        except (json.JSONDecodeError, OSError):
            return cls([], "Default")

    def save(self) -> None:
        """Save configuration to file."""
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        data = {
            "profiles": [p.to_dict() for p in self.profiles],
            "current_profile": self.current.name,
        }
        with open(CONFIG_FILE, "w") as f:
            json.dump(data, f, indent=2)


class WarpCordWindow(Adw.ApplicationWindow):
    """Main application window."""

    def __init__(self, app: Adw.Application):
        super().__init__(application=app)
        self.set_title("WarpCord")
        self.set_default_size(500, 600)

        self.app_config = AppConfig.load()
        self._profile_signal_id = None
        self._build_ui()
        self._update_profile_dropdown()
        self._load_current_to_ui()

    def _build_ui(self) -> None:
        """Build the user interface."""
        # Header bar
        header = Adw.HeaderBar()

        # Menu button
        menu_button = Gtk.MenuButton()
        menu_button.set_icon_name("open-menu-symbolic")
        menu = Gio.Menu()
        menu.append("About", "app.about")
        menu_button.set_menu_model(menu)
        header.pack_end(menu_button)

        # Toast overlay setup
        self._toast_overlay = Adw.ToastOverlay()

        # Main content box with clamp
        clamp = Adw.Clamp()
        clamp.set_maximum_size(600)
        clamp.set_tightening_threshold(400)

        main_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=24,
            margin_top=24,
            margin_bottom=24,
            margin_start=12,
            margin_end=12,
        )
        clamp.set_child(main_box)
        self._toast_overlay.set_child(clamp)

        # Profile management section
        profile_group = Adw.PreferencesGroup()
        profile_group.set_title("Profile Management")
        profile_group.set_description("Manage your proxy profiles")
        main_box.append(profile_group)

        # Profile selection row
        profile_row = Adw.ComboRow()
        profile_row.set_title("Active Profile")
        profile_row.set_subtitle("Select a profile to use")
        self.profile_dropdown = profile_row
        profile_group.add(profile_row)

        # Profile action buttons row
        button_row = Adw.ActionRow()
        button_row.set_title("Profile Actions")

        button_box = Gtk.Box(spacing=6, orientation=Gtk.Orientation.HORIZONTAL)
        button_box.set_valign(Gtk.Align.CENTER)

        self.new_button = Gtk.Button(label="New")
        self.new_button.set_valign(Gtk.Align.CENTER)
        self.new_button.connect("clicked", self._on_new_profile)
        button_box.append(self.new_button)

        self.rename_button = Gtk.Button(label="Rename")
        self.rename_button.set_valign(Gtk.Align.CENTER)
        self.rename_button.connect("clicked", self._on_rename_profile)
        button_box.append(self.rename_button)

        self.delete_button = Gtk.Button(label="Delete")
        self.delete_button.set_valign(Gtk.Align.CENTER)
        self.delete_button.add_css_class("destructive-action")
        self.delete_button.connect("clicked", self._on_delete_profile)
        button_box.append(self.delete_button)

        button_row.add_suffix(button_box)
        profile_group.add(button_row)

        # Proxy configuration section
        proxy_group = Adw.PreferencesGroup()
        proxy_group.set_title("Proxy Configuration")
        proxy_group.set_description("Configure your proxy settings")
        main_box.append(proxy_group)

        # Proxy type row
        type_row = Adw.ComboRow()
        type_row.set_title("Proxy Type")
        type_row.set_subtitle("Select the proxy protocol")
        type_model = Gtk.StringList.new(PROXY_TYPES)
        type_row.set_model(type_model)
        type_row.connect("notify::selected", self._on_proxy_type_changed)
        self.type_dropdown = type_row
        proxy_group.add(type_row)

        # IP Address row
        ip_row = Adw.EntryRow()
        ip_row.set_title("IP Address")
        ip_row.set_show_apply_button(False)
        self.ip_entry = ip_row
        proxy_group.add(ip_row)

        # Port row
        port_row = Adw.EntryRow()
        port_row.set_title("Port")
        port_row.set_show_apply_button(False)
        self.port_entry = port_row
        proxy_group.add(port_row)

        # Authentication section (expandable)
        auth_expander = Adw.ExpanderRow()
        auth_expander.set_title("Authentication")
        auth_expander.set_subtitle("Optional proxy credentials")
        proxy_group.add(auth_expander)

        # Username row
        username_row = Adw.EntryRow()
        username_row.set_title("Username")
        username_row.set_show_apply_button(False)
        self.username_entry = username_row
        auth_expander.add_row(username_row)

        # Password row
        password_row = Adw.PasswordEntryRow()
        password_row.set_title("Password")
        self.password_entry = password_row
        auth_expander.add_row(password_row)

        # Action buttons section
        action_group = Adw.PreferencesGroup()
        main_box.append(action_group)

        # Button container
        button_container = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=12,
            margin_top=12,
            margin_bottom=12,
            margin_start=12,
            margin_end=12,
        )
        action_group.add(button_container)

        # Primary actions box
        primary_box = Gtk.Box(spacing=12, orientation=Gtk.Orientation.HORIZONTAL, homogeneous=True)
        button_container.append(primary_box)

        self.save_button = Gtk.Button(label="Save Configuration")
        self.save_button.set_hexpand(True)
        self.save_button.connect("clicked", self._on_save_clicked)
        primary_box.append(self.save_button)

        self.test_button = Gtk.Button(label="Test Proxy")
        self.test_button.set_hexpand(True)
        self.test_button.connect("clicked", self._on_test_clicked)
        primary_box.append(self.test_button)

        # Launch button (full width, prominent)
        self.launch_button = Gtk.Button(label="Launch Discord")
        self.launch_button.add_css_class("suggested-action")
        self.launch_button.add_css_class("pill")
        self.launch_button.set_hexpand(True)
        self.launch_button.set_size_request(-1, 48)
        self.launch_button.connect("clicked", self._on_launch_clicked)
        button_container.append(self.launch_button)

        self.set_default_widget(self.launch_button)

        # Set up ToolbarView
        toolbar_view = Adw.ToolbarView()
        toolbar_view.add_top_bar(header)
        toolbar_view.set_content(self._toast_overlay)
        self.set_content(toolbar_view)

    def _update_profile_dropdown(self) -> None:
        """Update the profile dropdown list."""
        # Disconnect old signal if exists
        if self._profile_signal_id is not None:
            self.profile_dropdown.disconnect(self._profile_signal_id)
            self._profile_signal_id = None

        model = self.profile_dropdown.get_model()
        if not model or not isinstance(model, Gtk.StringList):
            model = Gtk.StringList.new([p.name for p in self.app_config.profiles])
            self.profile_dropdown.set_model(model)
        else:
            # Clear and rebuild
            while model.get_n_items() > 0:
                model.remove(0)
            for p in self.app_config.profiles:
                model.append(p.name)

        selected = [p.name for p in self.app_config.profiles].index(self.app_config.current.name)
        self.profile_dropdown.set_selected(selected)

        # Reconnect signal
        self._profile_signal_id = self.profile_dropdown.connect("notify::selected", self._on_profile_changed)

    def _load_current_to_ui(self) -> None:
        """Load current profile configuration into UI elements."""
        config = self.app_config.current
        idx = PROXY_TYPES.index(config.proxy_type)
        self.type_dropdown.set_selected(idx)
        self.ip_entry.set_text(config.ip)
        self.port_entry.set_text(config.port)
        self.username_entry.set_text(config.username)
        self.password_entry.set_text(config.password)
        self._update_entry_sensitivity()

    def _update_config_from_ui(self) -> None:
        """Update current config from UI elements."""
        config = self.app_config.current
        config.proxy_type = PROXY_TYPES[self.type_dropdown.get_selected()]
        config.ip = self.ip_entry.get_text().strip()
        config.port = self.port_entry.get_text().strip()
        config.username = self.username_entry.get_text().strip()
        config.password = self.password_entry.get_text()

    def _on_profile_changed(self, dropdown: Adw.ComboRow, _pspec) -> None:
        """Handle profile selection changes."""
        selected = dropdown.get_selected()
        if selected != Gtk.INVALID_LIST_POSITION:
            self.app_config.current = self.app_config.profiles[selected]
            self._load_current_to_ui()

    def _on_new_profile(self, _button: Gtk.Button) -> None:
        """Handle new profile creation."""
        dialog = Adw.AlertDialog.new("New Profile", "Enter a name for the new profile:")

        entry = Gtk.Entry()
        entry.set_placeholder_text("Profile name")
        entry.set_margin_top(12)
        entry.set_margin_bottom(12)
        entry.set_margin_start(12)
        entry.set_margin_end(12)
        dialog.set_extra_child(entry)

        dialog.add_response("cancel", "Cancel")
        dialog.add_response("create", "Create")
        dialog.set_response_appearance("create", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("create")
        dialog.set_close_response("cancel")

        dialog.choose(self, None, self._on_new_profile_response, entry)

    def _on_new_profile_response(self, dialog: Adw.AlertDialog, result, entry: Gtk.Entry) -> None:
        try:
            response = dialog.choose_finish(result)
            if response == "create":
                name = entry.get_text().strip()
                if not name:
                    self._show_toast("Profile name cannot be empty")
                    return
                if name in [p.name for p in self.app_config.profiles]:
                    self._show_toast("Profile name already exists")
                    return
                new_prof = ProxyConfig(name)
                self.app_config.profiles.append(new_prof)
                self.app_config.current = new_prof
                self._update_profile_dropdown()
                self._load_current_to_ui()
                self.app_config.save()
                self._show_toast(f"Created profile '{name}'")
        except GLib.Error:
            pass  # Dialog was cancelled

    def _on_rename_profile(self, _button: Gtk.Button) -> None:
        """Handle profile rename."""
        dialog = Adw.AlertDialog.new("Rename Profile", f"Enter a new name for '{self.app_config.current.name}':")

        entry = Gtk.Entry(text=self.app_config.current.name)
        entry.set_margin_top(12)
        entry.set_margin_bottom(12)
        entry.set_margin_start(12)
        entry.set_margin_end(12)
        dialog.set_extra_child(entry)

        dialog.add_response("cancel", "Cancel")
        dialog.add_response("rename", "Rename")
        dialog.set_response_appearance("rename", Adw.ResponseAppearance.SUGGESTED)
        dialog.set_default_response("rename")
        dialog.set_close_response("cancel")

        dialog.choose(self, None, self._on_rename_profile_response, entry)

    def _on_rename_profile_response(self, dialog: Adw.AlertDialog, result, entry: Gtk.Entry) -> None:
        try:
            response = dialog.choose_finish(result)
            if response == "rename":
                new_name = entry.get_text().strip()
                if not new_name:
                    self._show_toast("Profile name cannot be empty")
                    return
                if new_name == self.app_config.current.name:
                    return
                if new_name in [p.name for p in self.app_config.profiles]:
                    self._show_toast("Profile name already exists")
                    return
                old_name = self.app_config.current.name
                self.app_config.current.name = new_name
                self._update_profile_dropdown()
                self.app_config.save()
                self._show_toast(f"Renamed '{old_name}' to '{new_name}'")
        except GLib.Error:
            pass

    def _on_delete_profile(self, _button: Gtk.Button) -> None:
        """Handle profile deletion."""
        if len(self.app_config.profiles) <= 1:
            self._show_toast("Cannot delete the last profile")
            return

        dialog = Adw.AlertDialog.new("Delete Profile", f"Are you sure you want to delete '{self.app_config.current.name}'?")
        dialog.add_response("cancel", "Cancel")
        dialog.add_response("delete", "Delete")
        dialog.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")

        dialog.choose(self, None, self._on_delete_profile_response, None)

    def _on_delete_profile_response(self, dialog: Adw.AlertDialog, result, _data) -> None:
        try:
            response = dialog.choose_finish(result)
            if response == "delete":
                name = self.app_config.current.name
                self.app_config.profiles = [p for p in self.app_config.profiles if p != self.app_config.current]
                self.app_config.current = self.app_config.profiles[0]
                self._update_profile_dropdown()
                self._load_current_to_ui()
                self.app_config.save()
                self._show_toast(f"Deleted profile '{name}'")
        except GLib.Error:
            pass

    def _on_proxy_type_changed(self, dropdown: Adw.ComboRow, _pspec) -> None:
        """Handle proxy type selection changes."""
        self._update_entry_sensitivity()

    def _update_entry_sensitivity(self) -> None:
        """Enable/disable entries based on proxy type."""
        enabled = self.type_dropdown.get_selected() != 0
        self.ip_entry.set_sensitive(enabled)
        self.port_entry.set_sensitive(enabled)
        self.username_entry.set_sensitive(enabled)
        self.password_entry.set_sensitive(enabled)

    def _on_save_clicked(self, _button: Gtk.Button) -> None:
        """Handle save button click."""
        self._update_config_from_ui()
        error = self.app_config.current.validate()
        if error:
            self._show_toast(error)
            return
        try:
            self.app_config.save()
            self._show_toast("Configuration saved successfully")
        except OSError as e:
            self._show_toast(f"Failed to save: {e}")

    def _on_test_clicked(self, _button: Gtk.Button) -> None:
        """Handle test proxy button click."""
        self._update_config_from_ui()
        error = self.app_config.current.validate()
        if error:
            self._show_toast(error)
            return

        # Show testing indicator
        self.test_button.set_sensitive(False)
        self.test_button.set_label("Testing...")

        # Run test in background
        def test_complete(success):
            self.test_button.set_sensitive(True)
            self.test_button.set_label("Test Proxy")
            if success:
                self._show_toast("Proxy connection successful")
            else:
                self._show_toast("Proxy connection failed")

        GLib.timeout_add(100, lambda: (test_complete(self._test_proxy()), False)[1])

    def _test_proxy(self) -> bool:
        """Test the proxy connection. Returns True on success."""
        proxy_url = self.app_config.current.get_proxy_url()
        if not proxy_url:
            return True
        cmd = ["curl", "-m", "5", "--proxy", proxy_url, "https://www.google.com"]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except:
            return False

    def _on_launch_clicked(self, _button: Gtk.Button) -> None:
        """Handle launch button click."""
        self._update_config_from_ui()
        error = self.app_config.current.validate()
        if error:
            self._show_toast(error)
            return

        try:
            self.app_config.save()
        except OSError as e:
            self._show_toast(f"Failed to save: {e}")
            return

        if not self._launch_discord():
            return

        self.get_application().quit()

    def _launch_discord(self) -> bool:
        """Launch Discord with proxy settings. Returns True on success."""
        cmd = [DISCORD_PATH]
        env = os.environ.copy()

        proxy_url = self.app_config.current.get_proxy_url()
        if proxy_url:
            env["http_proxy"] = proxy_url
            env["https_proxy"] = proxy_url
            cmd.append(f"--proxy-server={proxy_url}")

        try:
            subprocess.Popen(
                cmd,
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except FileNotFoundError:
            self._show_toast(f"Discord not found at {DISCORD_PATH}")
            return False
        except Exception as e:
            self._show_toast(f"Failed to launch: {e}")
            return False

    def _show_toast(self, message: str) -> None:
        """Display a toast notification."""
        toast = Adw.Toast.new(message)
        toast.set_timeout(3)
        self._toast_overlay.add_toast(toast)


class WarpCordApp(Adw.Application):
    """Main application class."""

    def __init__(self):
        super().__init__(
            application_id=APP_ID,
            flags=Gio.ApplicationFlags.FLAGS_NONE,
        )
        action = Gio.SimpleAction.new("about", None)
        action.connect("activate", self._show_about)
        self.add_action(action)

    def do_activate(self):
        """Handle application activation."""
        win = self.get_active_window()
        if not win:
            win = WarpCordWindow(self)
        win.present()

    def _show_about(self, _action, _param) -> None:
        """Show the about dialog."""
        about = Adw.AboutWindow(
            transient_for=self.get_active_window(),
            application_name="WarpCord",
            application_icon=APP_ID,
            version="1.0",
            developer_name="Sohrab Behdani",
            developers=["Sohrab Behdani <Behdanisohrab@riseup.net>"],
            license_type=Gtk.License.GPL_3_0,
            website="https://github.com/behdanisohrab/WarpCord",
            issue_url="https://github.com/behdanisohrab/WarpCord/issues",
        )
        about.present()


def main() -> int:
    """Application entry point."""
    app = WarpCordApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
