import gi

gi.require_version("Gtk", "4.0")
gi.require_version("NM", "1.0")
from gi.repository import GLib, Gtk, NM

from common import Popover, copy_button, fill_lines, pill, run_async

LOCK = "\uf023"

ApSec = getattr(NM, "80211ApSecurityFlags")
ApFlags = getattr(NM, "80211ApFlags")
Reason = NM.DeviceStateReason
FAILURES = {
    Reason.NO_SECRETS: "Wrong password",
    Reason.SUPPLICANT_DISCONNECT: "Wrong password",
    Reason.SUPPLICANT_TIMEOUT: "Couldn't authenticate; check the password",
    Reason.IP_CONFIG_UNAVAILABLE: "Joined, but the router gave out no address",
    Reason.SSID_NOT_FOUND: "Out of range",
}
CONNECTING = {
    NM.DeviceState.PREPARE: "Connecting…",
    NM.DeviceState.CONFIG: "Connecting…",
    NM.DeviceState.NEED_AUTH: "Checking password…",
    NM.DeviceState.IP_CONFIG: "Getting an address…",
    NM.DeviceState.IP_CHECK: "Getting an address…",
    NM.DeviceState.SECONDARIES: "Getting an address…",
}


class Network:
    def __init__(self, ssid, ap):
        self.ssid = ssid
        self.aps = [ap]
        self.saved = []
        flags, wpa, rsn = ap.get_flags(), ap.get_wpa_flags(), ap.get_rsn_flags()
        mgmt = wpa | rsn
        self.secure = bool(flags & ApFlags.PRIVACY) or bool(mgmt)
        self.enterprise = bool(mgmt & ApSec.KEY_MGMT_802_1X)
        self.sae_only = bool(mgmt & ApSec.KEY_MGMT_SAE) and not mgmt & ApSec.KEY_MGMT_PSK
        self.wep = self.secure and not mgmt

    @property
    def ap(self):
        return max(self.aps, key=lambda ap: ap.get_strength())

    @property
    def strength(self):
        return self.ap.get_strength()


def band(ap):
    mhz = ap.get_frequency()
    return "6 GHz" if mhz >= 5925 else "5 GHz" if mhz >= 5000 else "2.4 GHz"


def parse_levels(text):
    # NetworkManager only reports a percentage, so dBm comes from iw's scan cache and link status
    levels, mac = {}, None
    for line in text.splitlines():
        words = line.split()
        if line.startswith(("BSS ", "Connected to ")):
            mac = words[2 if line.startswith("Connected") else 1][:17].lower()
        elif words[:1] == ["signal:"] and mac:
            levels[mac] = round(float(words[1]))
    return levels


class SignalIcon(Gtk.DrawingArea):
    def __init__(self):
        super().__init__(content_width=18, content_height=14, valign=Gtk.Align.CENTER)
        self.strength = 0
        self.set_draw_func(self.draw)

    def set_strength(self, strength):
        self.strength = strength
        self.queue_draw()

    def draw(self, _area, cr, width, height):
        color = self.get_color()
        lit = sum(self.strength > t for t in (0, 30, 55, 75))
        bar, gap = 3, (width - 4 * 3) / 3
        for i in range(4):
            h = height * (i + 1) / 4
            alpha = color.alpha if i < lit else color.alpha * 0.25
            cr.set_source_rgba(color.red, color.green, color.blue, alpha)
            x, y, r = i * (bar + gap), height - h, bar / 2
            cr.new_sub_path()
            cr.arc(x + r, y + r, r, 3.1416, 0)
            cr.line_to(x + bar, height)
            cr.line_to(x, height)
            cr.close_path()
            cr.fill()


