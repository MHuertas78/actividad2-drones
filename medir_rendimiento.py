
import csv
import json
import sys
import time
import tracemalloc
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))

from common import load_instance
from exact_bb.branch_bound import branch_and_bound
from geo_heuristic.heuristic import geometric_heuristic
from metaheuristic.simulated_annealing import simulated_annealing


# Empezamos únicamente con la instancia 10.
INSTANCIAS = ["instance_20.json", "instance_25.json"]

REPETICIONES = 5
PESO_RIESGO = 1.0

CARPETA_RESULTADOS = BASE_DIR / "results"
CARPETA_RESULTADOS.mkdir(exist_ok=True)

ARCHIVO_MEDICIONES = None
ARCHIVO_SOLUCIONES = None


def ejecutar_medicion(funcion):

    tracemalloc.start()
    inicio = time.perf_counter()

    try:
        resultado = funcion()

        if resultado is None or resultado == []:
            estado = "sin_solucion"
            error = "No se encontro una solucion factible."
        else:
            estado = "correcto"
            error = ""

    except Exception as e:
        resultado = None
        estado = "error"
        error = str(e)

    tiempo = time.perf_counter() - inicio

    memoria_actual, memoria_pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    memoria_mb = memoria_pico / (1024 * 1024)

    return resultado, tiempo, memoria_mb, estado, error

def guardar_mediciones(registros):

    campos = [
        "instancia",
        "algoritmo",
        "repeticion",
        "estado",
        "tiempo_segundos",
        "memoria_pico_mb",
        "numero_soluciones",
        "error"
    ]

    with open(ARCHIVO_MEDICIONES, "w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(registros)


def guardar_soluciones(registros):

    campos = [
        "instancia",
        "algoritmo",
        "repeticion",
        "solucion",
        "distancia",
        "riesgo",
        "recargas",
        "ruta",
        "estadisticas"
    ]

    with open(ARCHIVO_SOLUCIONES, "w", newline="", encoding="utf-8-sig") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos)
        escritor.writeheader()
        escritor.writerows(registros)


def medir_instancia(nombre_instancia, mediciones, soluciones_guardadas):

    ruta = BASE_DIR / "instances" / nombre_instancia
    instancia = load_instance(ruta)

    algoritmos = {
        
        "Heuristica geometrica": lambda: geometric_heuristic(
            instancia,
            risk_weight=PESO_RIESGO
        )
    }

    print("\n" + "=" * 55)
    print("INSTANCIA:", nombre_instancia)
    print("=" * 55)

    for algoritmo, funcion in algoritmos.items():

        print("\nALGORITMO:", algoritmo)

        for repeticion in range(1, REPETICIONES + 1):

            print(f"Repeticion {repeticion}/{REPETICIONES}")

            resultado, tiempo, memoria, estado, error = ejecutar_medicion(funcion)

            lista_resultados = (
                resultado if isinstance(resultado, list)
                else [resultado] if resultado is not None
                else []
            )

            mediciones.append({
                "instancia": nombre_instancia,
                "algoritmo": algoritmo,
                "repeticion": repeticion,
                "estado": estado,
                "tiempo_segundos": round(tiempo, 6),
                "memoria_pico_mb": round(memoria, 4),
                "numero_soluciones": len(lista_resultados),
                "error": error
            })

            for numero, solucion in enumerate(lista_resultados, 1):

                if not isinstance(solucion, dict):
                    continue

                soluciones_guardadas.append({
                    "instancia": nombre_instancia,
                    "algoritmo": algoritmo,
                    "repeticion": repeticion,
                    "solucion": numero,
                    "distancia": solucion.get("distance"),
                    "riesgo": solucion.get("risk"),
                    "recargas": solucion.get("recharges"),
                    "ruta": json.dumps(solucion.get("route", [])),
                    "estadisticas": json.dumps(
                        solucion.get("statistics", {}),
                        ensure_ascii=False
                    )
                })

            print(f"  Tiempo: {tiempo:.4f} segundos")
            print(f"  Memoria pico: {memoria:.2f} MB")
            print(f"  Soluciones: {len(lista_resultados)}")
            print(f"  Estado: {estado}")

            if error:
                print("  Error:", error)

    # Simulated Annealing: una ejecución por repetición,
    # con una semilla diferente en cada una.

    algoritmo = "Simulated Annealing"
    print("\nALGORITMO:", algoritmo)

    for repeticion in range(1, REPETICIONES + 1):

        print(f"Repeticion {repeticion}/{REPETICIONES}")

        resultado, tiempo, memoria, estado, error = ejecutar_medicion(
            lambda: simulated_annealing(
                instancia,
                risk_weight=PESO_RIESGO,
                seed=41 + repeticion
            )
        )

        lista_resultados = [resultado] if resultado is not None else []

        mediciones.append({
            "instancia": nombre_instancia,
            "algoritmo": algoritmo,
            "repeticion": repeticion,
            "estado": estado,
            "tiempo_segundos": round(tiempo, 6),
            "memoria_pico_mb": round(memoria, 4),
            "numero_soluciones": len(lista_resultados),
            "error": error
        })

        for numero, solucion in enumerate(lista_resultados, 1):

            soluciones_guardadas.append({
                "instancia": nombre_instancia,
                "algoritmo": algoritmo,
                "repeticion": repeticion,
                "solucion": numero,
                "distancia": solucion.get("distance"),
                "riesgo": solucion.get("risk"),
                "recargas": solucion.get("recharges"),
                "ruta": json.dumps(solucion.get("route", [])),
                "estadisticas": json.dumps(
                    solucion.get("statistics", {}),
                    ensure_ascii=False
                )
            })

        print(f"  Tiempo: {tiempo:.4f} segundos")
        print(f"  Memoria pico: {memoria:.2f} MB")
        print(f"  Soluciones: {len(lista_resultados)}")
        print(f"  Estado: {estado}")

        if error:
            print("  Error:", error)


if __name__ == "__main__":

    for nombre_instancia in INSTANCIAS:

        mediciones = []
        soluciones_guardadas = []

        nombre_corto = Path(nombre_instancia).stem

        ARCHIVO_MEDICIONES = (
            CARPETA_RESULTADOS /
            f"mediciones_{nombre_corto}.csv"
        )

        ARCHIVO_SOLUCIONES = (
            CARPETA_RESULTADOS /
            f"soluciones_{nombre_corto}.csv"
        )

        medir_instancia(
            nombre_instancia,
            mediciones,
            soluciones_guardadas
        )

        guardar_mediciones(mediciones)
        guardar_soluciones(soluciones_guardadas)

        print("\nArchivos guardados:")
        print(ARCHIVO_MEDICIONES)
        print(ARCHIVO_SOLUCIONES)

    print("\n" + "=" * 55)
    print("EXPERIMENTACION FINALIZADA")
    print("=" * 55)