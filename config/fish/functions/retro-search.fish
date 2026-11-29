function retro-search --description 'Buscar archivos, directorios y contenido local'
    set -l root (string replace -r '/config/fish/functions/retro-search\.fish$' '' -- (realpath (functions --details retro-search)))
    if test (count $argv) -eq 0
        set -l chosen (python3 "$root/scripts/search.py" choose-mode)
        test $status -eq 0; or return $status
        test -n "$chosen"; or return 0
        set argv $chosen
    end
    if contains -- --list $argv
        python3 "$root/scripts/search.py" $argv
        return $status
    end
    if test (count $argv) -gt 0; and test "$argv[1]" = dirs
        set -l destination
        python3 "$root/scripts/search.py" $argv | read -lz destination
        set -l result $pipestatus[1]
        test $result -eq 0; or return $result
        test -n "$destination"; or return 0
        cd -- "$destination"
    else
        python3 "$root/scripts/search.py" $argv
    end
end
