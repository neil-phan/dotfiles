#!/usr/bin/env python3
import argparse
import json
import os
import re
from typing import Dict, List, Optional

TITLE_REGEX = r"(?:--)?#+!"
MOD_SEPARATORS = ["+", " "]
COMMENT_BIND_PATTERN = "#/#"
LUA_COMMENT_BIND_REGEX = re.compile(r"^\s*--\s*#/#\s*(.+)$")
LUA_BIND_REGEX = re.compile(r'^\s*bind\(\s*"([^"]+)"\s*,\s*(.+)\)\s*$')
LUA_DESC_REGEX = re.compile(r'description\s*=\s*"([^"]+)"')

parser = argparse.ArgumentParser(description="Hyprland keybind reader")
parser.add_argument(
    "--path",
    type=str,
    default="$HOME/.config/hypr/hyprland/keybinds.lua",
    help="path to keybind config file (.lua or .conf)",
)
args = parser.parse_args()
content_lines: List[str] = []
reading_line = 0


class KeyBinding(dict):
    def __init__(self, mods, key, dispatcher, params, comment) -> None:
        self["mods"] = mods
        self["key"] = key
        self["dispatcher"] = dispatcher
        self["params"] = params
        self["comment"] = comment


class Section(dict):
    def __init__(self, children, keybinds, name) -> None:
        self["children"] = children
        self["keybinds"] = keybinds
        self["name"] = name


def read_content(path: str) -> str:
    expanded = os.path.expanduser(os.path.expandvars(path))
    if not os.access(expanded, os.R_OK):
        return "error"
    with open(expanded, "r") as file:
        return file.read()


def autogenerate_comment(dispatcher: str, params: str = "") -> str:
    match dispatcher:
        case "resizewindow":
            return "Resize window"
        case "movewindow":
            if params == "":
                return "Move window"
            return "Window: move in {} direction".format(
                {"l": "left", "r": "right", "u": "up", "d": "down"}.get(params, "null")
            )
        case "pin":
            return "Window: pin (show on all workspaces)"
        case "splitratio":
            return f"Window split ratio {params}"
        case "togglefloating":
            return "Float/unfloat window"
        case "resizeactive":
            return f"Resize window by {params}"
        case "killactive":
            return "Close window"
        case "fullscreen":
            return "Toggle {}".format(
                {
                    "0": "fullscreen",
                    "1": "maximization",
                    "2": "fullscreen on Hyprland's side",
                }.get(params, "null")
            )
        case "workspace":
            if params == "+1":
                return "Workspace: focus right"
            if params == "-1":
                return "Workspace: focus left"
            return f"Focus workspace {params}"
        case "movefocus":
            return "Window: move focus {}".format(
                {"l": "left", "r": "right", "u": "up", "d": "down"}.get(params, "null")
            )
        case "togglespecialworkspace":
            return "Workspace: toggle special"
        case "exec":
            return f"Execute: {params}"
        case _:
            return ""


def parse_conf_keybind(line: str) -> Optional[KeyBinding]:
    if "=" not in line:
        return None
    _, keys = line.split("=", 1)
    keys, *comment = keys.split("#", 1)
    parts = list(map(str.strip, keys.split(",", 4)))
    if len(parts) < 3:
        return None
    mods_str, key, dispatcher, *params = parts
    params_str = "".join(map(str.strip, params))

    comment_list = list(map(str.strip, comment))
    if comment_list:
        comment_str = comment_list[0]
        if comment_str.startswith("[hidden]"):
            return None
    else:
        comment_str = autogenerate_comment(dispatcher, params_str)

    mods: List[str] = []
    if mods_str:
        modstring = mods_str + MOD_SEPARATORS[0]
        p = 0
        for index, char in enumerate(modstring):
            if char in MOD_SEPARATORS:
                if index - p > 1:
                    mods.append(modstring[p:index])
                p = index + 1
    return KeyBinding(mods, key, dispatcher, params_str, comment_str)


def normalize_mod(mod: str) -> str:
    return {
        "SUPER": "Super",
        "CTRL": "Ctrl",
        "SHIFT": "Shift",
        "ALT": "Alt",
    }.get(mod.upper(), mod)


