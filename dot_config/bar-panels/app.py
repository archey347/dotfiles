import importlib
import os
import sys
import traceback

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("NM", "1.0")
from gi.repository import Gdk, Gio, GLib, Gtk, NM

from common import CONFIG

# Action name → module and class; the bar calls ActivateAction with the name to toggle that panel
PANELS = {
    "wifi": ("wifi", "WifiPanel"),
    "vpn": ("vpn", "VpnPanel"),
    "bluetooth": ("bluetooth", "BluetoothPanel"),
    "audio": ("audio", "AudioPanel"),
}


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="dotfiles.BarPanels")
        self.panels = {}
        self.styles = {}
        self.warming = set()
        self.wanted = None
        self.client = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        # Stays resident while hidden, so a click is a D-Bus call rather than a Python start-up
        self.hold()
        Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)
        self.load_styles()
        for name, (module, cls) in PANELS.items():
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", lambda _a, _p, n=name: self.toggle(n))
            self.add_action(action)
            # One panel failing to load must not take the others down with it
            try:
                panel = getattr(importlib.import_module(module), cls)(self, name)
            except ModuleNotFoundError as error:
                if error.name != module:
                    traceback.print_exc()
                continue
            except Exception:
                traceback.print_exc()
                continue
            self.panels[name] = panel
            self.warming.add(name)
            panel.warm_up(lambda n=name: self.on_warm(n))
        NM.Client.new_async(None, self.on_client)

    def on_client(self, _source, result):
        try:
            self.client = NM.Client.new_finish(result)
        except GLib.Error as error:
            print(f"NetworkManager isn't answering: {error.message}", file=sys.stderr)
            return
        for panel in self.panels.values():
            panel.set_client(self.client)

    def on_warm(self, name):
        self.warming.discard(name)
        if self.wanted == name:
            self.wanted = None
            self.show(name)

    def do_activate(self):
        pass

    def toggle(self, name):
        panel = self.panels.get(name)
        if not panel:
            return
        if name in self.warming:
            self.wanted = None if self.wanted == name else name
        elif panel.get_visible():
            panel.dismiss()
        else:
            self.show(name)

    def show(self, name):
        for other, panel in self.panels.items():
            if other != name and panel.get_visible():
                panel.dismiss()
        self.load_styles()
        self.panels[name].reveal()

    def load_styles(self):
        # Checked on every show: chezmoi may have restyled it, or glass.sh swapped glass.css
        display = Gdk.Display.get_default()
        for name in ("style.css", "glass.css"):
            path = os.path.join(CONFIG, name)
            try:
                stamp = (os.path.realpath(path), os.stat(path).st_mtime_ns)
            except OSError:
                stamp = None
            old = self.styles.get(name)
            if old and old[0] == stamp:
                continue
            if old:
                Gtk.StyleContext.remove_provider_for_display(display, old[1])
            css = Gtk.CssProvider()
            if stamp:
                css.load_from_path(path)
                Gtk.StyleContext.add_provider_for_display(display, css, Gtk.STYLE_PROVIDER_PRIORITY_USER)
            self.styles[name] = (stamp, css)


def main():
    return App().run(sys.argv)
