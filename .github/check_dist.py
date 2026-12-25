"""Match both distribution payloads to the checkout before uploading them."""

import tarfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path


def check() -> None:
    """Require one matching source archive and wheel for this project version."""
    project = tomllib.loads(Path("pyproject.toml").read_text())["project"]
    stem = f"{project['name']}-{project['version']}"
    source = Path("dist", f"{stem}.tar.gz")
    wheel = Path("dist", f"{stem}-py3-none-any.whl")
    if set(Path("dist").iterdir()) != {source, wheel}:
        raise SystemExit(f"Expected only {source} and {wheel} in dist/")

    with tarfile.open(source) as archive, zipfile.ZipFile(wheel) as package:

        def read_source(name: str) -> bytes:
            member = archive.extractfile(f"{stem}/{name}")
            if member is None:
                raise SystemExit(f"Expected a file in {source}: {name}")
            return member.read()

        info = f"{stem}.dist-info"
        for data in (read_source("PKG-INFO"), package.read(f"{info}/METADATA")):
            metadata = BytesParser().parsebytes(data)
            if (metadata["Name"], metadata["Version"]) != (
                project["name"],
                project["version"],
            ):
                raise SystemExit(f"Distribution metadata must match {stem}")
            if metadata.get_payload(decode=True) != Path("README.md").read_bytes():
                raise SystemExit("The packaged description differs from README.md")

        if read_source("README.md") != Path("README.md").read_bytes():
            raise SystemExit("Stale README.md in source archive")
        if not (
            read_source("LICENSE")
            == Path("LICENSE").read_bytes()
            == package.read(f"{info}/licenses/LICENSE")
        ):
            raise SystemExit("Packaged license differs from LICENSE")
        root = Path("src/proseprobe")
        for path in [*root.rglob("*.py"), root / "py.typed"]:
            if not (
                read_source(path.as_posix())
                == path.read_bytes()
                == package.read(path.relative_to("src").as_posix())
            ):
                raise SystemExit(f"Stale package file: {path}")


if __name__ == "__main__":
    check()
