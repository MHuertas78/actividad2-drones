
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from common import load_instance, edge_cost, is_valid_edge


def dominates(a, b):
    """Comprueba si una solución domina a otra."""
    return (
        a["distance"] <= b["distance"]
        and a["risk"] <= b["risk"]
        and a["recharges"] <= b["recharges"]
        and (
            a["distance"] < b["distance"]
            or a["risk"] < b["risk"]
            or a["recharges"] < b["recharges"]
        )
    )


def geometric_heuristic(instance, risk_weight=1.0):
    """
    Construye una ruta mediante una heurística geométrica voraz.

    Selecciona destinos teniendo en cuenta distancia y riesgo,
    comprueba la visibilidad y gestiona las recargas.
    """

    vertices = {v["id"]: v for v in instance["vertices"]}
    no_fly = instance["no_fly"]

    hub = next(
        v["id"] for v in instance["vertices"]
        if v["type"] == "hub"
    )

    deliveries = {
        v["id"] for v in instance["vertices"]
        if v["type"] == "delivery"
    }

    stations = {
        v["id"] for v in instance["vertices"]
        if v["type"] == "recharge"
    }

    capacity = instance["battery_capacity"]
    recharge_amount = instance["recharge_amount"]

    edges = {}

    # Construcción del grafo de visibilidad.
    for a in vertices.values():
        for b in vertices.values():

            if a["id"] == b["id"]:
                continue

            if is_valid_edge(a, b, no_fly):
                edges[(a["id"], b["id"])] = edge_cost(
                    a, b, no_fly
                )

    current = hub
    battery = capacity
    remaining = set(deliveries)

    route = [hub]

    total_distance = 0.0
    total_risk = 0.0
    recharges = 0

    max_steps = len(deliveries) * 10 + 100
    steps = 0

    while remaining and steps < max_steps:

        steps += 1
        candidates = []

        # Evaluar destinos pendientes.
        for destination in remaining:

            edge = edges.get((current, destination))

            if edge is None:
                continue

            if edge["consumption"] > battery:
                continue

            battery_after = battery - edge["consumption"]

            other_remaining = remaining - {destination}

            # Comprobar que después del destino existe
            # una continuación energéticamente posible.
            if other_remaining:
                safe = any(
                    station != destination
                    and (destination, station) in edges
                    and edges[(destination, station)]["consumption"]
                    <= battery_after
                    for station in stations
                )
            else:
                safe = (
                    (destination, hub) in edges
                    and edges[(destination, hub)]["consumption"]
                    <= battery_after
                ) or any(
                    (destination, station) in edges
                    and edges[(destination, station)]["consumption"]
                    <= battery_after
                    for station in stations
                )

            if not safe:
                continue

            score = (
                edge["distance"]
                + risk_weight * edge["risk"]
            )

            candidates.append(
                (score, destination, edge)
            )

        if candidates:

            candidates.sort(key=lambda item: item[0])

            _, destination, edge = candidates[0]

            route.append(destination)

            battery -= edge["consumption"]
            total_distance += edge["distance"]
            total_risk += edge["risk"]

            remaining.remove(destination)
            current = destination

            continue

        # Si no hay destinos factibles, buscar una estación.
        station_candidates = []

        for station in stations:

            edge = edges.get((current, station))

            if edge is None:
                continue

            if edge["consumption"] > battery:
                continue

            battery_after = battery - edge["consumption"]

            # Evitar ir a una estación desde la que no se
            # pueda continuar hacia ningún destino pendiente.
            possible = any(
                (station, destination) in edges
                and edges[(station, destination)]["consumption"]
                <= capacity
                for destination in remaining
            )

            if not remaining:
                possible = (
                    (station, hub) in edges
                    and edges[(station, hub)]["consumption"]
                    <= capacity
                )

            if possible:
                score = (
                    edge["distance"]
                    + risk_weight * edge["risk"]
                )

                station_candidates.append(
                    (score, station, edge, battery_after)
                )

        if not station_candidates:
            print("No se ha encontrado una continuación factible.")
            return None

        station_candidates.sort(key=lambda item: item[0])

        _, station, edge, battery = station_candidates[0]

        route.append(station)

        total_distance += edge["distance"]
        total_risk += edge["risk"]

        current = station

        # Recargar hasta alcanzar la capacidad máxima.
        while battery < capacity:

            new_battery = min(
                capacity,
                battery + recharge_amount
            )

            if new_battery <= battery:
                break

            battery = new_battery
            recharges += 1
            route.append(station)

    if remaining:
        print("No se han podido visitar todos los destinos.")
        return None

    # Regreso al hub.
    return_edge = edges.get((current, hub))

    if return_edge is None or return_edge["consumption"] > battery:

        # Buscar una estación para poder regresar.
        possible_stations = []

        for station in stations:

            edge = edges.get((current, station))

            if edge is None or edge["consumption"] > battery:
                continue

            final_edge = edges.get((station, hub))

            if final_edge is None:
                continue

            if final_edge["consumption"] <= capacity:
                possible_stations.append(
                    (edge["distance"], station, edge)
                )

        if not possible_stations:
            print("No se puede regresar al hub.")
            return None

        possible_stations.sort(key=lambda item: item[0])

        _, station, edge = possible_stations[0]

        route.append(station)
        total_distance += edge["distance"]
        total_risk += edge["risk"]

        battery -= edge["consumption"]
        current = station

        while battery < capacity:
            battery = min(
                capacity,
                battery + recharge_amount
            )
            recharges += 1
            route.append(station)

        return_edge = edges.get((current, hub))

    if return_edge is None or return_edge["consumption"] > battery:
        print("Batería insuficiente para regresar al hub.")
        return None

    route.append(hub)

    total_distance += return_edge["distance"]
    total_risk += return_edge["risk"]

    battery -= return_edge["consumption"]

    return {
        "route": route,
        "distance": total_distance,
        "risk": total_risk,
        "recharges": recharges,
        "final_battery": battery
    }

def get_pareto_solutions(solutions):
    """Devuelve las soluciones no dominadas y elimina duplicados."""

    pareto = []

    for solution in solutions:

        duplicate = any(
            old["distance"] == solution["distance"]
            and old["risk"] == solution["risk"]
            and old["recharges"] == solution["recharges"]
            and old["route"] == solution["route"]
            for old in pareto
        )

        if duplicate:
            continue

        if any(
            dominates(old, solution)
            for old in pareto
        ):
            continue

        pareto = [
            old for old in pareto
            if not dominates(solution, old)
        ]

        pareto.append(solution)

    return pareto

if __name__ == "__main__":

    instance = load_instance("instances/instance_10.json")

    solutions = []

    for weight in [0.0, 1.0, 5.0]:

        result = geometric_heuristic(instance, risk_weight=weight)

        if result is not None:
            result["weight"] = weight
            solutions.append(result)

    pareto = get_pareto_solutions(solutions)

    print("\n--- RESULTADOS HEURISTICA GEOMETRICA ---")
    print("Intentos:", len(solutions))
    print("Soluciones Pareto:", len(pareto))

    for i, solution in enumerate(pareto, 1):

        print(f"\nSolucion {i}")
        print("Peso del riesgo:", solution["weight"])
        print("Ruta:", solution["route"])
        print("Distancia:", round(solution["distance"], 2))
        print("Riesgo:", round(solution["risk"], 2))
        print("Recargas:", solution["recharges"])
       
