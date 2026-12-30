import json
import time

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk

from common import Popover, clear, run_async

SPEAKER, MUTED, HEADPHONES, DISPLAY = "\uf028", "\uf6a9", "\uf025", "\uf26c"
BLUETOOTH, USB, MIC, MIC_OFF, CHECK, LAPTOP, MUSIC, VIDEO = (
    "\uf293", "\uf287", "\uf130", "\uf131", "\uf00c", "\uf109", "\uf001", "\uf03d")
MAX = 150
SEND_EVERY = 50
SETTLE = 0.6

KINDS = {
    "sink": {"title": "Output", "list": "list-sinks", "set": "set-sink-volume", "mute": "set-sink-mute",
             "default": "set-default-sink", "on": SPEAKER, "off": MUTED},
    "source": {"title": "Input", "list": "list-sources", "set": "set-source-volume", "mute": "set-source-mute",
               "default": "set-default-source", "on": MIC, "off": MIC_OFF},
    "sink-input": {"set": "set-sink-input-volume", "mute": "set-sink-input-mute", "on": SPEAKER, "off": MUTED},
}


def percent(item):
    values = [v["value"] for v in item.get("volume", {}).values()]
    return round(max(values, default=0) * 100 / 65536)


def classify(item, is_source):
    props = item.get("properties", {})
    ports = {p["name"]: p["description"] for p in item.get("ports", [])}
    port = item.get("active_port") or ""
    probe = " ".join((item["name"], port, ports.get(port, ""))).lower()
    form = props.get("device.form_factor", "")
    if item["name"].startswith("bluez") or props.get("device.api") == "bluez5":
        return BLUETOOTH, "Bluetooth"
    if "hdmi" in probe or "displayport" in probe:
        return DISPLAY, "HDMI / DisplayPort"
    if props.get("device.bus") == "usb":
        return USB, "USB"
    if form in ("headphone", "headset", "hands-free") or "headphone" in probe or "headset" in probe:
        return HEADPHONES, "Headphones" if not is_source else "Headset"
    if form == "internal" or props.get("device.bus") == "pci":
        return (MIC if is_source else LAPTOP), "Built-in"
    return (MIC if is_source else SPEAKER), ports.get(port, "")


class Slider(Gtk.Box):
    def __init__(self, panel, kind):
        super().__init__(spacing=10, css_classes=["volume"])
        self.panel = panel
        self.kind = kind
        self.target = None
        self.muted = False
        self.touched = 0.0
        self.dirty = False
        self.timer = 0

        self.mute = Gtk.Button(css_classes=["mute"], valign=Gtk.Align.CENTER)
        self.glyph = Gtk.Label(css_classes=["icon", "glyph"], width_chars=2)
        self.mute.set_child(self.glyph)
        self.mute.connect("clicked", self.on_mute)
        self.scale = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, hexpand=True, draw_value=False,
                               valign=Gtk.Align.CENTER)
        self.scale.set_range(0, MAX)
        self.scale.add_mark(100, Gtk.PositionType.BOTTOM, None)
        self.scale.connect("change-value", self.on_change)
        self.label = Gtk.Label(xalign=1, width_chars=5, css_classes=["percent"])
        for w in (self.mute, self.scale, self.label):
            self.append(w)

    def set_state(self, target, volume, muted, live=False):
        self.target = target
        self.muted = muted
        glyph = KINDS[self.kind]
        self.glyph.set_label(glyph["off"] if muted else glyph["on"])
        (self.mute.add_css_class if live and not muted else self.mute.remove_css_class)("live")
        (self.add_css_class if muted else self.remove_css_class)("muted")
        # Left alone while the user is on it, so a refresh never fights the drag
        if self.dirty or time.monotonic() - self.touched < SETTLE:
            return
        self.scale.set_value(volume)
        self.label.set_label(f"{volume}%")

    def on_change(self, _scale, _scroll, value):
        value = max(0, min(MAX, round(value)))
        self.touched = time.monotonic()
        self.label.set_label(f"{value}%")
        self.value = value
        self.dirty = True
        if not self.timer:
            self.flush()
        return False

    def flush(self):
        if self.dirty and self.target is not None:
            self.dirty = False
            run_async(["pactl", KINDS[self.kind]["set"], str(self.target), f"{self.value}%"],
                      lambda *_: None)
            self.timer = GLib.timeout_add(SEND_EVERY, self.flush)
        else:
            self.timer = 0
        return False

    def on_mute(self, *_):
        if self.target is None:
            return
        self.muted = not self.muted
        glyph = KINDS[self.kind]
        self.glyph.set_label(glyph["off"] if self.muted else glyph["on"])
        run_async(["pactl", glyph["mute"], str(self.target), "toggle"], lambda *_: None)


