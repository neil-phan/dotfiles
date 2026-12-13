-- Desktop profile (auto-loaded when no system battery is present)
hl.env("QT_AUTO_SCREEN_SCALE_FACTOR", "0")
hl.env("QT_SCALE_FACTOR", "1.5")
hl.env("XCURSOR_SIZE", "36")

hl.config({
    misc = {
        vrr = 2,
    },
    render = {
        direct_scanout = 1,
    },
})

hl.on("hyprland.start", function()
    hl.exec_cmd("hypridle")
end)
