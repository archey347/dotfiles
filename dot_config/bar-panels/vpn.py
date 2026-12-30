import json
import shutil

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("NM", "1.0")
from gi.repository import GLib, Gtk, NM

from common import Popover, copy_button, fill_lines, run_async

SHIELD = "\uf3ed"
TAILSCALE = "tailscale"
KINDS = ("wireguard", "vpn")
PLUGINS = {"openvpn": "OpenVPN", "wireguard": "WireGuard", "strongswan": "strongSwan",
           "openconnect": "OpenConnect", "l2tp": "L2TP", "pptp": "PPTP", "vpnc": "Cisco VPN",
           "openswan": "Openswan", "libreswan": "Libreswan", "sstp": "SSTP", "fortisslvpn": "Fortinet"}

Reason = NM.ActiveConnectionStateReason
FAILURES = {
    "NO_SECRETS": "Needs a password; use VPN settings",
    "LOGIN_FAILED": "Wrong username or password",
    "CONNECT_TIMEOUT": "Timed out",
    "SERVICE_START_TIMEOUT": "The VPN service didn't start",
    "SERVICE_START_FAILED": "The VPN service didn't start",
    "IP_CONFIG_INVALID": "The server gave no usable address",
    "DEVICE_DISCONNECTED": "The network went away",
    "SERVICE_STOPPED": "The VPN service stopped",
    "DEPENDENCY_FAILED": "A required connection failed",
}
QUIET = {"NONE", "UNKNOWN", "USER_DISCONNECTED", "CONNECTION_REMOVED", "DEVICE_REMOVED"}


def nick(reason, enum):
    return getattr(reason, "value_nick", None) or enum(reason).value_nick


def failure_text(reason):
    name = nick(reason, Reason).upper().replace("-", "_")
    if name in QUIET:
        return None
    return FAILURES.get(name, "Couldn't connect")


def human_bytes(count):
    size = float(count)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1000 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1000


def traffic(iface):
    try:
        values = []
        for kind in ("rx", "tx"):
            with open(f"/sys/class/net/{iface}/statistics/{kind}_bytes") as f:
                values.append(int(f.read()))
    except (OSError, ValueError):
        return ""
    return f"↓ {human_bytes(values[0])}  ↑ {human_bytes(values[1])}"


def plugin_name(conn):
    if conn.get_connection_type() == "wireguard":
        return "WireGuard"
    vpn = conn.get_setting_vpn()
    service = vpn.get_service_type() if vpn else ""
    short = service.rsplit(".", 1)[-1] if service else "VPN"
    return PLUGINS.get(short, short)


class Profile:
    """What a row shows: an NM profile, or Tailscale, which has none."""

    def __init__(self, key, name, kind, conn=None):
        self.key = key
        self.name = name
        self.kind = kind
        self.conn = conn
        self.active = None
        self.state = "off"
        self.iface = None
        self.addresses = []
        self.endpoints = []


class Row(Gtk.Box):
    def __init__(self, panel, profile):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, css_classes=["row"])
        self.panel = panel
        self.profile = profile

        self.button = Gtk.Button(css_classes=["row-button"])
        self.button.connect("clicked", lambda *_: self.switch.set_active(not self.switch.get_active()))
        line = Gtk.Box(spacing=12)
        line.append(Gtk.Label(label=SHIELD, css_classes=["icon", "dim"], width_chars=2))
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, hexpand=True)
        self.name = Gtk.Label(xalign=0, ellipsize=3, css_classes=["name"])
        self.subtitle = Gtk.Label(xalign=0, ellipsize=3, css_classes=["subtitle"])
        text.append(self.name)
        text.append(self.subtitle)
        self.spinner = Gtk.Spinner(visible=False)
        self.switch = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.switch.connect("state-set", self.on_switch)
        for w in (text, self.spinner, self.switch):
            line.append(w)
        self.button.set_child(line)
        self.append(self.button)

        self.lines = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["addresses"], visible=False)
        self.append(self.lines)
        self.traffic = Gtk.Label(xalign=0, css_classes=["percent"], visible=False,
                                 margin_start=46, margin_bottom=8)
        self.append(self.traffic)

    def on_switch(self, _switch, state):
        self.panel.set_enabled(self.profile, state)
        return False

    def update(self, profile, status, busy, error):
        self.profile = profile
        self.name.set_label(profile.name)
        on = profile.state in ("on", "connecting")
        self.switch.handler_block_by_func(self.on_switch)
        self.switch.set_active(on)
        self.switch.set_state(on)
        self.switch.handler_unblock_by_func(self.on_switch)

        connected = profile.state == "on"
        (self.add_css_class if connected else self.remove_css_class)("active")
        self.spinner.set_visible(busy)
        self.spinner.set_spinning(busy)
        text = error or f"{profile.kind} · {status}"
        self.subtitle.set_label(text)
        (self.subtitle.add_css_class if error else self.subtitle.remove_css_class)("error")
        fill_lines(self.lines, profile.endpoints + profile.addresses if connected else [], copy_button)
        self.update_traffic()

    def update_traffic(self):
        text = traffic(self.profile.iface) if self.profile.state == "on" and self.profile.iface else ""
        self.traffic.set_label(text)
        self.traffic.set_visible(bool(text))


