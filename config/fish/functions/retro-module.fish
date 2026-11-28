function retro-module --description 'Módulos opcionales Retro Terminal'
    set -l root (string replace -r '/config/fish/functions/retro-module\.fish$' '' -- (realpath (functions --details retro-module)))
    if test (count $argv) -eq 0
        python3 "$root/scripts/modules.py" list
    else
        python3 "$root/scripts/modules.py" $argv
    end
end
