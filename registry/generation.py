import logging
import shutil
import time
from pathlib import Path
from subprocess import PIPE, Popen

from packaging.version import Version

logger = logging.getLogger(__name__)

AUTO_GENERATE_VERSIONS = Version("1.7.2")
MMC_TEMPLATE: str = '{"components": [{"important": true,"uid": "net.minecraft","version": "<version>"}],"formatVersion": 1}'
INSTANCE_CFG_TEMPLATE: str = "[General]\nConfigVersion=1.3\nInstanceType=OneSix\niconKey=default\nname=<version>"


def create_instance(instance_dir: Path, version: str) -> Path:
	"""Creates a new folder for PrismLauncher to generate.

	Args:
	    instance_dir (Path): Temporary directory for the new instances.
	    version (str): Version to generate.

	Returns:
	    Path: Path of the generated instance.
	"""

	instance = instance_dir / version
	instance.mkdir()
	(instance / "minecraft").mkdir()

	mmc_pack = instance / "mmc-pack.json"
	mmc_pack.touch()
	mmc_pack.write_text(MMC_TEMPLATE.replace("<version>", version))

	instance_cfg = instance / "instance.cfg"
	instance_cfg.touch()
	instance_cfg.write_text(INSTANCE_CFG_TEMPLATE.replace("<version>", version))

	return instance


def generate_options(versions: set[str], files_dir: Path):
	"""Launches a PrismLauncher instance as a process for every version that needs a generated options file and waits for the user to generate them.

	Args:
		versions (set[str]): A set with versions as strings.
		files_dir (Path): Path to move options.txt files into.
	"""

	instance_dir = Path(__file__).parent / "temp"
	for version in versions:
		instance = create_instance(instance_dir, version)
		options = instance / "minecraft" / "options.txt"

		with Popen(["prismlauncher", "--launch", instance.name], stdout=PIPE, text=True) as process:
			logger.info("Opened Minecraft instance. Please click into any options GUI to generate an options.txt file.")

			# Hold an instance open until options.txt generates
			while not options.exists():
				time.sleep(0.1)

			process.kill()
			shutil.move(options, files_dir / f"options_{version}.txt")
			logger.debug(f"Saved options.txt for {version}!")
	logger.info("Option generation complete.")
