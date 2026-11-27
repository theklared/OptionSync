<div align="center">

# NOTE!

This project began back in February when no such thing existed. I had huge passion to actually work on something bigger but it eventually died down as I started procrastinating my work. I got to the point of just needing a good Modrinth API wrapper to finish debugging and testing, and that's when I ambitiously made my own. I wanted it perfect, and that was my mistake. It's done, just lacking tests and a few search features. Unfortunately, this is all just unnecessary as the Modrinth launcher now has this built-in.

This project is archived, but feel free to fork and finish what I didn't if you so wish. It's documented after all..

# OptionSync

Easily synchronize your Minecraft settings across multiple instances using this lightweight CLI tool. It integrates effortlessly into launchers supporting custom commands, automatically generating standalone archives on exit, keeping your settings portable and playable even without the tool.

[![maintained](https://img.shields.io/badge/Maintained-Yes-green.svg)](https://github.com/theklared/OptionSync)
[![made-with-python](https://img.shields.io/badge/Made_with-Python_3.12-3776ab.svg?logo=python)](https://www.python.org/)
[![mit-license](https://img.shields.io/badge/License-MIT-orange.svg)](https://www.github.com/theklared/OptionSync/blob/master/LICENSE)
[![minecraft-version](https://img.shields.io/badge/Minecraft-26.2-green.svg)](https://github.com/theklared/OptionSync)

</div>

## Why?
For the longest time, I would manually copy and paste my files by hand, which is not only slow, but also just doesn't even work. Moving files across versions has the risks of mods, options, resource-packs, and so much more breaking. The solution? An automated tool that upgrades and downgrades files to accommodate your game version.

## Table of Contents

- [NOTE!](#note)
- [OptionSync](#optionsync)
	- [Why?](#why)
	- [Table of Contents](#table-of-contents)
	- [Quick Start](#quick-start)
		- [Install \& Build](#install--build)
		- [Run](#run)
	- [Commands \& Options](#commands--options)
		- [`load / save`](#load--save)
			- [Positional Arguments](#positional-arguments)
			- [Inclusion Flags](#inclusion-flags)
			- [Path Overrides](#path-overrides)
			- [Backup Configs](#backup-configs)
			- [Registry Configs](#registry-configs)
		- [`preset`](#preset)
			- [`preset generate`](#preset-generate)
			- [`preset delete`](#preset-delete)
			- [`preset list`](#preset-list)
			- [`preset flags`](#preset-flags)
	- [Contributing \& License](#contributing--license)

## Quick Start
### Install & Build
> Requires [Python 3.12+](https://www.python.org/downloads/)

You can install **OptionSync** using pip:

```bash
pip install optionsync
```

You can also build directly from source:

```bash
pip install git+https://github.com/theklared/OptionSync.git
```

For uninstalling, you can simply do the opposite of installing:

```bash
pip uninstall optionsync
```

### Run

To use **OptionSync**, you need a launcher that supports custom commands. Some supported examples are Modrinth, PrismLauncher, and MultiMC.

Inside your chosen launcher, head over to your instance's custom commands and locate the "Pre-launch" and "Post-exit" text inputs.

"Pre-launch" is where **OptionSync** will load, overwriting this instance's settings with a saved archive.

"Post-exit" is where **OptionSync** will archive your current settings for the next time you call the load command.

> If you're having issues finding your launcher's custom commands, you can refer to [this guide](/docs/CUSTOM_COMMANDS.md) for Modrinth and PrismLauncher/MultiMC.

## Commands & Options

You may have noticed that upon launching, nothing happens. This is because we haven't defined *what* to load. To do so, we use CLI flags in our commands:

### `load / save`

```bash
optionsync load/save [OPTION] instance
```

#### Positional Arguments

| Option   | Description                       | Type |
| -------- | --------------------------------- | ---- |
| instance | path to Minecraft instance folder | Path |

#### Inclusion Flags

| Option    | Description                                                          | Type      | Default | Required? |
| --------- | -------------------------------------------------------------------- | --------- | ------- | --------- |
| --preset  | name of preset of configs to use                                     | str       | -       | No        |
| --enable  | flags to enable for this sync, overriding any preset                 | list[str] | -       | No        |
| --disable | flags to disable for this sync, overriding any preset and `--enable` | list[str] | -       | No        |

#### Path Overrides

By default, paths are relative to the `instance` folder. Use these flags to set individual custom paths relative to your root folder.

| Option                | Description                   | Type | Default                              | Required? |
| --------------------- | ----------------------------- | ---- | ------------------------------------ | --------- |
| --mods-path           | path to mods folder           | Path | `<instance>/minecraft/mods`          | No        |
| --options-path        | path to options.txt file      | Path | `<instance>/minecraft/options.txt`   | No        |
| --resource-packs-path | path to resource-packs folder | Path | `<instance>/minecraft/resourcepacks` | No        |
| --shader-packs-path   | path to shader-packs folder   | Path | `<instance>/minecraft/shaderpacks`   | No        |
| --mod-config-path     | path to mod config folder     | Path | `<instance>/minecraft/config`        | No        |
| --screenshots-path    | path to screenshots folder    | Path | `<instance>/minecraft/screenshots`   | No        |
| --logs-path           | path to logs folder           | Path | `<instance>/minecraft/logs`          | No        |
| --servers-path        | path to servers.dat file      | Path | `<instance>/minecraft/servers.dat`   | No        |

#### Backup Configs

| Option                      | Description                                                                                 | Type | Default              | Required? |
| --------------------------- | ------------------------------------------------------------------------------------------- | ---- | -------------------- | --------- |
| --max-backups               | maximum amount of backups saved at once                                                     | int  | 20                   | No        |
| --backup-dir                | path to directory containing your backups                                                   | Path | `OptionSync/backups` | No        |
| --force--backup             | force a specific backup path. will overwrite any file with the same name. must be .tar file | Path | -                    | No        |
| --allow-load-any-backup-dir | load backups from any directory if the default is empty                                     | bool | False                | No        |

#### Registry Configs

In order to keep the options.txt up to date with the version you're playing, we built a registry that maps option names to game versions. Everytime a new Minecraft version releases, it has to be rebuilt, so to keep yours up to date we try to download it from GitHub.

| Option                    | Description                           | Type | Default         | Required? |
| ------------------------- | ------------------------------------- | ---- | --------------- | --------- |
| --github-username         | GitHub username for registry source   | str  | "theklared"     | No        |
| --github-repository       | GitHub repository for registry source | str  | "OptionSync"    | No        |
| --github-file-path        | Path within the GitHub repository     | str  | "registry.json" | No        |
| --no-allow-fetch-registry | disable fetching remote registry      | bool | False           | No        |

### `preset`

Presets are small TOML files that make writing commands easier. They can hold all of your configs so you don't need to type out every flag for every instance, and are easily overridable by the prioritized CLI arguments and the `--disable` flag. You will need to manage these external of your launcher.

#### `preset generate`

```bash
optionsync preset generate [OPTION] name
```

| Option  | Description                               | Type | Default | Required? |
| ------- | ----------------------------------------- | ---- | ------- | --------- |
| name    | preset name                               | str  | -       | Yes       |
| --force | overwrite the preset if it already exists | bool | False   | No        |

All other options (`--enable`, `--disable`, path overrides, backup options, GitHub options) behave identically to [`load` / `save`](#load--save) - see those tables above.

#### `preset delete`

```bash
optionsync preset delete [OPTION] name
```

| Option | Description                  | Type | Default | Required? |
| ------ | ---------------------------- | ---- | ------- | --------- |
| name   | preset name                  | str  | -       | Yes       |
| --yes  | skip the confirmation prompt | bool | False   | No        |

#### `preset list`

Lists all currently saved presets. Takes no options.

```bash
optionsync preset list
```

#### `preset flags`

Lists all available inclusion flags that can be passed to `--enable`/`--disable` along with some technical details. Takes no options.

```bash
optionsync preset flags
```

## Contributing & License

**OptionSync** is licensed under [The MIT License](LICENSE) and welcomes all contributions! For more info, make sure to read the [contributing](/docs/CONTRIBUTING.md) doc.
