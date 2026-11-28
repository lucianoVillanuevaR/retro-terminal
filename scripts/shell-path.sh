#!/usr/bin/env bash
# Selecciona una ruta registrada que resuelva al mismo ejecutable.
registered_shell() {
    local candidate=$1 shells_file=$2 entry resolved
    REPLY=''
    [[ $candidate == /* && -f $candidate && -x $candidate && -r $shells_file ]] || return 1
    resolved=$(readlink -f -- "$candidate") || return 1
    # Conserva la ruta original si ya está registrada.
    if grep -Fxq -- "$candidate" "$shells_file"; then
        REPLY=$candidate
        return 0
    fi
    while IFS= read -r entry || [[ -n $entry ]]; do
        [[ $entry == /* && -f $entry && -x $entry ]] || continue
        if [[ $(readlink -f -- "$entry") == "$resolved" ]]; then
            REPLY=$entry
            return 0
        fi
    done < "$shells_file"
    return 1
}

same_shell() {
    local first=$1 second=$2
    [[ $first == /* && $second == /* && -f $first && -x $first && -f $second && -x $second ]] || return 1
    [[ $(readlink -f -- "$first") == "$(readlink -f -- "$second")" ]]
}
