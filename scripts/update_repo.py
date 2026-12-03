import hashlib
import json
import re
from pathlib import Path

REPO_FILE = Path("repo.json")
PACKAGES_DIR = Path("packages")
ASSETS_DIR = Path("assets")
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}

DEFAULT_SUPPORTED_OS = [
    {"minimum": "17.0", "maximum": "18.7.1"},
    {"minimum": "26.0", "maximum": "26.6.1"},
]

def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def find_previews(stem: str) -> list[str]:
    if not ASSETS_DIR.is_dir():
        return []
    key = stem.lower()
    matches = [
        p for p in sorted(ASSETS_DIR.iterdir())
        if p.is_file()
        and p.suffix.lower() in IMAGE_EXTS
        and (p.stem.lower() == key or p.stem.lower().startswith(f"{key}-"))
    ]
    return [f"assets/{p.name}" for p in matches]

def make_identifier(stem: str, used: set[str]) -> str:
    base = re.sub(r"[^a-z0-9-]+", "-", stem.lower()).strip("-") or "wallpaper"
    ident = base
    i = 2
    while ident in used:
        ident = f"{base}-{i}"
        i += 1
    used.add(ident)
    return ident

def main() -> None:
    if not REPO_FILE.exists():
        raise FileNotFoundError("Không tìm thấy repo.json")

    data = json.loads(REPO_FILE.read_text(encoding="utf-8"))
    packages = data.setdefault("packages", [])
    by_download = {pkg.get("download"): pkg for pkg in packages if pkg.get("download")}
    used_ids = {pkg.get("identifier") for pkg in packages if pkg.get("identifier")}

    for pkg in packages:
        dl = pkg.get("download", "")
        if not dl or dl.startswith(("http://", "https://")):
            continue
        file_path = Path(dl)
        if file_path.is_file():
            pkg["sha256"] = file_sha256(file_path)
            previews = find_previews(file_path.stem)
            if previews:
                pkg["screenshots"] = previews
                pkg["icon"] = previews[0]

    if PACKAGES_DIR.is_dir():
        for tendies in sorted(PACKAGES_DIR.glob("*.tendies")):
            rel_dl = f"packages/{tendies.name}"
            if rel_dl not in by_download:
                previews = find_previews(tendies.stem)
                packages.append({
                    "identifier": make_identifier(tendies.stem, used_ids),
                    "kind": "wallpaper",
                    "name": tendies.stem.replace("-", " ").replace("_", " ").title(),
                    "author": "NOTHING",
                    "version": "1.0.0",
                    "summary": f"Hình nền {tendies.name}",
                    "description": f"Hình nền {tendies.name}.\nHỗ trợ PosterBoard trên iOS.",
                    "category": "Wallpaper",
                    "tags": ["Wallpaper"],
                    "icon": previews[0] if previews else data.get("icon", "assets/icon.png"),
                    "screenshots": previews,
                    "download": rel_dl,
                    "sha256": file_sha256(tendies),
                    "supportedOS": DEFAULT_SUPPORTED_OS,
                    "featured": False,
                    "isPrivate": False,
                })

    REPO_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

if __name__ == "__main__":
    main()
