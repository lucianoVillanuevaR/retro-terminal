function retro-backup --description 'Crear o listar respaldos Retro Terminal'
    set -l source_file (realpath (functions --details retro-backup))
    set -l root (string replace -r '/config/fish/functions/retro-backup\.fish$' '' -- "$source_file")
    set -l action create
    if test (count $argv) -gt 0
        set action $argv[1]
    end
    python3 "$root/scripts/snapshot.py" "$action"
end
