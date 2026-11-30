"""Evaluate archived Paraguay scenarios. Run with the backend scientific Python."""
import csv
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import mean

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/scripts"))
import simulador as model

DATA = ROOT / "public/data"
DAY = timedelta(days=1)
HORIZONS = (7, 14, 30)


def dated_rows(filename, field, fmt, delimiter=","):
    with (DATA / filename).open(encoding="utf-8-sig", newline="") as stream:
        rows = {}
        for row in csv.DictReader(stream, delimiter=delimiter):
            day = datetime.strptime(row[field], fmt).date()
            if day in rows:
                raise ValueError(f"Duplicate date {day} in {filename}")
            rows[day] = row
        return rows


def forecast(cut, fit, registry, vaccinations):
    # The R fit looks forward 14 days. Leave 30 days before the evaluation
    # origin, propagate the state, then anchor measured beds on the origin.
    end = cut - 30 * DAY
    window = [fit[end - i * DAY] for i in range(7)]
    def fitted(key):
        return mean(float(row[key]) for row in window)

    fractions = model.Fracciones(*(fitted(k) for k in ("lamif", "lamhu", "lamhf", "lamuf")))
    state = [float(fit[end][k]) for k in ("S", "E", "I", "R", "H", "U", "F", "O")]
    rt = fitted("numero_reproductivo")
    def advance(initial, origin):
        previous = [vaccinations[origin - i * DAY] for i in range(7)]
        doses = mean(float(row["Inmunizado_diario"]) + float(row["Booster_diario"]) for row in previous)
        return model.integrar(initial, [rt, rt], 5000, max(0, doses), fitted("lamih"), fractions)

    state = advance(state, end)[30].copy()
    observed = registry[cut]
    ward, icu = (float(observed[k]) for k in ("Internados Generales", "Internados UTI"))
    delta = ward + icu - state[4] - state[5]
    from_infectious = min(delta, state[2])
    state[2] -= from_infectious
    state[0] -= delta - from_infectious
    state[4:6] = ward, icu
    return advance(state, cut)


def score(cut, path, registry, horizon):
    observed = [registry[cut + i * DAY] for i in range(1, horizon + 1)]
    result = {}
    for name, field, column in (("sala", "Internados Generales", 4), ("uci", "Internados UTI", 5)):
        if not all(row[field].strip() for row in observed):
            for suffix in ("", "_ref", "_dia_pico"):
                result[name + suffix] = None
            continue
        actual = np.array([int(row[field]) for row in observed])
        predicted = path[1:horizon + 1, column]
        result[name] = np.mean(abs(predicted - actual))
        result[name + "_ref"] = np.mean(abs(int(registry[cut][field]) - actual))
        # First maximum within the window, including peaks at the boundaries.
        result[name + "_dia_pico"] = abs(int(np.argmax(predicted)) - int(np.argmax(actual)))
    prior = [registry[cut - i * DAY]["Fallecidos"] for i in range(7)]
    result["muertes"] = result["muertes_ref"] = None
    if all(row["Fallecidos"].strip() for row in observed) and all(prior):
        deaths = sum(int(row["Fallecidos"]) for row in observed)
        reference = mean(map(int, prior)) * horizon
        result["muertes"] = abs(path[horizon, 6] - path[0, 6] - deaths)
        result["muertes_ref"] = abs(reference - deaths)
    return result


def main():
    fit = dated_rows("sim_SEIRHUF.csv", "date", "%Y-%m-%d")
    registry = dated_rows("REGISTRO DIARIO_Datos completos_data.csv", "Fecha", "%d/%m/%Y", ";")
    vaccinations = dated_rows("Inmunizado_diarios.csv", "Fecha", "%Y-%m-%d")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    by_horizon = {h: [] for h in HORIZONS}
    for year in (2021, 2022):
        for month in range(1, 13):
            cut = date(year, month, 1)
            path = forecast(cut, fit, registry, vaccinations)
            for horizon in HORIZONS:
                metrics = score(cut, path, registry, horizon)
                if not by_horizon[7] and horizon == 7:
                    writer.writerow(["corte", "dias", *metrics])
                writer.writerow([cut, horizon, *(round(x, 2) if x is not None else "" for x in metrics.values())])
                by_horizon[horizon].append(metrics)
    for horizon, rows in by_horizon.items():
        samples = [[row[k] for row in rows if row[k] is not None] for k in rows[0]]
        writer.writerow(["MEDIA", horizon, *(round(mean(s), 2) if s else "" for s in samples)])
        writer.writerow(["N", horizon, *(len(s) for s in samples)])


if __name__ == "__main__":
    main()
