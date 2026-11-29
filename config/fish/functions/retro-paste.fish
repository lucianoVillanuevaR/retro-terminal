function retro-paste --description 'Pegar desde el portapapeles local'
    set -l root (string replace -r '/config/fish/functions/retro-paste\.fish$' '' -- (realpath (functions --details retro-paste)))
    python3 "$root/scripts/clipboard.py" paste $argv
end
