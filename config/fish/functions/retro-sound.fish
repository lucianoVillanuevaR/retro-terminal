function retro-sound --description 'Sonidos originales de Retro Experience'
    set -l root (string replace -r '/config/fish/functions/retro-sound\.fish$' '' -- (realpath (functions --details retro-sound)))
    python3 "$root/scripts/experience.py" sound $argv
end
