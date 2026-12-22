let root_dir: string = $env.CURRENT_FILE | path dirname --num-levels 2

def main [--gen] {
    cd $root_dir

    print "Building..."
    uv run -m scripts.build

    do {
        cd C:\ProgramData\Archipelago\

        if $gen {
            job spawn {
                prefixed_output "[gen] " { ArchipelagoGenerate.exe }
                job send 0
            }
        }

        print "Generating template options..."
        ArchipelagoLauncher.exe 'Generate Template Options' -- '--skip_open_folder'
    }
}

def prefixed_output [prefix: string, block: closure] {
    do $block o+e>| lines | each { print $"($prefix)($in)" }
}
