function retro-banner --description 'Estilo de bienvenida Retro Experience'
    set -l root (string replace -r '/config/fish/functions/retro-banner\.fish$' '' -- (realpath (functions --details retro-banner)))
    python3 "$root/scripts/experience.py" banner $argv
end
