function retro-animation --description 'Animaciones ASCII de Retro Experience'
    set -l root (string replace -r '/config/fish/functions/retro-animation\.fish$' '' -- (realpath (functions --details retro-animation)))
    python3 "$root/scripts/experience.py" animation $argv
end
