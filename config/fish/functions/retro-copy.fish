function retro-copy --description 'Copiar al portapapeles local'
    set -l root (string replace -r '/config/fish/functions/retro-copy\.fish$' '' -- (realpath (functions --details retro-copy)))
    python3 "$root/scripts/clipboard.py" copy $argv
end
