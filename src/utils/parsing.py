import json
import logging
from pathlib import Path

from requests import Session

from .modrinth import get_list_of_loaders_of_type

logger = logging.getLogger(__name__)


def parse_mmc_pack(mmc_pack: Path) -> tuple[str | None, str | None]:
	"""Parses Minecraft game version and mod loader from an instance's mmc-pack.json.

	Args:
		mmc_pack (Path): Path to mmc-pack.json.

	Returns:
		tuple[str | None, str | None]: Returns version & loader as strings, or None if the file is malformed, skipping all flags requiring this.
	"""

	if not mmc_pack.exists():
		logger.warning(f"mmc-pack.json not found: {mmc_pack.resolve()}. Skipping version-dependant flags.")
		return None, None

	mc_version, mod_loader = None, None
	data = json.loads(mmc_pack.read_text())
	for component in data["components"]:
		uid = component["uid"]
		# Modrinth's API accepts specific names. To my knowledge, there is no API to get these.
		match uid:
			case "net.minecraft":
				mc_version = component["version"]
			case "net.fabricmc.fabric-loader":
				mod_loader = "fabric"
			case "org.quiltmc.quilt-loader":
				mod_loader = "quilt"
			case "net.neoforged":
				mod_loader = "neoforge"
			case "net.minecraftforge":
				mod_loader = "forge"
			case "com.mumfrey.liteloader":
				mod_loader = "liteloader"
			case _:
				continue

	return mc_version, mod_loader


# This assumes only one shader is being used, which I think is the standard. I don't really use shaders :shrug:
def parse_mods(mods_dir: Path, session: Session) -> str:
	"""Parses the mods_dir for any shader loader used.

	Args:
		mods_dir (Path): Directory containing your mods.
		session (Session): requests.Session to use.

	Returns:
		str: The shader loader found, defaulting to vanilla.
	"""

	if not mods_dir.exists():
		logger.warning(f"Mods directory not found: {mods_dir.resolve()}. Skipping mod and shader dependant flags.")
		return "vanilla"

	shader_loaders = get_list_of_loaders_of_type(session)
	for file in mods_dir.glob("*.jar"):
		match = next((l for l in shader_loaders if l in file.name.lower()), None)  # noqa: E741
		if match is not None:
			return match
	return "vanilla"
