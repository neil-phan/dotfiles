#!/usr/bin/env fish

function has_system_battery
    for d in /sys/class/power_supply/*
        test -f "$d/type"; or continue
        test (cat "$d/type") = "Battery"; or continue
        # Ignore peripheral batteries (e.g., wireless mice with scope=Device)
        if test -f "$d/scope"; and test (cat "$d/scope") = "Device"
            continue
        end
        return 0
    end
    return 1
end

function is_on_ac
    if not has_system_battery
        return 0
    end
    for d in /sys/class/power_supply/*
        set -l name (basename $d)
        if string match -qr '^(AC|ADP)' $name
            set -l f $d/online
            if test -f $f; and test (cat $f) = "1"
                return 0
            end
        end
    end
    return 1
end

function apply_battery
    hyprctl eval 'hl.config({ decoration = { blur = { passes = 1, size = 8 }, shadow = { enabled = false }, dim_inactive = false } })' >/dev/null
end

function apply_ac
    hyprctl eval 'hl.config({ decoration = { blur = { passes = 3, size = 15 }, shadow = { enabled = true }, dim_inactive = true } })' >/dev/null
end

set -g last_profile ""

function apply
    set -l target battery
    if is_on_ac
        set target ac
    end
    if test "$target" = "$last_profile"
        return
    end
    set last_profile $target
    if test "$target" = ac
        apply_ac
    else
        apply_battery
    end
end

set -l mode $argv[1]
test -z "$mode"; and set mode apply

switch $mode
    case apply
        apply
    case watch
        apply
        if not has_system_battery
            exit 0
        end
        udevadm monitor --subsystem-match=power_supply --udev 2>/dev/null | while read -l line
            string match -q '*change*' -- "$line"; or continue
            sleep 0.3
            apply
        end
    case '*'
        echo "Usage: "(status filename)" {apply|watch}" >&2
        exit 1
end
