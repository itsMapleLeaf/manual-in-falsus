let root_dir: string = $env.CURRENT_FILE | path dirname --num-levels 2

def main [--gen, --release, --skip_templates] {
    cd $root_dir

    print "Building..."
    if $release {
        $env.RELEASE = 1
    }
    uv run -m scripts.build

    do {
        cd C:\ProgramData\Archipelago\

        if not $skip_templates {
            print "Generating template options..."
            ArchipelagoLauncher.exe 'Generate Template Options' -- '--skip_open_folder'
        }

        if $gen {
            ArchipelagoLauncherDebug.exe 'Generate'
        }
    }
}

def prefixed_output [prefix: string, block: closure] {
    do $block o+e>| lines | each { print $"($prefix)($in)" }
}