class DeviceRow(Gtk.Button):
    def __init__(self, panel, kind, item, active):
        super().__init__(css_classes=["row-button", "device"])
        self.add_css_class("current" if active else "other")
        glyph, detail = classify(item, kind == "source")
        line = Gtk.Box(spacing=12)
        line.append(Gtk.Label(label=glyph, css_classes=["icon", "kind"], width_chars=2))
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER, hexpand=True)
        text.append(Gtk.Label(label=item["description"], xalign=0, ellipsize=3, css_classes=["name"]))
        if detail:
            text.append(Gtk.Label(label=detail, xalign=0, ellipsize=3, css_classes=["subtitle"]))
        line.append(text)
        if active:
            line.append(Gtk.Label(label=CHECK, css_classes=["icon", "check"]))
        self.set_child(line)
        self.connect("clicked", lambda *_: panel.choose(kind, item["name"]))


class AppRow(Gtk.Box):
    def __init__(self, panel):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, css_classes=["app"])
        line = Gtk.Box(spacing=10)
        self.glyph = Gtk.Label(css_classes=["icon", "dim"], width_chars=2)
        self.name = Gtk.Label(xalign=0, ellipsize=3, hexpand=True, css_classes=["name"])
        line.append(self.glyph)
        line.append(self.name)
        self.append(line)
        self.slider = Slider(panel, "sink-input")
        self.append(self.slider)


