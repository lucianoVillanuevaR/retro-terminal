function retro --description 'Paleta de comandos Retro Terminal'
    set -l root (string replace -r '/config/fish/functions/retro\.fish$' '' -- (realpath (functions --details retro)))
    set -l choice
    set -l arguments
    if test (count $argv) -gt 0
        switch $argv[1]
            case list search
                python3 "$root/scripts/palette.py" $argv
                return $status
            case run
                if test (count $argv) -lt 2
                    echo 'Uso: retro run COMANDO [ARGUMENTOS]' >&2
                    return 2
                end
                set choice $argv[2]
                set arguments $argv[3..-1]
            case '*'
                set choice $argv[1]
                set arguments $argv[2..-1]
        end
    else
        set choice (python3 "$root/scripts/palette.py" choose)
        test $status -eq 0; or return $status
        test -n "$choice"; or return 0
    end
    if contains -- $choice settings theme profile module info doctor backup restore export import update benchmark help experience animation sound banner notify workspace mark jump search-files search-dirs search-content clipboard copy paste
        switch $choice
            case search-files; set choice search; set arguments files $arguments
            case search-dirs; set choice search; set arguments dirs $arguments
            case search-content; set choice search; set arguments content $arguments
        end
        set -l command retro-$choice
        $command $arguments
    else if test "$choice" = tmux
        retro-workspace $arguments
    else if contains -- $choice atuin delta lazydocker tldr dust duf procs jq yq hyperfine
        retro-module run $choice $arguments
    else
        echo "Comando desconocido: $choice. Usa 'retro list' para ver las opciones." >&2
        return 2
    end
end
