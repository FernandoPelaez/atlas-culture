import json

from atlas.artifacts import digest, save
from atlas.config import SOURCE
from atlas.processing import process
from atlas.source import read_source
from atlas.training import train


def main() -> None:
    data, audit = process(read_source())
    bundle, report = train(data)

    # Registra la huella del CSV para garantizar la trazabilidad del entrenamiento.
    report.update({
        "datos": audit,
        "fuente_sha256": digest(SOURCE.read_bytes()),
    })

    save(data, bundle, report)

    summary = {
        "algoritmo": report["algoritmo"],
        "accuracy": report["prueba"]["accuracy"],
        "f1_macro": report["prueba"]["f1_macro"],
        "datos": audit,
    }

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()