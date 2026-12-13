-- Laptop profile (auto-loaded when a system battery is present)
hl.env("QT_AUTO_SCREEN_SCALE_FACTOR", "0")
hl.env("QT_SCALE_FACTOR", "1")
hl.env("XCURSOR_SIZE", "24")

hl.config({
    cursor = {
        no_hardware_cursors = false,
    },
})

hl.on("hyprland.start", function()
    hl.exec_cmd("hypridle -c ~/.config/hypr/hypridle-laptop.conf")
    hl.exec_cmd("~/.config/hypr/hyprland/scripts/battery-profile.fish watch")
end)
