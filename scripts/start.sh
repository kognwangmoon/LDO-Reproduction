#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C.UTF-8 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1
root="$(cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$root"
if [[ -f configs/local.env ]]; then
    source <(sed 's/\r$//' configs/local.env)
fi
mode=${1:-test}
case "$mode" in
    test|full|watch) ;;
    *) echo 'Usage: bash scripts/start.sh test|full|watch'; exit 2 ;;
esac
if [[ -z "${LDO_PYTHON:-}" ]]; then
    for py in "$HOME"/{miniconda3,miniforge3,anaconda3,.conda}/envs/sky130_repro_cpu/bin/python; do
        if [[ -x "$py" ]]; then LDO_PYTHON="$py"; break; fi
    done
fi
if [[ -z "${LDO_PYTHON:-}" && "${CONDA_DEFAULT_ENV:-}" == sky130_repro_cpu ]]; then
    LDO_PYTHON="$(command -v python)"
fi
if [[ ! -x "${LDO_PYTHON:-}" ]]; then
    echo '未找到 CPU 环境。请按 env/README.md 配置 LDO_PYTHON。'; exit 1
fi
export LDO_PDK LDO_RESULTS_ROOT
export PATH="$(dirname "$LDO_PYTHON"):$PATH"
exec "$LDO_PYTHON" -B -u scripts/run.py "$mode"
