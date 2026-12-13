local home = os.getenv("HOME")
local runtime = os.getenv("XDG_RUNTIME_DIR")

hl.env("ELECTRON_OZONE_PLATFORM_HINT", "auto")

hl.env("XDG_DATA_DIRS", home .. "/.local/share/flatpak/exports/share:/var/lib/flatpak/exports/share:/usr/local/share:/usr/share")

hl.env("QT_QPA_PLATFORM", "wayland")
hl.env("QT_QPA_PLATFORMTHEME", "kde")
hl.env("XDG_MENU_PREFIX", "plasma-")

if runtime and runtime ~= "" then
    hl.env("CLIPHIST_DB_PATH", runtime .. "/cliphist.db")
end
hl.env("CLIPHIST_MAX_ITEMS", "100")

hl.env("TERMINAL", "ghostty")
