"""Vérifie que les dépendances de requirements.txt sont installées.

Utilisé par Electron au lancement. Imprime un JSON sur stdout :
    {"python": "3.14.0", "missing": ["faster-whisper", ...]}
"""

import json
import re
import sys
from importlib import metadata
from pathlib import Path

REQUIREMENTS = Path(__file__).parent / "requirements.txt"


def main():
    missing = []
    for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "-")):
            continue
        # « uvicorn[standard]>=0.30.0 » → « uvicorn »
        name = re.split(r"[\[<>=!~;]", line, maxsplit=1)[0].strip()
        if not name:
            continue
        try:
            metadata.version(name)
        except metadata.PackageNotFoundError:
            missing.append(name)
    print(json.dumps({"python": sys.version.split()[0], "missing": missing}))


if __name__ == "__main__":
    main()
