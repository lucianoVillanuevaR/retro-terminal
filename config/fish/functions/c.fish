function c --description 'Abrir directorio o elegir uno con fzf'
    if test (count $argv) -gt 0
        cd $argv[1]
    else if command -q fzf
        set -l dir (find . -type d -not -path '*/.git/*' 2>/dev/null | fzf)
        test -n "$dir"; and cd "$dir"
    end
end
