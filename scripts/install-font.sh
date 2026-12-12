#!/usr/bin/env bash
set -euo pipefail

# Nerd Fonts official release artifact. Pinned to keep downloads reproducible.
version=v3.5.1
sha256=04d5e8f903693f9dd13e16f867e994834e681eb3c72c0d337a770dcda09010cf
url="https://github.com/ryanoasis/nerd-fonts/releases/download/$version/JetBrainsMono.tar.xz"
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
font_dir="${XDG_DATA_HOME:-$HOME/.local/share}/fonts/retro-terminal/JetBrainsMono"
files=(
    JetBrainsMonoNerdFontMono-Regular.ttf
    JetBrainsMonoNerdFontMono-Bold.ttf
    JetBrainsMonoNerdFontMono-Italic.ttf
    JetBrainsMonoNerdFontMono-BoldItalic.ttf
)

for tool in curl sha256sum tar fc-cache fc-match cmp grep install; do
    command -v "$tool" >/dev/null || { printf 'Falta herramienta: %s\n' "$tool" >&2; exit 1; }
done

if [[ -d $font_dir ]]; then
    complete=1
    for file in "${files[@]}"; do [[ -s $font_dir/$file ]] || complete=0; done
    if (( complete )); then
        (cd "$font_dir" && sha256sum --check "$root/scripts/font-checksums.sha256" >/dev/null) || { printf 'La fuente instalada difiere del artefacto oficial\n' >&2; exit 1; }
        if fc-match -f '%{family}' 'JetBrainsMono Nerd Font Mono' | grep -Fi 'JetBrainsMono Nerd Font Mono' > /dev/null; then
            printf 'Fuente ya instalada: %s\n' "$font_dir"
            exit 0
        fi
    fi
fi

tmpdir=$(mktemp -d -t retro-font.XXXXXXXX)
trap 'rm -r -- "$tmpdir"' EXIT
curl --fail --location --silent --show-error --output "$tmpdir/JetBrainsMono.tar.xz" "$url"
printf '%s  %s\n' "$sha256" "$tmpdir/JetBrainsMono.tar.xz" | sha256sum --check
mkdir -p -- "$tmpdir/extract" "$font_dir"
tar -xJf "$tmpdir/JetBrainsMono.tar.xz" -C "$tmpdir/extract" -- "${files[@]}"
for file in "${files[@]}"; do
    if [[ -e $font_dir/$file ]]; then
        cmp -s -- "$tmpdir/extract/$file" "$font_dir/$file" || { printf 'Fuente existente diferente: %s\n' "$font_dir/$file" >&2; exit 1; }
    else
        install -m 644 -- "$tmpdir/extract/$file" "$font_dir/$file"
    fi
done
fc-cache -f "$font_dir"
family=$(fc-match -f '%{family}' 'JetBrainsMono Nerd Font Mono')
[[ $family == *'JetBrainsMono Nerd Font Mono'* ]] || { printf 'Fontconfig no encuentra la fuente: %s\n' "$family" >&2; exit 1; }
printf 'Fuente instalada: %s (%s)\n' "$font_dir" "$family"
