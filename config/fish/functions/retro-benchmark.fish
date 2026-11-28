function retro-benchmark --description 'Medir el inicio de Fish y Starship'
    set -l source_file (realpath (functions --details retro-benchmark))
    set -l root (string replace -r '/config/fish/functions/retro-benchmark\.fish$' '' -- "$source_file")
    "$root/scripts/benchmark.sh" $argv
end
