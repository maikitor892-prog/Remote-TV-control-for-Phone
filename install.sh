#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
python_bin="${PYTHON:-python3}"
if command -v python3.12 >/dev/null && [ -z "${PYTHON:-}" ]; then python_bin=python3.12; fi
"$python_bin" -c 'import sys; assert sys.version_info >= (3,12), "Instala Python 3.12"'
node -e 'if (+process.versions.node.split(".")[0]<22) throw Error("Instala Node.js 24 LTS")'
"$python_bin" -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
(cd frontend && npm ci && npm run build)
echo "Instalación terminada. Ejecuta ./start.sh"
