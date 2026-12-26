# Desktop themes

The desktop palette (shared by **waybar**, **swaync**, **wofi**, **ghostty** and **hyprlock**) lives
per-machine in `[data.theme]` of the local `~/.config/chezmoi/chezmoi.toml`, so each
laptop can run a different theme. On a Hyprland machine `chezmoi init` seeds the
default (Gruvbox dark) block; edit it there to reskin.

## Switching a machine's theme

1. Open the local chezmoi config: `chezmoi edit-config` (or edit
   `~/.config/chezmoi/chezmoi.toml` directly).
2. Replace the `[data.theme]` table with one of the blocks below.
3. Apply: `chezmoi apply`.

The blocks are complete — paste over the whole `[data.theme]` table. Hex strings are
6-digit (no `#`, no alpha); `*_rgb` strings are comma triples for use inside `rgba()`.
Alpha is applied per-surface at the call site in the templates.

### Token reference

| Token             | Used for                                                                   |
| ----------------- | -------------------------------------------------------------------------- |
| `background`      | The desktop layer: bar islands, ghostty, lock-screen field, login screen   |
| `surface`         | Login screen's theme.conf only; pop-overs use a shade derived from `background` |
| `surface_hover`   | Input fields in the polkit prompt                                          |
| `accent`          | "Where you are": active workspace, launcher selection — one per surface |
| `accent_strong`   | hyprtoolkit's secondary accent (polkit prompt)                             |
| `text`            | Text, plus the low-alpha fills that make buttons, fields and hover states  |
| `error`           | Power key hover, critical notifications, live mic, failed unlock           |
| `success`         | Power-saver power mode                                                     |
| `info`            | Switched-on toggles (idle inhibitor, focus mode, performance mode)         |

The styling follows the bar: opaque surfaces, a faint white 1px hairline (10%, 6% on unfocused windows) on containers, and
no shadows or ledges. Buttons never have borders. Anything that pops over the desktop (launcher, notifications,
tooltips, menus, prompts) sits one shade lighter: `.chezmoitemplates/popover` mixes
`background` 8% toward white, so it follows whatever background a theme sets. That shade
is what separates a pop-over, so pop-overs have no hairline; only warnings get an edge. Controls are fill-only, the text colour at 7% (13% on hover), and
standalone ones are pills, as is the highlighted row in a menu or the launcher. On the bar, related
controls share a capsule rather than each having a box: one rounded island per group, with no
separators and no fill at rest, only on hover or when switched on (workspaces keep theirs, being
tabs). With nothing at rest, padding is the visible gap, so the space between items and at a
capsule's ends is the same 12px. The launcher's search field is a pill too. Inner corners nest: an inner radius is the outer radius minus the inset. Fields stay
neutral when focused, so the accent is only ever "where you are". Spacing sits on a 4px grid.

### Liquid glass

With `liquid_glass = true` in `[data]`, the bar's capsules, menus and tooltips sit at 50% opacity
over a stronger Hyprland blur. The launcher, notifications and prompts sit at 70%, because they
open over windows, where a bright page would wash out their text. All get a light rim on the top
edge, half as much on the sides and a faint line below. On glass, pop-overs drop their lighter
shade and use `background` like the bar: the rim and blur already set them apart.
Window borders get the same lighting: a gradient from brighter at the top to fainter below.
Notifications (swaync) get the same glass and rim.
The password prompts (GPG PIN, keyring unlock, polkit) get the same glass, without the red border
they used to have.
The rules live in each app's `glass-on.css` (polkit: `hypr/hyprtoolkit-glass-on.conf`); `~/.config/hypr/glass.sh` points
`glass.css` at it, or at the empty `glass-off` file while the power profile is
power-saver, and turns blur off to match. Glass changes only materials, never layout, so
power-saver keeps the same shapes.

Each token has a matching `*_rgb` triple for the same colour.

---

## Work

systemGray surfaces over a deep-teal background, with a teal brand accent and
system status colours.

```toml
[data.theme]
    background         = "001a22"
    background_rgb     = "0, 26, 34"
    surface            = "2c2c2e"
    surface_rgb        = "44, 44, 46"
    surface_hover      = "3a3a3c"
    surface_hover_rgb  = "58, 58, 60"
    accent             = "007681"
    accent_rgb         = "0, 118, 129"
    accent_strong      = "8e8e93"
    accent_strong_rgb  = "142, 142, 147"
    text               = "ffffff"
    text_rgb           = "255, 255, 255"
    error              = "ff453a"
    error_rgb          = "255, 69, 58"
    success            = "30d158"
    success_rgb        = "48, 209, 88"
    info               = "0a84ff"
    info_rgb           = "10, 132, 255"
```

## Light

Light grey surfaces, teal brand accent.

