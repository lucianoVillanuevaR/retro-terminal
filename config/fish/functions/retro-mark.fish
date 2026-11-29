function retro-mark --description 'Marcadores de directorios'
    set -l root (string replace -r '/config/fish/functions/retro-mark\.fish$' '' -- (realpath (functions --details retro-mark)))
    if test (count $argv) -eq 0
        python3 "$root/scripts/marks.py" list
    else
        python3 "$root/scripts/marks.py" $argv
    end
end
