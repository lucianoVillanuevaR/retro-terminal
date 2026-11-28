function retro-export --description 'Preferencias portables Retro Terminal'
    set -l root (string replace -r '/config/fish/functions/retro-export\.fish$' '' -- (realpath (functions --details retro-export)))
    python3 "$root/scripts/portable.py" export $argv
end
