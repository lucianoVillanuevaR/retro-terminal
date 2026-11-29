function retro-workspace --description 'Espacios de trabajo Tmux opcionales'
    set -l root (string replace -r '/config/fish/functions/retro-workspace\.fish$' '' -- (realpath (functions --details retro-workspace)))
    python3 "$root/scripts/workspace.py" $argv
end
