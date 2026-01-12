from pathlib import Path 



BASE_DIR = Path(__file__).resolve().parent.parent


STORAGE_DIR = BASE_DIR / "storage"
WEIGHTS_DIR = STORAGE_DIR / "weights"

WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)


STATIC_DIR = BASE_DIR / "static"

RESULTS_DIR = STATIC_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)


ASSETS_DIR = STATIC_DIR / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)


STATIC_URL_PREFIX = "/static"

def abs_path_to_url(abs_path: str | Path) -> str:
    path = Path(abs_path).resolve()

    try:
        relative = path.relative_to(STATIC_DIR.resolve())
    except ValueError:
        raise ValueError(
            f"Path {path} is outside of STATIC_DIR ({STATIC_DIR})"
        )

    return f"{STATIC_URL_PREFIX}/{relative.as_posix()}"