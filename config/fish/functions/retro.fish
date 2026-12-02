function retro --description 'Paleta de comandos Retro Terminal'
    set -l root (string replace -r '/config/fish/functions/retro\.fish$' '' -- (realpath (functions --details retro)))
    set -l choice
    set -l arguments
    set -l interactive 0
    set -l category
    set -l selected_category
    set -l selected_command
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
        set interactive 1
    end
    while true
        if test $interactive -eq 1
            if test -z "$category"
                set choice (python3 "$root/scripts/palette.py" navigate '' "$selected_category")
                set -l result $status
                test $result -eq 0; or return $result
                test -n "$choice"; or return 0
                set category $choice
                set selected_category $choice
            end
            set choice (python3 "$root/scripts/palette.py" navigate "$category" "$selected_command")
            set -l result $status
            test $result -eq 0; or return $result
            if test -z "$choice"; or test "$choice" = back
                set category
                set selected_command
                continue
            end
            set selected_command $choice
        end
        if contains -- $choice settings theme profile module info doctor backup restore export import update benchmark help experience animation sound banner notify workspace mark jump search-files search-dirs search-content clipboard copy paste
            set -l command_choice $choice
            set -l command_arguments $arguments
            switch $command_choice
                case search-files; set command_choice search; set command_arguments files $arguments
                case search-dirs; set command_choice search; set command_arguments dirs $arguments
                case search-content; set command_choice search; set command_arguments content $arguments
            end
            set -l command retro-$command_choice
            $command $command_arguments
        else if test "$choice" = tmux
            retro-workspace $arguments
        else if contains -- $choice atuin delta lazydocker tldr dust duf procs jq yq hyperfine
            retro-module run $choice $arguments
        else
            echo "Comando desconocido: $choice. Usa 'retro list' para ver las opciones." >&2
            return 2
        end
        set -l result $status
        if test $interactive -eq 0; or test $result -eq 130
            return $result
        end
        set arguments
    end
end
