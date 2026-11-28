function retro-update --description 'Actualizar Retro Terminal por fast-forward'
    set -l source_file (realpath (functions --details retro-update))
    set -l root (string replace -r '/config/fish/functions/retro-update\.fish$' '' -- "$source_file")
    "$root/scripts/update.sh" $argv
end
