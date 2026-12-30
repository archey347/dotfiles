import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk

from common import Popover, copy_button, fill_lines

BLUEZ = "org.bluez"
ADAPTER = "org.bluez.Adapter1"
DEVICE = "org.bluez.Device1"
BATTERY = "org.bluez.Battery1"
PROPERTIES = "org.freedesktop.DBus.Properties"

FALLBACK = "\uf294"
UNLINK = "\uf127"
TRASH = "\uf1f8"
ICONS = {
    "audio-headset": "\uf025",
    "audio-headphones": "\uf025",
    "audio-card": "\uf028",
    "input-keyboard": "\uf11c",
    "input-mouse": "\uf8cc",
    "input-gaming": "\uf11b",
    "input-tablet": "\uf10a",
    "phone": "\uf3cf",
    "computer": "\uf109",
    "camera-photo": "\uf030",
    "camera-video": "\uf03d",
    "printer": "\uf02f",
    "modem": "\uf1eb",
}

ERRORS = {
    "AuthenticationFailed": "Pairing failed; it may need a PIN (use Bluetooth settings)",
    "AuthenticationRejected": "Pairing was rejected",
    "AuthenticationCanceled": "Pairing was cancelled",
    "AuthenticationTimeout": "Pairing timed out",
    "ConnectionAttemptFailed": "Couldn't connect; is it on and in range?",
    "AlreadyConnected": "Already connected",
    "AlreadyExists": "Already paired",
    "InProgress": "Busy; try again in a moment",
    "NotReady": "Bluetooth isn't ready",
    "NotAvailable": "Not available right now",
    "NotSupported": "Not supported by this device",
    "Failed": "Couldn't connect",
}


def explain(error):
    remote = Gio.DBusError.get_remote_error(error) or ""
    return ERRORS.get(remote.rpartition(".")[2], "Couldn't connect; no reply")


def prop(proxy, name, default=None):
    value = proxy.get_cached_property(name) if proxy else None
    return value.unpack() if value is not None else default


class Device:
    def __init__(self, obj):
        proxy = obj.get_interface(DEVICE)
        battery = obj.get_interface(BATTERY)
        self.path = obj.get_object_path()
        self.name = prop(proxy, "Alias") or prop(proxy, "Name") or ""
        self.named = prop(proxy, "Name") is not None
        self.mac = prop(proxy, "Address", "")
        self.icon = prop(proxy, "Icon", "")
        self.paired = prop(proxy, "Paired", False)
        self.connected = prop(proxy, "Connected", False)
        self.rssi = prop(proxy, "RSSI")
        self.battery = prop(battery, "Percentage")


class Row(Gtk.Box):
    def __init__(self, panel, device):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, css_classes=["row"])
        self.panel = panel
        self.device = device
        self.status = None

        self.button = Gtk.Button(css_classes=["row-button"], hexpand=True)
        self.button.connect("clicked", lambda *_: panel.on_row_clicked(self))
        line = Gtk.Box(spacing=12)
        self.icon = Gtk.Label(css_classes=["icon"], width_request=18)
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, hexpand=True)
        self.name = Gtk.Label(xalign=0, ellipsize=3, css_classes=["name"])
        self.subtitle = Gtk.Label(xalign=0, ellipsize=3, css_classes=["subtitle"], visible=False)
        text.append(self.name)
        text.append(self.subtitle)
        self.spinner = Gtk.Spinner(visible=False)
        self.level = Gtk.Label(xalign=1, css_classes=["percent"])
        for w in (self.icon, text, self.spinner, self.level):
            line.append(w)
        self.button.set_child(line)

        # Beside the row's button rather than inside it, since GTK buttons can't nest
        self.disconnect_button = Gtk.Button(label=UNLINK, css_classes=["row-action", "icon"],
                                            tooltip_text="Disconnect", valign=Gtk.Align.CENTER)
        self.disconnect_button.connect("clicked", lambda *_: panel.disconnect(self))
        self.forget_button = Gtk.Button(label=TRASH, css_classes=["row-action", "icon", "danger"],
                                        tooltip_text="Delete", valign=Gtk.Align.CENTER)
        self.forget_button.connect("clicked", lambda *_: self.on_forget())
        self.confirm_source = 0
        top = Gtk.Box(spacing=4, css_classes=["row-line"])
        for w in (self.button, self.disconnect_button, self.forget_button):
            top.append(w)
        self.append(top)

        self.addresses = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["addresses"], visible=False)
        self.append(self.addresses)
        self.update(device)

    def on_forget(self):
        # Re-pairing is a chore, so deleting takes a second click while the button reads "Delete?"
        if self.confirm_source:
            self.reset_forget()
            self.panel.forget(self)
            return
        self.forget_button.set_label("Delete?")
        self.forget_button.add_css_class("confirm")
        self.forget_button.remove_css_class("icon")
        self.confirm_source = GLib.timeout_add(3000, lambda: self.reset_forget() and False)

    def reset_forget(self):
        if self.confirm_source:
            GLib.source_remove(self.confirm_source)
            self.confirm_source = 0
        self.forget_button.set_label(TRASH)
        self.forget_button.remove_css_class("confirm")
        self.forget_button.add_css_class("icon")

    def update(self, device):
        self.device = device
        glyph = ICONS.get(device.icon, FALLBACK)
        self.icon.set_label(glyph)
        (self.icon.add_css_class if glyph == FALLBACK else self.icon.remove_css_class)("brand")
        self.name.set_label(device.name)
        self.level.set_label(f"{device.rssi} dBm" if device.rssi is not None else "")
        (self.add_css_class if device.connected else self.remove_css_class)("active")
        self.disconnect_button.set_visible(device.connected)
        self.forget_button.set_visible(device.paired or device.connected)
        fill_lines(self.addresses, [device.mac] if device.mac else [], copy_button)
        self.refresh_subtitle()

    def set_status(self, text, error=False, busy=False):
        self.status = (text, error) if text else None
        self.spinner.set_visible(busy)
        self.spinner.set_spinning(busy)
        self.refresh_subtitle()

    def refresh_subtitle(self):
        device = self.device
        if self.status:
            text, error = self.status
        else:
            error = False
            parts = []
            if device.connected:
                parts.append("Connected")
            elif device.paired:
                parts.append("Paired")
            if device.battery is not None:
                parts.append(f"{device.battery}%")
            text = " · ".join(parts)
        self.subtitle.set_label(text)
        self.subtitle.set_visible(bool(text))
        (self.subtitle.add_css_class if error else self.subtitle.remove_css_class)("error")

    def close_drawer(self):
        self.reset_forget()


