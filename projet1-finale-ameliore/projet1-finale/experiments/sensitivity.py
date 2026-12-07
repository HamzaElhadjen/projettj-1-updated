"""Point d'entrée indépendant pour lancer l'étude de sensibilité complète."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from experiments.run_experiments import SENSITIVITY_PROBLEMS, run_sensitivity


if __name__ == "__main__":
    run_sensitivity(SENSITIVITY_PROBLEMS, list(range(1001, 1031)), 2400, 30)
