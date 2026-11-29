function retro-experience --description 'Control de Retro Experience'
    set -l root (string replace -r '/config/fish/functions/retro-experience\.fish$' '' -- (realpath (functions --details retro-experience)))
    python3 "$root/scripts/experience.py" experience $argv
end
