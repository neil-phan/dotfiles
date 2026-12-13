local function require_local(name)
    if package.searchpath(name, package.path) then
        require(name)
    end
end

local function read_trimmed(path)
    local f = io.open(path, "r")
    if not f then
        return nil
    end
    local val = f:read("*l")
    f:close()
    return val and val:match("^%s*(.-)%s*$") or nil
end

local function detect_profile()
    -- Check standard Linux laptop battery sysfs paths (ignoring peripheral batteries)
    for _, name in ipairs({ "BAT0", "BAT1", "BATT", "macsmc-battery" }) do
        local base = "/sys/class/power_supply/" .. name
        if read_trimmed(base .. "/type") == "Battery" and read_trimmed(base .. "/scope") ~= "Device" then
            return "laptop"
        end
    end
    return "desktop"
end

hl.env("qsConfig", "floatg")

require("hyprland.env")
require("hyprland.execs")
require("hyprland.general")
require("hyprland.rules")
require("hyprland.colors")
require("hyprland.keybinds")

require("hyprland.profiles." .. detect_profile())
require_local("hyprland.scale")
require_local("hyprland.gpu")
require_local("hyprland.monitors")
require_local("hyprland.workspaces")

local function enter_global_submap()
    hl.dispatch(hl.dsp.submap("global"))
end

hl.on("hyprland.start", function()
    enter_global_submap()
    hl.dispatch(hl.dsp.focus({ workspace = 1 }))
end)

hl.on("config.reloaded", enter_global_submap)
