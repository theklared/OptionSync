# Contributions

## Developing

You can install the codebase with

```bash
git clone https://www.github.com/theklared/OptionSync
cd OptionSync
pip install -e optionsync
```

> `pip install -e` will install **OptionSync** like a regular package just in edit mode, meaning the files will stay right where they are and OptionSync commands update with the code.

Basic Git etiquette: 
1. Make sure your changes are set in a different git branch (i.e `add-new-flag`).
2. Edit any documentation relevant to your changes. If you add another flag you should document it in [Commands & Options](/README.md#️-commands--options). 
3. When opening a pull request, leave a reasonable summary of your changes.

## Architecture

### Inclusion Flags

"Inclusion Flags" are the flags the user can choose to use for synchronization. Using the `--enable` or `--disable` CLI flags, you can control which flags are active for this instance.

The flags are defined in [src/flags.py](/src/flags.py) like so:

```python
type FlagType = dict[str, Flag[str]]
FLAGS: FlagType = {
	"mods": Flag(
		path="minecraft/mods",
		save_fn=mods_save,
		load_fn=mods_load,
		dependencies={"mc_version", "mod_loader"},
	),
	...
}
```

Each flag is of type `Flag` as seen below:

```python
PathT = TypeVar("PathT", str, Path)

@dataclass(frozen=True)
class Flag(Generic[PathT]):
	path: PathT
	save_fn: Callable[..., Any] | None = None
	load_fn: Callable[..., Any] | None = None
	dependencies: set[str] = field(default_factory=set)
```

`path` is the flag location relative to the instance. Say "mods" would point to `"minecraft/mods"`.

`save_fn` & `load_fn` are optional functions for flags that need more logic in order to properly synchronize. The program will by default just move files from the archive to the flag path, but these functions give you more control of what happens with the files after being moved (i.e requesting updates from Modrinth).

`dependencies` is just for quality assurance. It's used in [src/main.py](/src/main.py) to check which variables are needed and which aren't, as seen below:

```python
if dependencies & {"mc_version", "mod_loader"}:
	mc_version, mod_loader = parse_mmc_pack(...)
```

### Presets

Presets are TOML configuration files that let you skip writing long commands. Instead of:

```bash
optionsync load  --enable mods options shader-packs resource-packs servers --mods-path "../path" --keep-unknown-files --no-allow-fetch-registry
```

You can write:

```bash
optionsync load -p cool_preset
```

Presets are stored in the **OptionSync** directory and are easy to hand-edit. A default preset looks like this:

```toml
[behavior]
keep_unknown_files = false
allow_fetch_registry = true

[backups]
max = 20
dir = "C:\\...\\OptionSync\\backups"
force = ""

[github]
username = "theklared"
repository = "OptionSync"
file_path = "registry.json"

[flags.name]
enabled = false
path = ""
```

TODO:
You may have noticed `backups.dir` is an absolute path. This may cause issues if you're moving presets across systems. To update your path, or any option for that matter, you can run `optionsync preset update [OPTION] name`.
