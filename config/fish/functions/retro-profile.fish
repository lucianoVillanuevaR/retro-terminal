function retro-profile --description 'Cambiar perfil de productividad'
    set -l root (string replace -r '/config/fish/functions/retro-profile\.fish$' '' -- (realpath (functions --details retro-profile)))
    python3 "$root/scripts/profile.py" $argv; or return $status
    if test (count $argv) -eq 1; and contains -- $argv[1] developer minimal system classic
        __retro_profile_abbr
    end
end
