function findfile --description 'Buscar archivos con fd/fdfind/find'
    if command -q fd
        command fd $argv
    else if command -q fdfind
        command fdfind $argv
    else
        if test (count $argv) -eq 0
            echo "Uso: findfile patrón" >&2
            return 2
        end
        command find . -iname "*$argv[1]*"
    end
end
