function __retro_short_pwd --on-variable PWD --description 'Abreviar ruta del prompt estrecho sin procesos externos'
    set -l leaf (path basename -- "$PWD")
    if test -z "$leaf"
        set leaf /
    end
    if test (string length -- "$leaf") -gt 18
        set leaf (string sub -s 1 -l 17 -- "$leaf")
        set leaf "$leaf…"
    end
    set -gx RETRO_SHORT_PWD "$leaf"
end
