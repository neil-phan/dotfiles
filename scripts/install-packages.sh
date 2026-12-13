#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

detect_profile() {
    for d in /sys/class/power_supply/*; do
        [[ -f "${d}/type" && "$(cat "${d}/type")" == "Battery" ]] || continue
        [[ -f "${d}/scope" && "$(cat "${d}/scope")" == "Device" ]] && continue
        echo "laptop"
        return
    done
    echo "desktop"
}

read_section() {
    local file="$1" target="$2"
    awk -v target="${target}" '
      BEGIN { section = "repo" }
      /^#/ {
        if ($0 ~ /AUR packages/) section = "aur"
        else if ($0 ~ /Repo packages/) section = "repo"
        next
      }
      NF && section == target { print $1 }
    ' "${file}"
}

profile="${1:-$(detect_profile)}"
case "${profile}" in
    desktop|laptop) ;;
    *)
        echo "Usage: $0 [desktop|laptop]" >&2
        exit 1
        ;;
esac

echo "Installing packages for profile: ${profile}"
repo_pkgs=()
aur_pkgs=()
for f in "${root}/packages/base.txt" "${root}/packages/${profile}.txt"; do
    [[ -f "${f}" ]] || continue
    mapfile -t r < <(read_section "${f}" repo)
    mapfile -t a < <(read_section "${f}" aur)
    repo_pkgs+=("${r[@]}")
    aur_pkgs+=("${a[@]}")
done

if command -v pacman >/dev/null; then
    ((${#repo_pkgs[@]})) && sudo pacman -S --needed "${repo_pkgs[@]}"
else
    echo "pacman not found"
fi

aur_helper=""
if command -v yay >/dev/null; then
    aur_helper="yay"
elif command -v paru >/dev/null; then
    aur_helper="paru"
fi

if [[ -n "${aur_helper}" ]]; then
    ((${#aur_pkgs[@]})) && "${aur_helper}" -S --needed "${aur_pkgs[@]}"
elif ((${#aur_pkgs[@]})); then
    echo "No AUR helper found (yay/paru)"
fi
