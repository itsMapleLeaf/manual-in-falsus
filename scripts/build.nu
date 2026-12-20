def main [--gen] {
    uv run -m scripts.build

    do {
        cd .local\Archipelago\

        if $gen {
            job spawn {
                prefixed_output "[gen] " { uv run Generate.py }
                job send 0
            }
        }

        uv run Launcher.py 'Generate Template Options' -- '--skip_open_folder'
        cp Players/Templates/Manual_InFalsus_MapleLeaf.yaml ../../build
    }
}

def prefixed_output [prefix: string, block: closure] {
    do $block o+e>| lines | each { print $"($prefix)($in)" }
}