class Row(Gtk.Box):
    def __init__(self, panel, network):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, css_classes=["row"])
        self.panel = panel
        self.network = network
        self.status = None

        self.button = Gtk.Button(css_classes=["row-button"])
        self.button.connect("clicked", lambda *_: panel.on_row_clicked(self))
        line = Gtk.Box(spacing=12)
        self.signal = SignalIcon()
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, hexpand=True)
        self.name = Gtk.Label(xalign=0, ellipsize=3, css_classes=["name"])
        self.subtitle = Gtk.Label(xalign=0, ellipsize=3, css_classes=["subtitle"], visible=False)
        text.append(self.name)
        text.append(self.subtitle)
        self.spinner = Gtk.Spinner(visible=False)
        self.percent = Gtk.Label(xalign=1, width_chars=4, css_classes=["percent"])
        self.lock = Gtk.Label(label=LOCK, css_classes=["icon", "dim", "lock"])
        for w in (self.signal, text, self.spinner, self.percent, self.lock):
            line.append(w)
        self.button.set_child(line)
        self.append(self.button)

        self.addresses = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["addresses"], visible=False)
        self.append(self.addresses)
        self.aps = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["aps"])
        self.append(self.aps)

        self.revealer = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN,
                                     transition_duration=160)
        self.drawer = Gtk.Box(spacing=8, css_classes=["drawer"])
        self.revealer.set_child(self.drawer)
        self.append(self.revealer)
        self.update(network)

    def update(self, network):
        self.network = network
        self.name.set_label(network.ssid)
        self.signal.set_strength(network.strength)
        levels = self.panel.levels
        best = max((levels[ap.get_bssid().lower()] for ap in network.aps if ap.get_bssid().lower() in levels),
                   default=None)
        self.percent.set_label(f"{best} dBm" if best is not None else f"{network.strength}%")
        self.show_aps(network, levels)
        # Hidden by opacity rather than visibility, so the percentages stay in one column
        self.lock.set_opacity(1 if network.secure else 0)
        self.refresh_subtitle()

    def set_status(self, text, error=False, busy=False):
        self.status = (text, error) if text else None
        self.spinner.set_visible(busy)
        self.spinner.set_spinning(busy)
        self.refresh_subtitle()

    def refresh_subtitle(self):
        if self.status:
            text, error = self.status
        elif self.has_css_class("active"):
            text, error = self.panel.connected_detail(), False
        elif self.network.saved:
            text, error = "Saved", False
        else:
            text, error = "", False
        self.subtitle.set_label(text)
        self.subtitle.set_visible(bool(text))
        (self.subtitle.add_css_class if error else self.subtitle.remove_css_class)("error")

    def set_active(self, active):
        (self.add_css_class if active else self.remove_css_class)("active")
        self.refresh_subtitle()
        fill_lines(self.addresses, self.panel.addresses() if active else [], copy_button)

    def show_aps(self, network, levels):
        active = self.panel.device.get_active_access_point()
        active = active.get_bssid().lower() if active else None
        lines = [(ap.get_bssid().lower(), band(ap), levels.get(ap.get_bssid().lower()), ap.get_strength())
                 for ap in sorted(network.aps, key=lambda ap: -ap.get_strength())]
        # Rebuilt only on change, so a periodic refresh never swaps a button out from under a click
        if (lines, active) == getattr(self, "shown_aps", None):
            return
        self.shown_aps = (lines, active)
        while (child := self.aps.get_first_child()):
            self.aps.remove(child)
        for mac, freq_band, dbm, strength in lines:
            level = f"{dbm} dBm" if dbm is not None else f"{strength}%"
            line = Gtk.Box(spacing=12)
            line.append(Gtk.Label(label=mac, xalign=0, hexpand=True))
            line.append(Gtk.Label(label=freq_band, xalign=0, width_chars=7))
            line.append(Gtk.Label(label=level, xalign=1, width_chars=7,
                                  css_classes=[] if dbm is not None else ["stale"]))
            button = Gtk.Button(child=line, css_classes=["address", "ap"], tooltip_text="Copy MAC address")
            if mac == active:
                button.add_css_class("in-use")
            button.connect("clicked", lambda b, m=mac: b.get_clipboard().set(m))
            self.aps.append(button)

    def open_drawer(self, *widgets):
        child = self.drawer.get_first_child()
        while child:
            self.drawer.remove(child)
            child = self.drawer.get_first_child()
        for w in widgets:
            self.drawer.append(w)
        self.add_css_class("open")
        self.revealer.set_reveal_child(True)

    def close_drawer(self):
        self.remove_css_class("open")
        self.revealer.set_reveal_child(False)

    @property
    def is_open(self):
        return self.revealer.get_reveal_child()


