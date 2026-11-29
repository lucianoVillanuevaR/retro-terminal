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
if not set -q RETRO_WORKSPACE_PANEL; and test -r "$prefs/experience"; and test (string trim -- (cat "$prefs/experience")) = on
    if not set -q RETRO_EXPERIENCE_SEEN; or test "$RETRO_EXPERIENCE_SEEN" != (tty)
        set -gx RETRO_EXPERIENCE_SEEN (tty)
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
    if not test -r "$prefs/notify"; or not test (string trim -- (cat "$prefs/notify")) = on
        return
    end
    set -l threshold 30
    if test -r "$prefs/notify_threshold"
        read threshold < "$prefs/notify_threshold"
    end
    if test "$CMD_DURATION" -lt (math "$threshold * 1000")
        return
    end
    if test $result -eq 0
        printf '\nTarea terminada (%ss).\n' (math -s0 "$CMD_DURATION / 1000")
        if test -r "$prefs/sound"; and test (string trim -- (cat "$prefs/sound")) = on
            retro-sound play complete >/dev/null 2>&1 &
        end
    else
        printf '\nTarea fallida (%ss, código %s).\n' (math -s0 "$CMD_DURATION / 1000") $result
        if test -r "$prefs/sound"; and test (string trim -- (cat "$prefs/sound")) = on
            retro-sound play error >/dev/null 2>&1 &
        end
    end
    return $result
end
