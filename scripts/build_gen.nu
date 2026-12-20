uv run scripts/build.py
do {
	cd .local\Archipelago\
	# uv run Launcher.py 'Generate Template Options' -- '--skip_open_folder'
	uv run Generate.py
}