class WifiPanel(Popover):
    TITLE = "Wi-Fi"

    def __init__(self, app, name):
        super().__init__(app, name)
        self.client = None
        self.device = None
        self.levels_running = False
        self.rows = {}
        self.levels = {}
        self.pending = None
        self.rebuild_source = 0

        self.scanning = Gtk.Spinner(css_classes=["scanning"])
        self.header.append(self.scanning)
        self.radio = Gtk.Switch(valign=Gtk.Align.CENTER, sensitive=False)
        self.radio.connect("state-set", self.on_radio)
        self.header.append(self.radio)

        self.current = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["list"])
        self.body.append(self.current)
        self.others_label = Gtk.Label(label="Networks", xalign=0, css_classes=["section"], visible=False)
        self.body.append(self.others_label)
        self.others = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["list"])
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                    propagate_natural_height=True, max_content_height=330)
        scroll.set_child(self.others)
        self.body.append(scroll)
        self.empty = Gtk.Label(label="Loading…", css_classes=["empty"], wrap=True)
        self.body.append(self.empty)
        self.add_settings_footer("Network settings", ["nm-connection-editor"])

    def set_client(self, client):
        self.client = client
        self.device = next((d for d in client.get_devices() if isinstance(d, NM.DeviceWifi)), None)
        self.radio.set_sensitive(True)
        client.connect("notify::wireless-enabled", lambda *_: self.schedule_rebuild())
        client.connect("connection-added", lambda *_: self.schedule_rebuild())
        client.connect("connection-removed", lambda *_: self.schedule_rebuild())
        if self.device:
            for signal in ("access-point-added", "access-point-removed", "notify::active-access-point",
                           "notify::ip4-config", "notify::ip6-config"):
                self.device.connect(signal, lambda *_: self.schedule_rebuild())
            self.device.connect("state-changed", self.on_device_state)
            self.device.connect("notify::last-scan", self.on_scanned)
        if self.get_visible():
            self.refresh()

    def refresh(self):
        if not self.client:
            return
        self.rebuild()
        self.refresh_levels()
        self.scan()

    def on_hide(self):
        for row in self.rows.values():
            row.close_drawer()
            if not self.pending or row.network.ssid != self.pending[0]:
                row.set_status(None)

    def tick(self):
        # Addresses change inside a config object without replacing it, e.g. IPv6 privacy rotation
        self.refresh_levels()
        self.schedule_rebuild()

    def on_scanned(self, *_):
        self.scanning.stop()
        self.refresh_levels()

    def refresh_levels(self):
        if not self.device or self.levels_running:
            return
        self.levels_running = True
        iface = self.device.get_iface()
        run_async(["sh", "-c", 'iw dev "$1" scan dump; iw dev "$1" link', "sh", iface], self.on_levels)

    def on_levels(self, _ok, out, _err):
        self.levels_running = False
        levels = parse_levels(out)
        if levels != self.levels:
            self.levels = levels
            self.schedule_rebuild()

    def scan(self):
        if self.device and self.client.wireless_get_enabled():
            self.scanning.start()
            self.device.request_scan_async(None, self.on_scan_done)

    def on_scan_done(self, device, result):
        try:
            device.request_scan_finish(result)
        except GLib.Error:
            self.scanning.stop()

    def on_radio(self, _switch, state):
        self.client.dbus_set_property(NM.DBUS_PATH, NM.DBUS_INTERFACE, "WirelessEnabled",
                                      GLib.Variant("b", state), -1, None, None)
        if state:
            GLib.timeout_add(1500, lambda: self.scan() and False)
        return False

    def schedule_rebuild(self):
        if not self.rebuild_source:
            self.rebuild_source = GLib.timeout_add(120, self.rebuild)

    def networks(self):
        found = {}
        for ap in self.device.get_access_points():
            raw = ap.get_ssid()
            if raw is None:
                continue
            ssid = NM.utils_ssid_to_utf8(raw.get_data())
            if not ssid:
                continue
            if ssid in found:
                found[ssid].aps.append(ap)
            else:
                found[ssid] = Network(ssid, ap)
        for conn in self.client.get_connections():
            wireless = conn.get_setting_wireless()
            if wireless and wireless.get_ssid():
                ssid = NM.utils_ssid_to_utf8(wireless.get_ssid().get_data())
                if ssid in found:
                    found[ssid].saved.append(conn)
        return found

    def active_ssid(self):
        ap = self.device.get_active_access_point() if self.device else None
        if ap and ap.get_ssid() and self.device.get_state() == NM.DeviceState.ACTIVATED:
            return NM.utils_ssid_to_utf8(ap.get_ssid().get_data())
        return None

    def connected_detail(self):
        return "Connected"

    def addresses(self):
        found = []
        for config in (self.device.get_ip4_config(), self.device.get_ip6_config()) if self.device else ():
            for address in config.get_addresses() if config else []:
                found.append(f"{address.get_address()}/{address.get_prefix()}")
        return sorted(found, key=lambda a: (":" in a, a.startswith("fe80:")))

    def rebuild(self):
        self.rebuild_source = 0
        if not self.client:
            return False
        enabled = self.client.wireless_get_enabled()
        self.radio.handler_block_by_func(self.on_radio)
        self.radio.set_active(enabled)
        self.radio.set_state(enabled)
        self.radio.handler_unblock_by_func(self.on_radio)

        found = self.networks() if self.device and enabled else {}
        active = self.active_ssid()
        pending = self.pending[0] if self.pending else None

        for ssid in list(self.rows):
            if ssid not in found and ssid != pending:
                row = self.rows.pop(ssid)
                row.get_parent().remove(row)

        ordered = sorted(found.values(), key=lambda n: (not n.saved, -n.strength, n.ssid.lower()))
        for network in ordered:
            row = self.rows.get(network.ssid)
            if row:
                row.update(network)
            else:
                row = self.rows[network.ssid] = Row(self, network)
            is_active = network.ssid == active
            target = self.current if is_active else self.others
            if row.get_parent() is not target:
                if row.get_parent():
                    row.get_parent().remove(row)
                target.append(row)
            row.set_active(is_active)
        previous = None
        for network in ordered:
            row = self.rows[network.ssid]
            if row.get_parent() is self.others:
                self.others.reorder_child_after(row, previous)
                previous = row

        self.current.set_visible(self.current.get_first_child() is not None)
        has_others = self.others.get_first_child() is not None
        self.others_label.set_visible(has_others)
        if not self.device:
            message = "No Wi-Fi adapter"
        elif not enabled:
            message = "Wi-Fi is off"
        elif not found:
            message = "Looking for networks…"
        else:
            message = None
        self.empty.set_label(message or "")
        self.empty.set_visible(bool(message))
        return False

    def on_row_clicked(self, row):
        if row.is_open:
            row.close_drawer()
            return
        for other in self.rows.values():
            if other is not row:
                other.close_drawer()
        network = row.network
        if row.has_css_class("active"):
            row.open_drawer(pill("Disconnect", self.disconnect),
                            pill("Forget", lambda: self.forget(row), "danger"))
        elif network.saved:
            self.activate_saved(row)
        elif network.enterprise:
            row.set_status("Needs a login; use Network settings", error=True)
        elif network.secure:
            self.ask_password(row)
        else:
            self.connect_new(row, None)

    def ask_password(self, row):
        entry = Gtk.PasswordEntry(show_peek_icon=True, hexpand=True, placeholder_text="Password")
        entry.add_css_class("field")
        submit = lambda *_: entry.get_text() and self.connect_new(row, entry.get_text())
        entry.connect("activate", submit)
        row.open_drawer(entry, pill("Join", submit))
        entry.grab_focus()

    def activate_saved(self, row):
        self.begin(row)
        self.client.activate_connection_async(row.network.saved[0], self.device,
                                              row.network.ap.get_path(), None, self.on_activated)

    def connect_new(self, row, password):
        network = row.network
        conn = NM.SimpleConnection.new()
        s_con = NM.SettingConnection.new()
        s_con.set_property(NM.SETTING_CONNECTION_ID, network.ssid)
        s_con.set_property(NM.SETTING_CONNECTION_TYPE, "802-11-wireless")
        conn.add_setting(s_con)
        s_wifi = NM.SettingWireless.new()
        s_wifi.set_property(NM.SETTING_WIRELESS_SSID, network.ap.get_ssid())
        conn.add_setting(s_wifi)
        if password is not None:
            s_sec = NM.SettingWirelessSecurity.new()
            if network.wep:
                s_sec.set_property(NM.SETTING_WIRELESS_SECURITY_KEY_MGMT, "none")
                s_sec.set_wep_key(0, password)
            else:
                s_sec.set_property(NM.SETTING_WIRELESS_SECURITY_KEY_MGMT,
                                   "sae" if network.sae_only else "wpa-psk")
                s_sec.set_property(NM.SETTING_WIRELESS_SECURITY_PSK, password)
            conn.add_setting(s_sec)
        row.close_drawer()
        self.begin(row, new=True)
        self.client.add_and_activate_connection_async(conn, self.device, network.ap.get_path(),
                                                      None, self.on_added)

    def begin(self, row, new=False):
        self.pending = (row.network.ssid, new)
        row.set_status("Connecting…", busy=True)

    def on_activated(self, client, result):
        try:
            client.activate_connection_finish(result)
        except GLib.Error as error:
            self.fail(error.message)

    def on_added(self, client, result):
        try:
            client.add_and_activate_connection_finish(result)
        except GLib.Error as error:
            self.fail(error.message)

    def pending_row(self):
        return self.rows.get(self.pending[0]) if self.pending else None

    def on_device_state(self, _device, new, _old, reason):
        row = self.pending_row()
        if not row:
            return
        if new in CONNECTING:
            row.set_status(CONNECTING[new], busy=True)
        elif new == NM.DeviceState.ACTIVATED:
            self.pending = None
            row.set_status(None)
            self.schedule_rebuild()
        elif new == NM.DeviceState.FAILED:
            self.fail(FAILURES.get(reason, "Couldn't connect"), reason)

    def fail(self, message, reason=None):
        row = self.pending_row()
        if not row:
            return
        ssid, new = self.pending
        self.pending = None
        row.set_status(message, error=True)
        # A just-made profile with a bad password would otherwise be retried on every boot
        if new and reason in (Reason.NO_SECRETS, Reason.SUPPLICANT_DISCONNECT, Reason.SUPPLICANT_TIMEOUT):
            for conn in self.networks().get(ssid, Network(ssid, row.network.ap)).saved:
                conn.delete_async(None, None)
        if new and reason is not None and row.network.secure and not row.network.enterprise:
            self.ask_password(row)
        self.schedule_rebuild()

    def disconnect(self):
        self.device.disconnect_async(None, None)

    def forget(self, row):
        for conn in row.network.saved:
            conn.delete_async(None, None)
        self.disconnect()