def infer_lua_comment(action: str) -> Optional[tuple[str, str, str]]:
    if "searchToggleReleaseInterrupt" in action or "TEST_ALIVE" in action:
        return None
    if "hl.dsp.window.close" in action:
        return ("killactive", "", "Close window")
    if "hl.dsp.window.float" in action:
        return ("togglefloating", "", "Float/unfloat window")
    if "hl.dsp.window.pin" in action:
        return ("pin", "", "Window: pin (show on all workspaces)")
    if "hl.dsp.window.fullscreen(" in action:
        if "maximized" in action:
            return ("fullscreen", "1", "Toggle maximization")
        return ("fullscreen", "0", "Toggle fullscreen")
    if "hl.dsp.window.fullscreen_state" in action:
        return ("fullscreen", "2", "Toggle fullscreen on client side")
    if "hl.dsp.workspace.toggle_special" in action:
        return ("togglespecialworkspace", "special", "Workspace: toggle special")
    if "hl.dsp.window.drag" in action:
        return ("movewindow", "", "Move window")
    if "hl.dsp.window.resize(" in action and "x =" not in action:
        return ("resizewindow", "", "Resize window")
    if "quickshell:overviewWorkspacesToggle" in action:
        return ("global", "quickshell:overviewWorkspacesToggle", "Toggle workspace overview")
    if "quickshell:regionScreenshot" in action:
        return ("global", "quickshell:regionScreenshot", "Screen snip")
    if "quickshell:regionOcr" in action:
        return ("global", "quickshell:regionOcr", "Screen OCR")
    if "quickshell:regionRecord" in action:
        return ("global", "quickshell:regionRecord", "Record region")
    if "quickshell:overlayToggle" in action:
        return ("global", "quickshell:overlayToggle", "Toggle overlay")
    if "zoomIn" in action:
        return ("exec", "zoomIn", "Zoom in")
    if "zoomOut" in action:
        return ("exec", "zoomOut", "Zoom out")
    if "playerctl play-pause" in action:
        return ("exec", "playerctl play-pause", "Play/pause media")
    if "playerctl next" in action:
        return ("exec", "playerctl next", "Next track")
    if "playerctl previous" in action:
        return ("exec", "playerctl previous", "Previous track")
    if "grim - | wl-copy" in action:
        return ("exec", "grim", "Fullscreen screenshot >> clipboard")
    return None


def parse_lua_keybind(line: str) -> Optional[KeyBinding]:
    m = LUA_BIND_REGEX.match(line)
    if not m:
        return None
    combo, rest = m.group(1), m.group(2)
    if "catchall" in combo or "code:" in combo:
        return None

    tokens = [t.strip() for t in combo.split("+") if t.strip()]
    if not tokens:
        return None
    mods = [normalize_mod(t) for t in tokens[:-1]]
    key = tokens[-1]

    desc_match = LUA_DESC_REGEX.search(rest)
    if desc_match:
        return KeyBinding(mods, key, "lua", "", desc_match.group(1))

    inferred = infer_lua_comment(rest)
    if not inferred:
        return None
    dispatcher, params, comment = inferred
    return KeyBinding(mods, key, dispatcher, params, comment)


def get_binds_recursive(current_content, scope: int, is_lua: bool):
    global content_lines, reading_line
    while reading_line < len(content_lines):
        raw_line = content_lines[reading_line]
        stripped = raw_line.lstrip()

        if is_lua and stripped.startswith("--!"):
            if 1 <= scope:
                reading_line -= 1
                return current_content
            reading_line += 1
            current_content["children"].append(get_binds_recursive(Section([], [], ""), 1, is_lua))
            reading_line += 1
            continue

        heading_match = re.match(TITLE_REGEX, stripped)
        if heading_match:
            prefix = heading_match.group(0).lstrip("-")
            heading_scope = prefix.find("!") + (1 if is_lua else 0)
            if heading_scope <= scope:
                reading_line -= 1
                return current_content
            section_name = stripped[heading_match.end():].strip()
            reading_line += 1
            current_content["children"].append(
                get_binds_recursive(Section([], [], section_name), heading_scope, is_lua)
            )
            reading_line += 1
            continue

        if is_lua:
            comment_bind = LUA_COMMENT_BIND_REGEX.match(raw_line)
            if comment_bind:
                kb = parse_conf_keybind(comment_bind.group(1))
                if kb is not None:
                    current_content["keybinds"].append(kb)
            elif stripped.startswith("bind("):
                kb = parse_lua_keybind(raw_line)
                if kb is not None:
                    current_content["keybinds"].append(kb)
        else:
            if raw_line.startswith(COMMENT_BIND_PATTERN):
                kb = parse_conf_keybind(raw_line[len(COMMENT_BIND_PATTERN):])
                if kb is not None:
                    current_content["keybinds"].append(kb)
            elif stripped.startswith("bind"):
                kb = parse_conf_keybind(raw_line)
                if kb is not None:
                    current_content["keybinds"].append(kb)

        reading_line += 1

    return current_content


def parse_keys(path: str):
    global content_lines, reading_line
    reading_line = 0
    raw = read_content(path)
    if raw == "error":
        return "error"
    content_lines = raw.splitlines()
    return get_binds_recursive(Section([], [], ""), 0, path.endswith(".lua"))


if __name__ == "__main__":
    print(json.dumps(parse_keys(args.path)))