```toml
[data.theme]
    background         = "f2f2f7"
    background_rgb     = "242, 242, 247"
    surface            = "e5e5ea"
    surface_rgb        = "229, 229, 234"
    surface_hover      = "d1d1d6"
    surface_hover_rgb  = "209, 209, 214"
    accent             = "007681"
    accent_rgb         = "0, 118, 129"
    accent_strong      = "c7c7cc"
    accent_strong_rgb  = "199, 199, 204"
    text               = "3a3a3c"
    text_rgb           = "58, 58, 60"
    error              = "ff3b30"
    error_rgb          = "255, 59, 48"
    success            = "34c759"
    success_rgb        = "52, 199, 89"
    info               = "007aff"
    info_rgb           = "0, 122, 255"
```

## Nord

Polar-night surfaces, frost accent, aurora status colours.

```toml
[data.theme]
    background         = "2e3440"
    background_rgb     = "46, 52, 64"
    surface            = "3b4252"
    surface_rgb        = "59, 66, 82"
    surface_hover      = "434c5e"
    surface_hover_rgb  = "67, 76, 94"
    accent             = "88c0d0"
    accent_rgb         = "136, 192, 208"
    accent_strong      = "4c566a"
    accent_strong_rgb  = "76, 86, 106"
    text               = "eceff4"
    text_rgb           = "236, 239, 244"
    error              = "bf616a"
    error_rgb          = "191, 97, 106"
    success            = "a3be8c"
    success_rgb        = "163, 190, 140"
    info               = "81a1c1"
    info_rgb           = "129, 161, 193"
```

## Gruvbox dark (default)

Warm dark surfaces, bright-orange accent. This is the palette `chezmoi init` seeds.

```toml
[data.theme]
    background         = "282828"
    background_rgb     = "40, 40, 40"
    surface            = "3c3836"
    surface_rgb        = "60, 56, 54"
    surface_hover      = "504945"
    surface_hover_rgb  = "80, 73, 69"
    accent             = "fe8019"
    accent_rgb         = "254, 128, 25"
    accent_strong      = "665c54"
    accent_strong_rgb  = "102, 92, 84"
    text               = "ebdbb2"
    text_rgb           = "235, 219, 178"
    error              = "fb4934"
    error_rgb          = "251, 73, 52"
    success            = "b8bb26"
    success_rgb        = "184, 187, 38"
    info               = "83a598"
    info_rgb           = "131, 165, 152"
```

## Blue (cool summer)

Shaded-pool background, clear sky accent, pale-ice info, cool-mint success,
warm-rose error pops against the cool palette.

```toml
[data.theme]
    background         = "1a2838"
    background_rgb     = "26, 40, 56"
    surface            = "273a52"
    surface_rgb        = "39, 58, 82"
    surface_hover      = "34496a"
    surface_hover_rgb  = "52, 73, 106"
    accent             = "7fb4d9"
    accent_rgb         = "127, 180, 217"
    accent_strong      = "3a5273"
    accent_strong_rgb  = "58, 82, 115"
    text               = "dde5ed"
    text_rgb           = "221, 229, 237"
    error              = "d97878"
    error_rgb          = "217, 120, 120"
    success            = "7fc9a4"
    success_rgb        = "127, 201, 164"
    info               = "9fcfe8"
    info_rgb           = "159, 207, 232"
```

## Windows XP

Luna blue — deep-blue taskbar surfaces, bright Luna-blue accent, start-button
green for "ok"/charging, and white text.

```toml
[data.theme]
    background         = "2257d8"
    background_rgb     = "34, 87, 216"
    surface            = "3a6ea5"
    surface_rgb        = "58, 110, 165"
    surface_hover      = "4f86c6"
    surface_hover_rgb  = "79, 134, 198"
    accent             = "3ca017"
    accent_rgb         = "60, 160, 23"
    accent_strong      = "1941a5"
    accent_strong_rgb  = "25, 65, 165"
    text               = "ffffff"
    text_rgb           = "255, 255, 255"
    error              = "cc2936"
    error_rgb          = "204, 41, 54"
    success            = "5cb85c"
    success_rgb        = "92, 184, 92"
    info               = "4f86c6"
    info_rgb           = "79, 134, 198"
```

## Autumn

Late-September woodland: wet-bark background, field-maple gold accent, leaf-litter
notifications, parchment text, hawthorn-berry error, moss success, overcast-sky info.

```toml
[data.theme]
    background         = "1f1a16"
    background_rgb     = "31, 26, 22"
    surface            = "2d2520"
    surface_rgb        = "45, 37, 32"
    surface_hover      = "3b302a"
    surface_hover_rgb  = "59, 48, 42"
    accent             = "d9a14a"
    accent_rgb         = "217, 161, 74"
    accent_strong      = "4a3b30"
    accent_strong_rgb  = "74, 59, 48"
    text               = "eadfcb"
    text_rgb           = "234, 223, 203"
    error              = "c8553d"
    error_rgb          = "200, 85, 61"
    success            = "97a05c"
    success_rgb        = "151, 160, 92"
    info               = "8fa3b3"
    info_rgb           = "143, 163, 179"
```
