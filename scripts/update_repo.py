import hashlib
import json
from pathlib import Path

REPO_FILE = Path("repo.json")
PACKAGES_DIR = Path("packages")

def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def main() -> None:
    if not REPO_FILE.exists():
        raise FileNotFoundError("Không tìm thấy repo.json")

    data = json.loads(REPO_FILE.read_text(encoding="utf-8"))
    packages = data.setdefault("packages", [])
    by_url = {pkg.get("url"): pkg for pkg in packages if pkg.get("url")}

    # 1. Cập nhật size & sha256 cho các gói đã khai báo
    for pkg in packages:
        url = pkg.get("url", "")
        if not url or url.startswith(("http://", "https://")):
            continue
        file_path = Path(url)
        if file_path.is_file():
            pkg["size"] = file_path.stat().st_size
            pkg["sha256"] = file_sha256(file_path)

    # 2. Tự thêm file .tendies mới trong packages/ nếu chưa có trong repo.json
    if PACKAGES_DIR.is_dir():
        for tendies in sorted(PACKAGES_DIR.glob("*.tendies")):
            rel_url = f"packages/{tendies.name}"
            if rel_url not in by_url:
                packages.append({
                    "name": tendies.stem.replace("-", " ").replace("_", " ").title(),
                    "kind": "wallpaper",
                    "version": "1.0.0",
                    "author": data.get("author", "3105nothing"),
                    "description": f"Wallpaper {tendies.name}",
                    "icon": data.get("icon", "assets/icon.png"),
                    "screenshots": [],
                    "url": rel_url,
                    "size": tendies.stat().st_size,
                    "sha256": file_sha256(tendies),
                })

    REPO_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

if __name__ == "__main__":
    main()
