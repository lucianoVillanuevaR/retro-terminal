# Runtime guard: no Python, assets or audio process when the feature is off.
if not status is-interactive
    return
end
if not isatty stdin; or not isatty stdout; or test "$TERM" = dumb; or set -q SSH_CONNECTION SSH_TTY
    return
end
set -l config_home "$HOME/.config"
set -q XDG_CONFIG_HOME; and set config_home "$XDG_CONFIG_HOME"
set -l prefs "$config_home/retro-terminal/preferences"
set -l experience_state off
if test -r "$prefs/experience"
    read experience_state < "$prefs/experience"
end
set -l experience_mode always
if test -r "$prefs/experience_mode"
    read experience_mode < "$prefs/experience_mode"
end
if not set -q RETRO_WORKSPACE_PANEL; and test "$experience_state" = on; and test "$experience_mode" != off
    set -l current_tty (tty)
    if not set -q RETRO_EXPERIENCE_SEEN; or test "$RETRO_EXPERIENCE_SEEN" != "$current_tty"
        set -gx RETRO_EXPERIENCE_SEEN "$current_tty"
        retro-experience preview --startup
    end
end

function __retro_experience_postexec --on-event fish_postexec
    set -l result $status
    if not isatty stdin; or not isatty stdout; or set -q SSH_CONNECTION SSH_TTY
        return
    end
    set -l config_home "$HOME/.config"
    set -q XDG_CONFIG_HOME; and set config_home "$XDG_CONFIG_HOME"
    set -l prefs "$config_home/retro-terminal/preferences"
    set -l notify_state off
    if test -r "$prefs/notify"
        read notify_state < "$prefs/notify"
    end
    if test "$notify_state" != on
        return
    end
    if test "$result" -eq 130
        return $result
    end
    set -l threshold 30
    if test -r "$prefs/notify_threshold"
        read threshold < "$prefs/notify_threshold"
    end
    if not string match -rq '^[0-9]+$' -- "$CMD_DURATION"; or test "$CMD_DURATION" -lt (math "$threshold * 1000")
        return
    end
    set -l sound_state off
    if test -r "$prefs/sound"
        read sound_state < "$prefs/sound"
    end
    if test $result -eq 0
        printf '\nTarea terminada (%ss).\n' (math -s0 "$CMD_DURATION / 1000")
        if test "$sound_state" = on
            retro-sound play complete >/dev/null 2>&1 &
        end
    else
        printf '\nTarea fallida (%ss, código %s).\n' (math -s0 "$CMD_DURATION / 1000") $result
        if test "$sound_state" = on
            retro-sound play error >/dev/null 2>&1 &
        end
    end
    return $result
end
