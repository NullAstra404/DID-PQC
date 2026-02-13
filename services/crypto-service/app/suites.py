import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional


def _try_load(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if "suites" not in data or not isinstance(data["suites"], list):
        raise ValueError(f"El JSON en {path} no contiene un arreglo 'suites' válido.")
    return data


def find_repo_root(start: Path) -> Optional[Path]:
    cur = start.resolve()
    for _ in range(12):
        if (cur / "common" / "suites.json").exists():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    return None


def load_suites() -> Dict[str, Any]:
    # 1) Override explícito por variable de entorno
    env_path = os.getenv("SUITES_PATH")
    if env_path:
        p = Path(env_path).expanduser().resolve()
        data = _try_load(p)
        if data is None:
            raise FileNotFoundError(f"SUITES_PATH está definido pero no existe: {p}")
        return data

    # 2) Estructura actual del repo: repo_root/common/suites.json
    root = find_repo_root(Path(__file__).parent)
    if root:
        data = _try_load(root / "common" / "suites.json")
        if data is not None:
            return data

    # 3) Fallback local (por si empaquetas el servicio)
    here = Path(__file__).parent.resolve()
    for p in [here / "suites.json", here / "common" / "suites.json", here.parent / "common" / "suites.json"]:
        data = _try_load(p)
        if data is not None:
            return data

    raise FileNotFoundError(
        "No se encontró suites.json.\n"
        "- Estructura esperada: repo_root/common/suites.json\n"
        "- O define SUITES_PATH=/ruta/a/suites.json\n"
        "- O coloca suites.json en app/suites.json"
    )


def get_available_suites(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    suites = data.get("suites", [])
    return [s for s in suites if s.get("available") is True]

