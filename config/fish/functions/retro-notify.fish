function retro-notify --description 'Notificaciones de tareas largas'
    set -l root (string replace -r '/config/fish/functions/retro-notify\.fish$' '' -- (realpath (functions --details retro-notify)))
    python3 "$root/scripts/experience.py" notify $argv
end
