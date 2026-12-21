"""Print what Home Assistant and the integrations used in tests require."""

from importlib.metadata import requires
from importlib.util import find_spec
import json
from pathlib import Path

INTEGRATIONS = (
    "bluetooth",
    "file_upload",
    "hassio",
    "homeassistant_connect_zbt2",
    "homeassistant_hardware",
    "http",
    "light",
    "repairs",
    "usb",
    "zha",
)


def main() -> None:
    """Print one requirement per line."""
    spec = find_spec("homeassistant")
    assert spec
    assert spec.submodule_search_locations
    components = Path(spec.submodule_search_locations[0]) / "components"
    lines = set(requires("homeassistant") or [])
    for integration in INTEGRATIONS:
        manifest = json.loads((components / integration / "manifest.json").read_text())
        lines.update(manifest.get("requirements", []))
    print("\n".join(sorted(lines)))


if __name__ == "__main__":
    main()
