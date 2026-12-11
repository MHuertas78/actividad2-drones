import csv
from pathlib import Path
from collections import defaultdict
import statistics
import matplotlib.pyplot as plt

BASE = Path(__file__).parent
RESULTS = BASE / "results"
PLOTS = BASE / "plots"
PLOTS.mkdir(exist_ok=True)

INSTANCIAS = {
    10: "mediciones_instance10.csv",
    15: "mediciones_instance15.csv",
    20: "mediciones_instance_20.csv",
    25: "mediciones_instance_25.csv",
}

SOLUCIONES = {
    10: "soluciones_instance10.csv",
    15: "soluciones_instance15.csv",
    20: "soluciones_instance_20.csv",
    25: "soluciones_instance_25.csv",
}


def nombre_algoritmo(nombre):
    n = nombre.lower()
    if "branch" in n:
        return "Branch and Bound"
    if "heur" in n:
        return "Heurística geométrica"
    if "recocido" in n or "annealing" in n:
        return "Recocido simulado"
    return nombre


def leer_mediciones():
    datos = defaultdict(list)

    for n, archivo in INSTANCIAS.items():
        ruta = RESULTS / archivo

        if not ruta.exists():
            print(f"No se encuentra: {archivo}")
            continue

        with open(ruta, encoding="utf-8-sig", newline="") as f:
            lector = csv.DictReader(f)

            for fila in lector:
                algoritmo = nombre_algoritmo(fila["algoritmo"])
                estado = fila["estado"].strip().lower()

                datos[(n, algoritmo)].append({
                    "estado": estado,
                    "tiempo": float(fila["tiempo_segundos"]),
                    "memoria": float(fila["memoria_pico_mb"])
                })

    return datos


def medias(datos, campo):
    resultado = {}

    for clave, filas in datos.items():
        valores = [f[campo] for f in filas]
        resultado[clave] = statistics.mean(valores)

    return resultado


def grafica_rendimiento(datos, campo, titulo, ylabel, archivo):
    algoritmos = [
        "Branch and Bound",
        "Heurística geométrica",
        "Recocido simulado"
    ]

    plt.figure(figsize=(9, 5.5))

    for algoritmo in algoritmos:
        xs = []
        ys = []
        fallidos_x = []
        fallidos_y = []

        for n in INSTANCIAS:
            filas = datos.get((n, algoritmo), [])
            if not filas:
                continue

            valores_ok = [
                f[campo] for f in filas
                if f["estado"] == "correcto"
            ]
            valores_fallidos = [
                f[campo] for f in filas
                if f["estado"] != "correcto"
            ]

            if valores_ok:
                xs.append(n)
                ys.append(statistics.mean(valores_ok))

            if valores_fallidos:
                fallidos_x.append(n)
                fallidos_y.append(statistics.mean(valores_fallidos))

        if xs:
            plt.plot(xs, ys, marker="o", linewidth=2, label=algoritmo)

        if fallidos_x:
            plt.scatter(
                fallidos_x,
                fallidos_y,
                marker="x",
                s=85,
                label=f"{algoritmo} (sin solución)"
            )

    plt.yscale("log")
    plt.xticks([10, 15, 20, 25])
    plt.xlabel("Número de destinos (N)")
    plt.ylabel(ylabel)
    plt.title(titulo)
    plt.grid(True, which="both", linestyle="--", alpha=0.4)
    plt.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(PLOTS / archivo, dpi=300)
    plt.close()


def leer_soluciones():
    soluciones = []

    for n, archivo in SOLUCIONES.items():
        ruta = RESULTS / archivo

        if not ruta.exists():
            print(f"No se encuentra: {archivo}")
            continue

        with open(ruta, encoding="utf-8-sig", newline="") as f:
            lector = csv.DictReader(f)

            for fila in lector:
                try:
                    soluciones.append({
                        "n": n,
                        "algoritmo": nombre_algoritmo(fila["algoritmo"]),
                        "distancia": float(fila["distancia"]),
                        "riesgo": float(fila["riesgo"]),
                        "recargas": int(float(fila["recargas"]))
                    })
                except (KeyError, ValueError):
                    continue

    return soluciones


def grafica_objetivos(soluciones):
    if not soluciones:
        print("No hay soluciones para representar.")
        return

    plt.figure(figsize=(9, 5.5))

    for algoritmo in [
        "Branch and Bound",
        "Heurística geométrica",
        "Recocido simulado"
    ]:
        filas = [s for s in soluciones if s["algoritmo"] == algoritmo]

        if filas:
            plt.scatter(
                [s["distancia"] for s in filas],
                [s["riesgo"] for s in filas],
                s=65,
                alpha=0.75,
                label=algoritmo
            )

    plt.xlabel("Distancia total")
    plt.ylabel("Riesgo acumulado")
    plt.title("Comparación de las soluciones: distancia y riesgo")
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOTS / "objetivos_distancia_riesgo.png", dpi=300)
    plt.close()


def grafica_recargas(soluciones):
    if not soluciones:
        return

    resumen = defaultdict(list)

    for s in soluciones:
        resumen[(s["n"], s["algoritmo"])].append(s["recargas"])

    algoritmos = [
        "Branch and Bound",
        "Heurística geométrica",
        "Recocido simulado"
    ]

    plt.figure(figsize=(9, 5.5))

    for algoritmo in algoritmos:
        xs = []
        ys = []

        for n in INSTANCIAS:
            valores = resumen.get((n, algoritmo), [])
            if valores:
                xs.append(n)
                ys.append(statistics.mean(valores))

        if xs:
            plt.plot(xs, ys, marker="o", linewidth=2, label=algoritmo)

    plt.xticks([10, 15, 20, 25])
    plt.xlabel("Número de destinos (N)")
    plt.ylabel("Número de recargas")
    plt.title("Número medio de recargas por algoritmo")
    plt.grid(True, linestyle="--", alpha=0.4)
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOTS / "recargas_por_instancia.png", dpi=300)
    plt.close()


def main():
    datos = leer_mediciones()

    grafica_rendimiento(
        datos, "tiempo",
        "Tiempo de ejecución según el tamaño de la instancia",
        "Tiempo medio (segundos)",
        "tiempo_ejecucion.png"
    )

    grafica_rendimiento(
        datos, "memoria",
        "Memoria máxima según el tamaño de la instancia",
        "Memoria media (MB)",
        "memoria_maxima.png"
    )

    soluciones = leer_soluciones()
    grafica_objetivos(soluciones)
    grafica_recargas(soluciones)

    print("\nGráficas generadas en la carpeta plots:")
    for archivo in sorted(PLOTS.glob("*.png")):
        print(" -", archivo.name)


if __name__ == "__main__":
    main()