class VpnPanel(Popover):
    TITLE = "VPN"

    def __init__(self, app, name):
        super().__init__(app, name)
        self.client = None
        self.rows = {}
        self.errors = {}
        self.requested = set()
        self.tailscale = {}
        self.tailscale_path = shutil.which("tailscale")
        self.tailscale_running = False
        self.rebuild_source = 0

        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["list"])
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                    propagate_natural_height=True, max_content_height=400)
        scroll.set_child(self.list)
        self.body.append(scroll)
        self.empty = Gtk.Label(label="Loading…", css_classes=["empty"], wrap=True)
        self.body.append(self.empty)
        self.add_settings_footer("VPN settings", ["nm-connection-editor"])

    def set_client(self, client):
        self.client = client
        for signal in ("connection-added", "connection-removed", "active-connection-added",
                       "active-connection-removed"):
            client.connect(signal, lambda *_: self.schedule_rebuild())
        if self.get_visible():
            self.refresh()

    def refresh(self):
        if self.client:
            self.rebuild()
        self.poll_tailscale()

    def tick(self):
        self.poll_tailscale()
        for row in self.rows.values():
            row.update_traffic()
        # Addresses can change inside a config object without replacing it
        self.schedule_rebuild()

    def on_hide(self):
        self.errors.clear()
        self.schedule_rebuild()

    def schedule_rebuild(self):
        if not self.rebuild_source:
            self.rebuild_source = GLib.timeout_add(120, self.rebuild)

    def poll_tailscale(self):
        if not self.tailscale_path or self.tailscale_running:
            return
        self.tailscale_running = True
        run_async([self.tailscale_path, "status", "--json"], self.on_tailscale)

    def on_tailscale(self, ok, out, _err):
        self.tailscale_running = False
        try:
            status = json.loads(out) if ok else {}
        except ValueError:
            status = {}
        if status != self.tailscale:
            self.tailscale = status
            self.schedule_rebuild()

    def watch(self, active):
        if getattr(active, "watched", False):
            return
        active.watched = True
        active.connect("state-changed", self.on_active_state, active)
        if isinstance(active, NM.VpnConnection):
            active.connect("vpn-state-changed", self.on_vpn_state, active)

    def on_active_state(self, _active, state, reason, active):
        if state == NM.ActiveConnectionState.DEACTIVATED:
            self.record_failure(active.get_uuid(), failure_text(reason))
        self.schedule_rebuild()

    def on_vpn_state(self, _active, state, reason, active):
        if state == NM.VpnConnectionState.FAILED:
            name = nick(reason, NM.VpnConnectionStateReason).upper().replace("-", "_")
            self.record_failure(active.get_uuid(), FAILURES.get(name, "Couldn't connect"))
        self.schedule_rebuild()

    def record_failure(self, key, message):
        if message:
            self.errors[key] = message

    def profiles(self):
        actives = {}
        for active in self.client.get_active_connections():
            if active.get_connection_type() in KINDS:
                self.watch(active)
                actives[active.get_uuid()] = active
        found = []
        for conn in self.client.get_connections():
            if conn.get_connection_type() not in KINDS:
                continue
            profile = Profile(conn.get_uuid(), conn.get_id(), plugin_name(conn), conn)
            active = actives.get(profile.key)
            if active:
                self.fill_active(profile, active)
            found.append(profile)
        if self.tailscale_path:
            found.append(self.tailscale_profile())
        return sorted(found, key=lambda p: (p.state != "on", p.name.lower()))

    def fill_active(self, profile, active):
        profile.active = active
        state = active.get_state()
        profile.state = {NM.ActiveConnectionState.ACTIVATED: "on",
                         NM.ActiveConnectionState.ACTIVATING: "connecting",
                         NM.ActiveConnectionState.DEACTIVATING: "disconnecting"}.get(state, "off")
        if profile.state != "on":
            return
        for device in active.get_devices():
            profile.iface = device.get_ip_iface() or device.get_iface()
            break
        for config in (active.get_ip4_config(), active.get_ip6_config()):
            for address in config.get_addresses() if config else []:
                profile.addresses.append(f"{address.get_address()}/{address.get_prefix()}")
        profile.addresses.sort(key=lambda a: (":" in a, a.startswith("fe80:")))
        wireguard = profile.conn.get_setting_by_name("wireguard")
        for i in range(wireguard.get_peers_len() if wireguard else 0):
            endpoint = wireguard.get_peer(i).get_endpoint()
            if endpoint:
                profile.endpoints.append(endpoint)

    def tailscale_profile(self):
        profile = Profile(TAILSCALE, "Tailscale", "Tailscale")
        backend = self.tailscale.get("BackendState")
        if backend == "Running":
            profile.state = "on"
            profile.iface = "tailscale0"
            profile.addresses = list(self.tailscale.get("TailscaleIPs", []))
        elif backend == "Starting":
            profile.state = "connecting"
        return profile

    def status_for(self, profile):
        if profile.key in self.errors and profile.key not in self.requested and profile.state == "off":
            return self.errors[profile.key], True, False
        if profile.key in self.requested and profile.state != "on":
            return "Connecting…", False, True
        if profile.state == "connecting":
            return "Connecting…", False, True
        if profile.state == "disconnecting":
            return "Disconnecting…", False, True
        if profile.state == "on":
            return "Connected", False, False
        if profile.key == TAILSCALE and self.tailscale.get("BackendState") == "NeedsLogin":
            return "Needs a login; run tailscale up", False, False
        return "Off", False, False

    def rebuild(self):
        self.rebuild_source = 0
        if not self.client:
            return False
        profiles = self.profiles()
        keys = {p.key for p in profiles}
        for key in list(self.rows):
            if key not in keys:
                row = self.rows.pop(key)
                self.list.remove(row)
        previous = None
        for profile in profiles:
            if profile.state != "off":
                self.requested.discard(profile.key)
            status, error, busy = self.status_for(profile)
            row = self.rows.get(profile.key)
            if not row:
                row = self.rows[profile.key] = Row(self, profile)
                self.list.append(row)
            row.update(profile, status, busy, status if error else None)
            self.list.reorder_child_after(row, previous)
            previous = row
        self.empty.set_label("No VPN profiles")
        self.empty.set_visible(not profiles)
        return False

    def set_enabled(self, profile, enable):
        if self.rows.get(profile.key) is None or (profile.state in ("on", "connecting")) == enable:
            return
        self.errors.pop(profile.key, None)
        if profile.key == TAILSCALE:
            self.toggle_tailscale(enable)
        elif enable:
            self.requested.add(profile.key)
            self.client.activate_connection_async(profile.conn, None, None, None,
                                                  self.on_activated, profile.key)
        elif profile.active:
            self.client.deactivate_connection_async(profile.active, None, self.on_deactivated)
        self.schedule_rebuild()

    def on_activated(self, client, result, key):
        try:
            client.activate_connection_finish(result)
        except GLib.Error as error:
            self.requested.discard(key)
            self.errors[key] = "Needs a password; use VPN settings" if "secrets" in error.message \
                else "Couldn't connect"
            self.schedule_rebuild()

    def on_deactivated(self, client, result):
        try:
            client.deactivate_connection_finish(result)
        except GLib.Error:
            pass

    def toggle_tailscale(self, enable):
        argv = [self.tailscale_path, *(["up", "--accept-routes"] if enable else ["down"])]
        if enable:
            self.requested.add(TAILSCALE)

        def done(ok, _out, err):
            self.requested.discard(TAILSCALE)
            if not ok:
                self.errors[TAILSCALE] = (err.strip().splitlines() or ["Couldn't connect"])[-1]
            self.tailscale_running = False
            self.poll_tailscale()
            self.schedule_rebuild()

        run_async(argv, done)
