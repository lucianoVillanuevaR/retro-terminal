function retro-doctor --description 'Diagnóstico de Retro Terminal'
    set -l source_file (realpath (functions --details retro-doctor))
    set -l repo_root (string replace -r '/config/fish/functions/retro-doctor\.fish$' '' -- "$source_file")
    if test "$repo_root" = "$source_file"
        echo 'No se encontró el repositorio Retro Terminal' >&2
        return 1
    end
    "$repo_root/scripts/doctor.sh" $argv
end