class BluetoothPanel(Popover):
    TITLE = "Bluetooth"

    def __init__(self, app, name):
        super().__init__(app, name)
        self.manager = None
        self.bus = None
        self.adapter = None
        self.adapter_path = None
        self.rows = {}
        self.busy = set()
        self.discovering = False
        self.rebuild_source = 0

        self.scanning = Gtk.Spinner(css_classes=["scanning"])
        self.header.append(self.scanning)
        self.power = Gtk.Switch(valign=Gtk.Align.CENTER, sensitive=False)
        self.power.connect("state-set", self.on_power)
        self.header.append(self.power)

        self.current = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["list"])
        self.body.append(self.current)
        lists = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.paired_label = Gtk.Label(label="Paired", xalign=0, css_classes=["section"], visible=False)
        self.paired = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["list"])
        self.nearby_label = Gtk.Label(label="Nearby", xalign=0, css_classes=["section"], visible=False)
        self.nearby = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["list"])
        for w in (self.paired_label, self.paired, self.nearby_label, self.nearby):
            lists.append(w)
        self.scroll = scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                    propagate_natural_height=True, max_content_height=330)
        scroll.set_child(lists)
        self.body.append(scroll)
        self.empty = Gtk.Label(label="Loading…", css_classes=["empty"], wrap=True)
        self.body.append(self.empty)
        self.add_settings_footer("Bluetooth settings", ["blueman-manager"])

        Gio.DBusObjectManagerClient.new_for_bus(Gio.BusType.SYSTEM, Gio.DBusObjectManagerClientFlags.NONE,
                                                BLUEZ, "/", None, None, None, self.on_manager)

    def on_manager(self, _source, result):
        try:
            self.manager = Gio.DBusObjectManagerClient.new_for_bus_finish(result)
        except GLib.Error:
            self.empty.set_label("No Bluetooth adapter")
            return
        self.bus = self.manager.get_connection()
        for signal in ("object-added", "object-removed", "interface-added", "interface-removed"):
            self.manager.connect(signal, lambda *_: self.schedule_rebuild())
        self.manager.connect("interface-proxy-properties-changed", self.on_properties)
        self.manager.connect("notify::name-owner", lambda *_: self.schedule_rebuild())
        self.power.set_sensitive(True)
        self.schedule_rebuild()

    def on_properties(self, _manager, _obj, proxy, changed, _invalidated):
        keys = changed.unpack()
        if proxy.get_interface_name() == ADAPTER and "Powered" in keys:
            if keys["Powered"]:
                self.start_discovery()
            else:
                self.discovering = False
        self.schedule_rebuild()

    def refresh(self):
        self.rebuild()
        self.start_discovery()

    def on_hide(self):
        self.stop_discovery()
        for row in self.rows.values():
            row.close_drawer()
            if row.device.path not in self.busy:
                row.set_status(None)
        self.schedule_rebuild()

    def tick(self):
        # Discovery can end on its own after a while, and BlueZ never reports it as a failure
        if self.adapter and prop(self.adapter, "Powered") and not prop(self.adapter, "Discovering"):
            self.discovering = False
            self.start_discovery()

    def call(self, path, interface, method, args, done=None, timeout=-1):
        def finished(bus, result):
            try:
                bus.call_finish(result)
            except GLib.Error as error:
                if done:
                    done(error)
                return
            if done:
                done(None)

        self.bus.call(BLUEZ, path, interface, method, args, None, Gio.DBusCallFlags.NONE, timeout, None, finished)

    def set_property(self, path, interface, name, value, done=None):
        self.call(path, PROPERTIES, "Set", GLib.Variant("(ssv)", (interface, name, value)), done)

    def start_discovery(self):
        if self.discovering or not self.adapter or not self.get_visible() or not prop(self.adapter, "Powered"):
            return
        self.discovering = True
        self.call(self.adapter_path, ADAPTER, "StartDiscovery", None)

    def stop_discovery(self):
        if self.discovering and self.bus:
            self.call(self.adapter_path, ADAPTER, "StopDiscovery", None)
        self.discovering = False

    def on_power(self, _switch, state):
        if self.adapter:
            self.set_property(self.adapter_path, ADAPTER, "Powered", GLib.Variant("b", state))
        return False

    def schedule_rebuild(self):
        if not self.rebuild_source:
            self.rebuild_source = GLib.timeout_add(150, self.rebuild)

    def find_adapter(self):
        if not self.manager or not self.manager.get_name_owner():
            return None, None
        for obj in self.manager.get_objects():
            proxy = obj.get_interface(ADAPTER)
            if proxy:
                return obj.get_object_path(), proxy
        return None, None

    def visible_devices(self):
        found = []
        for obj in self.manager.get_objects():
            if obj.get_interface(DEVICE):
                device = Device(obj)
                nearby = device.rssi is not None and device.named
                if device.paired or device.connected or device.path in self.busy or nearby:
                    found.append(device)
        return found

    def rebuild(self):
        self.rebuild_source = 0
        self.adapter_path, self.adapter = self.find_adapter()
        powered = bool(self.adapter and prop(self.adapter, "Powered"))
        self.power.handler_block_by_func(self.on_power)
        self.power.set_active(powered)
        self.power.set_state(powered)
        self.power.set_sensitive(bool(self.adapter))
        self.power.handler_unblock_by_func(self.on_power)
        if prop(self.adapter, "Discovering"):
            self.scanning.start()
        else:
            self.scanning.stop()

        devices = {d.path: d for d in self.visible_devices()} if powered else {}
        for path in list(self.rows):
            if path not in devices:
                row = self.rows.pop(path)
                row.get_parent().remove(row)

        def place(device):
            if device.connected:
                return self.current
            return self.paired if device.paired else self.nearby

        ordered = sorted(devices.values(), key=lambda d: (-(d.rssi or -200) if not d.paired else 0, d.name.lower()))
        for device in ordered:
            row = self.rows.get(device.path)
            if row:
                row.update(device)
            else:
                row = self.rows[device.path] = Row(self, device)
            target = place(device)
            if row.get_parent() is not target:
                if row.get_parent():
                    row.get_parent().remove(row)
                target.append(row)
        for box in (self.current, self.paired, self.nearby):
            previous = None
            for device in ordered:
                row = self.rows[device.path]
                if row.get_parent() is box:
                    box.reorder_child_after(row, previous)
                    previous = row

        self.current.set_visible(self.current.get_first_child() is not None)
        self.paired_label.set_visible(self.paired.get_first_child() is not None)
        self.paired.set_visible(self.paired.get_first_child() is not None)
        self.nearby_label.set_visible(self.nearby.get_first_child() is not None)
        self.scroll.set_visible(self.paired.get_first_child() is not None or self.nearby.get_first_child() is not None)
        if not self.adapter:
            message = "No Bluetooth adapter"
        elif not powered:
            message = "Bluetooth is off"
        elif not devices:
            message = "Looking for devices…"
        else:
            message = None
        self.empty.set_label(message or "")
        self.empty.set_visible(bool(message))
        return False

    def on_row_clicked(self, row):
        device = row.device
        if device.path in self.busy or device.connected:
            return
        if device.paired:
            self.connect_device(row)
        else:
            self.pair(row)

    def begin(self, row, text):
        self.busy.add(row.device.path)
        row.close_drawer()
        row.set_status(text, busy=True)

    def finish(self, row, error=None):
        self.busy.discard(row.device.path)
        row.set_status(explain(error) if error else None, error=bool(error))
        self.schedule_rebuild()

    def connect_device(self, row):
        self.begin(row, "Connecting…")
        self.call(row.device.path, DEVICE, "Connect", None, lambda error: self.finish(row, error), 30000)

    def pair(self, row):
        self.begin(row, "Pairing…")

        def paired(error):
            if error:
                self.finish(row, error)
                return
            row.set_status("Connecting…", busy=True)
            self.set_property(row.device.path, DEVICE, "Trusted", GLib.Variant("b", True),
                              lambda _error: self.connect_device(row))

        self.call(row.device.path, DEVICE, "Pair", None, paired, 60000)

    def disconnect(self, row):
        self.begin(row, "Disconnecting…")
        self.call(row.device.path, DEVICE, "Disconnect", None, lambda error: self.finish(row, error))

    def forget(self, row):
        self.begin(row, "Forgetting…")
        self.call(self.adapter_path, ADAPTER, "RemoveDevice", GLib.Variant("(o)", (row.device.path,)),
                  lambda error: self.finish(row, error))
