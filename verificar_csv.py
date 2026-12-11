
import csv
import json
import sys
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))

from common import load_instance, is_valid_edge, edge_cost


def verificar_solucion(instance, route):

    vertices = {v["id"]: v for v in instance["vertices"]}
    no_fly = instance["no_fly"]

    hub = next(
        v["id"] for v in instance["vertices"]
        if v["type"] == "hub"
    )

    if not route or route[0] != hub or route[-1] != hub:
        raise ValueError("La ruta no empieza y termina en el hub")

    capacity = instance["battery_capacity"]
    recharge_amount = instance["recharge_amount"]

    battery = capacity
    distance_total = 0.0
    risk_total = 0.0
    recharges = 0

    for i in range(len(route) - 1):

        origen = route[i]
        destino = route[i + 1]

        if origen not in vertices or destino not in vertices:
            raise ValueError("La ruta contiene un vertice inexistente")

        if origen == destino:

            if vertices[origen]["type"] != "recharge":
                raise ValueError("Recarga en un vertice que no es estacion")

            battery = min(capacity, battery + recharge_amount)
            recharges += 1

        else:

            a = vertices[origen]
            b = vertices[destino]

            if not is_valid_edge(a, b, no_fly):
                raise ValueError(
                    f"Arista no valida: {origen} -> {destino}"
                )

            cost = edge_cost(a, b, no_fly)

            if cost["consumption"] > battery + 1e-9:
                raise ValueError(
                    f"Bateria insuficiente: {origen} -> {destino}"
                )

            battery -= cost["consumption"]
            distance_total += cost["distance"]
            risk_total += cost["risk"]

    destinos = [
        v["id"] for v in instance["vertices"]
        if v["type"] == "delivery"
    ]

    visitas = Counter(route[1:-1])

    for destino in destinos:
        if visitas[destino] != 1:
            raise ValueError(
                f"Destino {destino}: aparece {visitas[destino]} veces"
            )

    # No permitir visitas a destinos inexistentes.
    for nodo in route[1:-1]:
        if vertices[nodo]["type"] == "delivery" and nodo not in destinos:
            raise ValueError(f"Destino desconocido: {nodo}")

    return {
        "distance": distance_total,
        "risk": risk_total,
        "recharges": recharges,
        "final_battery": battery
    }



def main():

    carpeta = BASE_DIR / "results"

    equivalencias = {
        "soluciones_instance10.csv": "instance_10",
        "soluciones_instance15.csv": "instance_15",
        "soluciones_instance_20.csv": "instance_20",
        "soluciones_instance_25.csv": "instance_25"
    }

    archivos = [
        carpeta / nombre
        for nombre in equivalencias
        if (carpeta / nombre).exists()
    ]

    if not archivos:
        print("No se encontraron archivos de soluciones.")
        return

    total = 0
    correctas = 0
    errores = 0

    print("\n--- VERIFICACION DE SOLUCIONES ---")

    for archivo in archivos:

        nombre_instancia = equivalencias[archivo.name]

        ruta_instancia = (
            BASE_DIR / "instances" / f"{nombre_instancia}.json"
        )

        if not ruta_instancia.exists():
            print(f"\nNo existe la instancia: {ruta_instancia.name}")
            continue

        instance = load_instance(ruta_instancia)

        print(f"\nINSTANCIA: {nombre_instancia}")

        with open(archivo, newline="", encoding="utf-8-sig") as f:

            lector = csv.DictReader(f)

            for fila in lector:

                total += 1

                try:

                    route = json.loads(fila["ruta"])

                    resultado = verificar_solucion(instance, route)

                    distancia_csv = float(fila["distancia"])
                    riesgo_csv = float(fila["riesgo"])
                    recargas_csv = int(fila["recargas"])

                    if abs(resultado["distance"] - distancia_csv) > 0.01:
                        raise ValueError("La distancia no coincide con el CSV")

                    if abs(resultado["risk"] - riesgo_csv) > 0.01:
                        raise ValueError("El riesgo no coincide con el CSV")

                    if resultado["recharges"] != recargas_csv:
                        raise ValueError("Las recargas no coinciden con el CSV")

                    correctas += 1

                    print(
                        f"OK | {fila['algoritmo']} | "
                        f"Repeticion {fila['repeticion']} | "
                        f"Distancia {resultado['distance']:.2f} | "
                        f"Riesgo {resultado['risk']:.2f} | "
                        f"Recargas {resultado['recharges']}"
                    )

                except Exception as e:

                    errores += 1

                    print(
                        f"ERROR | {fila['algoritmo']} | "
                        f"Repeticion {fila['repeticion']} | {e}"
                    )

    print("\n--- RESUMEN FINAL ---")
    print("Soluciones examinadas:", total)
    print("Soluciones correctas:", correctas)
    print("Soluciones con errores:", errores)

    if total > 0 and errores == 0:
        print("Todas las soluciones verificadas correctamente.")


if __name__ == "__main__":
    main()