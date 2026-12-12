# BrightnessIcons

Custom icon font for the Waybar `backlight` module.

Nine sun glyphs at **U+100001 – U+100009** (Plane 16 Private Use Area). The
disc inside the sun fills clockwise from the top in 1/8 steps:

| Codepoint | Icon level | Brightness |
| --------- | ---------- | ---------- |
| U+100001  | 0/8        | 0 %        |
| U+100002  | 1/8        | 12.5 %     |
| …         | …          | …          |
| U+100009  | 8/8        | 100 %      |

![preview](preview.png)

`style.css` already lists `BrightnessIcons` in `font-family` and
`config.jsonc` already uses these codepoints, so nothing else needs changing.

## Install

```sh
mkdir -p ~/.local/share/fonts
cp BrightnessIcons.ttf ~/.local/share/fonts/
fc-cache -f
```

Then restart Waybar (reloading might not refresh the font cache).

## Rebuild / customise

The font is generated from `make_brightness_icons.py`. It needs
[fontTools](https://github.com/fonttools/fonttools):

```sh
python3 -m venv /tmp/fontenv
/tmp/fontenv/bin/pip install fonttools
/tmp/fontenv/bin/python make_brightness_icons.py
```

Geometry (ring size, ray length/thickness, fill steps, codepoints) is set by
the constants at the top of the script.
