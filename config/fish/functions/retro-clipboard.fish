function retro-clipboard --description 'Estado del portapapeles local'
    set -l root (string replace -r '/config/fish/functions/retro-clipboard\.fish$' '' -- (realpath (functions --details retro-clipboard)))
    if test (count $argv) -eq 0
        python3 "$root/scripts/clipboard.py" status
    else
        python3 "$root/scripts/clipboard.py" $argv
    end
end
