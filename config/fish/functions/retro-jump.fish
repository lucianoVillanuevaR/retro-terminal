function retro-jump --description 'Cambiar al directorio de un marcador'
    set -l root (string replace -r '/config/fish/functions/retro-jump\.fish$' '' -- (realpath (functions --details retro-jump)))
    set -l destination
    python3 "$root/scripts/marks.py" jump $argv | read -lz destination
    set -l result $pipestatus[1]
    test $result -eq 0; or return $result
    test -n "$destination"; or return 0
    cd -- "$destination"
end