class AudioPanel(Popover):
    TITLE = "Sound"

    def __init__(self, app, name):
        super().__init__(app, name)
        self.subscription = None
        self.debounce = 0
        self.pending = 0
        self.data = {}
        self.apps = {}
        self.signatures = {}

        self.sections = {}
        for kind in ("sink", "source"):
            label = Gtk.Label(label=KINDS[kind]["title"], xalign=0, css_classes=["section"])
            slider = Slider(self, kind)
            devices = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["list"])
            for w in (label, slider, devices):
                self.body.append(w)
            self.sections[kind] = (slider, devices)
        self.apps_label = Gtk.Label(label="Apps", xalign=0, css_classes=["section"], visible=False)
        self.apps_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, visible=False)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True,
                                    max_content_height=200, child=self.apps_box)
        self.body.append(self.apps_label)
        self.body.append(scroll)
        self.apps_scroll = scroll
        scroll.set_visible(False)
        self.add_settings_footer("Sound settings", ["pavucontrol"])

    def refresh(self):
        self.subscribe()
        self.reload()

    def on_hide(self):
        if self.subscription:
            proc, _stream = self.subscription
            self.subscription = None
            proc.force_exit()
        if self.debounce:
            GLib.source_remove(self.debounce)
            self.debounce = 0

    def subscribe(self):
        if self.subscription:
            return
        try:
            # Dies with the panel even if the panel is killed, since nothing else would stop it
            proc = Gio.Subprocess.new(["setpriv", "--pdeathsig", "TERM", "pactl", "subscribe"],
                                      Gio.SubprocessFlags.STDOUT_PIPE)
        except GLib.Error:
            return
        stream = Gio.DataInputStream.new(proc.get_stdout_pipe())
        self.subscription = (proc, stream)
        self.read_event(proc, stream)

    def read_event(self, proc, stream):
        def got(stream, result):
            try:
                line, _length = stream.read_line_finish_utf8(result)
            except GLib.Error:
                line = None
            if line is None or not self.subscription or self.subscription[0] is not proc:
                return
            if any(f" on {k}" in line for k in ("sink", "source", "server")):
                self.schedule_reload()
            self.read_event(proc, stream)

        stream.read_line_async(GLib.PRIORITY_DEFAULT, None, got)

    def schedule_reload(self):
        if not self.debounce:
            self.debounce = GLib.timeout_add(100, self.on_debounce)

    def on_debounce(self):
        self.debounce = 0
        self.reload()
        return False

    def reload(self):
        queries = {
            "sinks": ["pactl", "-f", "json", "list", "sinks"],
            "sources": ["pactl", "-f", "json", "list", "sources"],
            "inputs": ["pactl", "-f", "json", "list", "sink-inputs"],
            "default_sink": ["pactl", "get-default-sink"],
            "default_source": ["pactl", "get-default-source"],
        }
        self.pending += 1
        generation = self.pending
        results = {}

        def collect(key, ok, out, _err):
            if generation != self.pending:
                return
            results[key] = out if ok else None
            if len(results) == len(queries):
                self.render(results)

        for key, argv in queries.items():
            run_async(argv, lambda ok, out, err, k=key: collect(k, ok, out, err))

    def render(self, results):
        if any(v is None for v in results.values()):
            return
        try:
            sinks = json.loads(results["sinks"])
            sources = [s for s in json.loads(results["sources"]) if not s["name"].endswith(".monitor")]
            inputs = json.loads(results["inputs"])
        except ValueError:
            return
        self.data = {"sink": sinks, "source": sources, "inputs": inputs}
        defaults = {"sink": results["default_sink"].strip(), "source": results["default_source"].strip()}
        for kind, items in (("sink", sinks), ("source", sources)):
            self.render_devices(kind, items, defaults[kind])
        self.render_apps(inputs)

    def render_devices(self, kind, items, default):
        slider, devices = self.sections[kind]
        current = next((i for i in items if i["name"] == default), None)
        if current:
            slider.set_state(current["name"], percent(current), current["mute"],
                             live=kind == "source")
        slider.set_sensitive(current is not None)
        signature = [(i["name"], i["description"], i.get("active_port"), i["name"] == default) for i in items]
        if self.signatures.get(kind) == signature:
            return
        self.signatures[kind] = signature
        clear(devices)
        for item in items:
            devices.append(DeviceRow(self, kind, item, item["name"] == default))

    def render_apps(self, inputs):
        seen = set()
        for item in inputs:
            index = item["index"]
            seen.add(index)
            row = self.apps.get(index)
            if not row:
                row = self.apps[index] = AppRow(self)
                self.apps_box.append(row)
            props = item.get("properties", {})
            row.name.set_label(props.get("application.name") or props.get("media.name") or "Unknown")
            row.glyph.set_label(VIDEO if props.get("media.role") == "video" else MUSIC)
            row.slider.set_state(index, percent(item), item["mute"])
        for index in list(self.apps):
            if index not in seen:
                self.apps_box.remove(self.apps.pop(index))
        shown = bool(self.apps)
        self.apps_label.set_visible(shown)
        self.apps_scroll.set_visible(shown)
        self.apps_box.set_visible(shown)

    def choose(self, kind, name):
        key = "sink" if kind == "sink" else "source"
        items = self.data.get(key, [])
        self.signatures.pop(kind, None)
        self.render_devices(kind, items, name)
        run_async(["pactl", KINDS[kind]["default"], name], lambda *_: None)
        if kind == "sink":
            for stream in self.data.get("inputs", []):
                run_async(["pactl", "move-sink-input", str(stream["index"]), name], lambda *_: None)
