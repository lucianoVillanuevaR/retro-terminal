# Native Fish completions; palette names are read only when completion is requested.
function __retro_theme_names
    set -l config_home "$HOME/.config"
    set -q XDG_CONFIG_HOME; and set config_home "$XDG_CONFIG_HOME"
    printf '%s\n' dark amber forest midnight
    if test -d "$config_home/retro-terminal/themes"
        for entry in "$config_home"/retro-terminal/themes/*/palette.toml
            test -f "$entry"; and basename (dirname "$entry")
        end
    end
end
function __retro_snapshot_ids
    set -l state_home "$HOME/.local/state"
    set -q XDG_STATE_HOME; and set state_home "$XDG_STATE_HOME"
    for entry in "$state_home"/retro-terminal/snapshots/*/snapshot.json
        test -f "$entry"; and basename (dirname "$entry")
    end
end
complete -c retro-theme -f -n 'not __fish_seen_subcommand_from list choose preview validate create duplicate set export import reset' -a 'list preview validate create duplicate set export import reset (__retro_theme_names)'
complete -c retro-theme -f -n '__fish_seen_subcommand_from preview validate reset export' -a '(__retro_theme_names)'
complete -c retro-theme -f -n '__fish_seen_subcommand_from duplicate' -a '(__retro_theme_names)'
complete -c retro-theme -f -n '__fish_seen_subcommand_from set' -a '(__retro_theme_names) background background_alt foreground foreground_dim black red green yellow blue magenta cyan white bright_black bright_red bright_green bright_yellow bright_blue bright_magenta bright_cyan bright_white'
complete -c retro-theme -f -n '__fish_seen_subcommand_from create import' -a '(__retro_theme_names)'
complete -c retro-profile -f -a 'list show developer minimal system classic'
complete -c retro-settings -l show -d 'Mostrar preferencias'
complete -c retro-settings -l set -x -a 'theme profile prompt emulator default-terminal opacity font font-size experience animation animation_speed animation_duration banner sound sound_volume notify notify_threshold sound_startup sound_navigation sound_confirm sound_error sound_complete sound_theme'
complete -c retro-settings -l replace -d 'Respaldar perfil Konsole modificado'
complete -c retro-settings -l optional -x -a 'list check install fastfetch btop lazygit yazi neovim tmux'
complete -c retro-settings -l theme -x -a 'list preview validate create duplicate set export import reset (__retro_theme_names)'
complete -c retro-settings -l module -x -a 'list status deps enable disable install run atuin delta lazydocker tldr dust duf procs jq yq hyperfine'
complete -c retro-settings -f -n '__fish_seen_subcommand_from theme' -a '(__retro_theme_names)'
complete -c retro-settings -f -n '__fish_seen_subcommand_from profile' -a 'developer minimal system classic'
complete -c retro-settings -f -n '__fish_seen_subcommand_from emulator' -a 'none kitty konsole alacritty ghostty wezterm xfce'
complete -c retro-settings -f -n '__fish_seen_subcommand_from default-terminal' -a 'kitty konsole'
complete -c retro-settings -f -n '__fish_seen_subcommand_from prompt' -a 'standard compact'
complete -c retro-settings -f -n '__fish_seen_subcommand_from opacity' -a '0.50 0.75 0.85 0.90 1.0'
complete -c retro-backup -f -a 'create list'
complete -c retro-restore -f -a '(__retro_snapshot_ids)'
complete -c retro-update -l check -d 'Consultar actualizaciones'
complete -c retro-update -l apply -d 'Aplicar actualización con respaldo'
complete -c retro-update -l dry-run -d 'Consultar sin aplicar'
complete -c retro-update -l recover -d 'Recuperar configuraciones tras interrupción'
complete -c retro-benchmark -f -a '1 2 3 5 10 20'
complete -c retro-export -F
complete -c retro-import -F
complete -c retro -f -a 'list search run settings theme profile module info doctor backup restore export import update benchmark help experience animation sound banner notify'
complete -c retro-animation -f -a 'list core orbit off preview speed duration'
complete -c retro-animation -f -n '__fish_seen_subcommand_from preview' -a 'core orbit'
complete -c retro-animation -f -n '__fish_seen_subcommand_from speed' -a 'fast normal cinematic'
complete -c retro-animation -f -n '__fish_seen_subcommand_from duration' -a '800 1400 2600'
complete -c retro-sound -f -a 'on off volume event test'
complete -c retro-sound -f -n '__fish_seen_subcommand_from event test' -a 'startup navigation confirm error complete theme'
complete -c retro-sound -f -n '__fish_seen_subcommand_from volume' -a '0 25 35 50 75 100'
complete -c retro-sound -f -n '__fish_seen_subcommand_from startup navigation confirm error complete theme' -a 'on off'
complete -c retro-banner -f -a 'retro sevasto minimal off'
complete -c retro-experience -f -a 'preview on off status'
complete -c retro-notify -f -a 'on off'
complete -c retro-notify -f -n '__fish_seen_subcommand_from on off' -a '5 15 30 60 120'
complete -c retro -f -n '__fish_seen_subcommand_from run animation' -a 'list core orbit off preview speed duration'
complete -c retro -f -n '__fish_seen_subcommand_from run sound' -a 'on off volume event test'
complete -c retro -f -n '__fish_seen_subcommand_from run banner' -a 'retro sevasto minimal off'
complete -c retro -f -n '__fish_seen_subcommand_from run experience' -a 'preview on off status'
complete -c retro -f -n '__fish_seen_subcommand_from run theme' -a '(__retro_theme_names) list preview validate create duplicate set export import reset'
complete -c retro -f -n '__fish_seen_subcommand_from run profile' -a 'list show developer minimal system classic'
complete -c retro -f -n '__fish_seen_subcommand_from run module' -a 'list status deps enable disable install run atuin delta lazydocker tldr dust duf procs jq yq hyperfine'
complete -c retro -f -n '__fish_seen_subcommand_from run update' -a '--check --apply --dry-run --recover'
complete -c retro-module -f -a 'list status deps enable disable install run atuin delta lazydocker tldr dust duf procs jq yq hyperfine'
complete -c retro-module -l yes -d 'Autorizar instalación con el gestor local'
for command in retro-help retro-info retro-doctor
    complete -c $command -f
end
