from argparse import ArgumentParser
from pathlib import Path

import platformdirs

from flags import FLAGS


def config_flags() -> ArgumentParser:
	configs = ArgumentParser(add_help=False)

	# Inclusion Flags
	configs.add_argument(
		"--enable",
		nargs="+",
		choices=list(FLAGS.keys()),
		default=[],
		metavar="FLAG",
		help="flags to enable for this sync, overriding any preset",
	)
	configs.add_argument(
		"--disable",
		nargs="+",
		choices=list(FLAGS.keys()),
		default=[],
		metavar="FLAG",
		help="flags to disable for this sync, overriding any preset or --enable",
	)

	# Custom Paths
	for name in FLAGS.keys():
		configs.add_argument(
			f"--{name}-path",
			dest=f"{name}_path",
			default=None,
			type=Path,
			metavar="PATH",
			help=f"custom path to {name}. Not relative to instance directory",
		)

	# Backups
	configs.add_argument("--max-backups", "-m", default=20, type=int, help="maximum amount of backups saved at once")
	configs.add_argument(
		"--allow-load-any-backup-dir",
		action="store_true",
		default=False,
		help="load backups from any directory if the default is empty",
	)
	configs.add_argument(
		"--backup-dir",
		"-b",
		default=platformdirs.user_data_path("OptionSync", "theklared"),
		type=Path,
		metavar="PATH",
		help="directory containing your backups",
	)
	configs.add_argument(
		"--force-backup",
		type=Path,
		default=None,
		metavar="PATH",
		help="force a specific backup path. will overwrite any file with the same name. must be .tar file",
	)
	configs.add_argument(
		"--keep-unknown-files",
		action="store_true",
		default=False,
		help="sync files not found from Modrinth (shaders, resourcepacks, mods)",
	)

	# GitHub Configs
	configs.add_argument("--github-username", default="theklared", type=str, help="GitHub username to fetch from")
	configs.add_argument("--github-repository", default="OptionSync", type=str, help="GitHub repository name to fetch from")
	configs.add_argument("--github-file-path", default="registry.json", type=str, help="GitHub file path to fetch from")
	configs.add_argument(
		"--no-allow-fetch-registry",
		dest="allow_fetch_registry",
		action="store_false",
		default=True,
		help="allow fetching the latest GitHub registry. Only use this if you handle your registry manually",
	)

	return configs


def synchronizing() -> ArgumentParser:
	sync = ArgumentParser(add_help=False, parents=[config_flags()])
	sync.add_argument("instance", type=Path, help="path to Minecraft instance folder")
	sync.add_argument("--preset", "-p", type=str, help="preset to use")
	return sync


def preset() -> ArgumentParser:
	preset = ArgumentParser(add_help=False)
	actions = preset.add_subparsers(dest="action", required=True, help="action to perform")

	# Generation
	generate = actions.add_parser("generate", parents=[config_flags()], help="generate a new preset")
	generate.add_argument("name", type=str, help="preset name")
	generate.add_argument(
		"--force",
		action="store_true",
		default=False,
		help="overwrite the preset if it already exists",
	)

	# Deletion
	delete = actions.add_parser("delete", help="delete a preset")
	delete.add_argument("name", type=str, help="preset name")
	delete.add_argument(
		"--yes",
		"-y",
		action="store_true",
		default=False,
		help="skip the confirmation prompt",
	)

	# Lists
	actions.add_parser("list", help="list all available presets")
	actions.add_parser("flags", help="list all inclusion flags and some technical details about them")

	return preset
