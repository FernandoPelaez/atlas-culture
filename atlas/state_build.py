import json

from atlas.artifacts import load_monthly, read_report, save_state
from atlas.state_training import train_state


def main() -> None:
    monthly_report = read_report()
    data = load_monthly(monthly_report)

    bundle, report = train_state(data)

    # Impide publicar modelos que incumplan el objetivo académico.
    for period in ("validacion", "prueba"):
        if report[period]["accuracy"] < 0.80:
            raise ValueError(
                f"Exactitud insuficiente en {period}."
            )

    if "fuente_sha256" in monthly_report:
        report["fuente_sha256"] = monthly_report["fuente_sha256"]

    save_state(bundle, report, monthly_report)

    summary = {
        "algoritmo": report["algoritmo"],
        "granularidad": report["granularidad"],
        "horizonte_meses": report["horizonte_meses"],
        "accuracy_validacion": report["validacion"]["accuracy"],
        "accuracy_prueba": report["prueba"]["accuracy"],
        "f1_macro": report["prueba"]["f1_macro"],
        "museos": report["museos"],
        "entidades": report["entidades"],
        "variables": report["variables_predictivas"],
    }

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
