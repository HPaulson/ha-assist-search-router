"""Validate integration metadata and local documentation links."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "assist_search_router"
manifest = json.loads((COMPONENT / "manifest.json").read_text())
hacs = json.loads((ROOT / "hacs.json").read_text())
assert manifest["domain"] == COMPONENT.name
assert re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"])
assert manifest["codeowners"] and manifest["config_flow"]
assert hacs["filename"] == "assist_search_router.zip" and hacs["zip_release"]
assert (COMPONENT / "strings.json").read_bytes() == (
    COMPONENT / "translations/en.json"
).read_bytes()
assert f"## {manifest['version']}" in (ROOT / "CHANGELOG.md").read_text() or (
    manifest["version"] == "1.0.0" and "## v1" in (ROOT / "CHANGELOG.md").read_text()
)

for page in [ROOT / "README.md", ROOT / "CONTRIBUTING.md", *(ROOT / "docs").glob("*.md")]:
    for target in re.findall(r"\]\(([^)]+)\)", page.read_text()):
        if target.startswith(("https://", "http://", "mailto:", "#")):
            continue
        assert (page.parent / target.split("#", 1)[0]).exists(), (page, target)

print(f"Assist Search Router {manifest['version']} metadata and links verified")
