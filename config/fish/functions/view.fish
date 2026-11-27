function view --description 'Mostrar archivo con bat o cat'
    if command -q bat
        command bat $argv
    else if command -q batcat
        command batcat $argv
    else
        command cat $argv
    end
end
