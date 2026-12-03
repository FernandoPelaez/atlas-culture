from pathlib import Path

# Rutas de datos y artefactos del proyecto.
ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "raw" / "f68304f4-844b-41c0-bde5-cf22a4b2e4c1.csv"

ARTIFACTS = ROOT / "artifacts"
MONTHLY = ARTIFACTS / "mensual.csv"
MODEL = ARTIFACTS / "modelo.pkl"
REPORT = ARTIFACTS / "evaluacion.json"
STATE_MODEL = ARTIFACTS / "modelo_estatal.pkl"
STATE_REPORT = ARTIFACTS / "evaluacion_estatal.json"

# Variables de referencia para el procesamiento y la clasificación.
MONTHS = (
    "enero", "febrero", "marzo", "abril",
    "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre",
)

LEVELS = ("Baja", "Media", "Alta")

# Parámetros de entrenamiento y separación cronológica.
SEED = 42
TRAIN_END = "2022-09"
VALID_END = "2024-09"
MIN_MONTHS = 24
