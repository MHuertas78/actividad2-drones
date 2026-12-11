
import sys
import math
import random
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from common import load_instance, edge_cost, is_valid_edge
from geo_heuristic.heuristic import geometric_heuristic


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


def get_pareto_solutions(solutions):
    """Obtiene las soluciones no dominadas y elimina duplicados."""

    pareto = []

    for solution in solutions:

        duplicate = any(
            old["route"] == solution["route"]
            and old["distance"] == solution["distance"]
            and old["risk"] == solution["risk"]
            and old["recharges"] == solution["recharges"]
            for old in pareto
        )

        if duplicate:
            continue

        if any(dominates(old, solution) for old in pareto):
            continue

        pareto = [
            old for old in pareto
            if not dominates(solution, old)
        ]

        pareto.append(solution)

    return pareto


def build_complete_route(instance, destinations, edges):
    """Construye una ruta con estaciones y recargas."""

    vertices = {
        v["id"]: v for v in instance["vertices"]
    }

    hub = next(
        v["id"] for v in instance["vertices"]
        if v["type"] == "hub"
    )

    stations = [
        v["id"] for v in instance["vertices"]
        if v["type"] == "recharge"
    ]

    capacity = instance["battery_capacity"]
    recharge_amount = instance["recharge_amount"]

    route = [hub]
    current = hub
    battery = capacity

    total_distance = 0.0
    total_risk = 0.0
    recharges = 0

    for destination in destinations:

        edge = edges.get((current, destination))

        if edge is None or edge["consumption"] > battery:

            candidates = []

            for station in stations:

                station_edge = edges.get((current, station))
                next_edge = edges.get((station, destination))

                if station_edge is None or next_edge is None:
                    continue

                if station_edge["consumption"] > battery:
                    continue

                if next_edge["consumption"] > capacity:
                    continue

                candidates.append(
                    (
                        station_edge["distance"],
                        station,
                        station_edge
                    )
                )

            if not candidates:
                return None

            candidates.sort(key=lambda item: item[0])

            _, station, station_edge = candidates[0]

            route.append(station)

            battery -= station_edge["consumption"]
            total_distance += station_edge["distance"]
            total_risk += station_edge["risk"]

            current = station

            while battery < capacity:

                new_battery = min(
                    capacity,
                    battery + recharge_amount
                )

                if new_battery <= battery:
                    return None

                battery = new_battery
                recharges += 1
                route.append(station)

            edge = edges.get((current, destination))

        if edge is None or edge["consumption"] > battery:
            return None

        route.append(destination)

        battery -= edge["consumption"]
        total_distance += edge["distance"]
        total_risk += edge["risk"]

        current = destination

    # Regreso al hub.
    return_edge = edges.get((current, hub))

    if return_edge is None or return_edge["consumption"] > battery:

        candidates = []

        for station in stations:

            station_edge = edges.get((current, station))
            final_edge = edges.get((station, hub))

            if station_edge is None or final_edge is None:
                continue

            if station_edge["consumption"] > battery:
                continue

            if final_edge["consumption"] > capacity:
                continue

            candidates.append(
                (
                    station_edge["distance"],
                    station,
                    station_edge
                )
            )

        if not candidates:
            return None

        candidates.sort(key=lambda item: item[0])

        _, station, station_edge = candidates[0]

        route.append(station)

        battery -= station_edge["consumption"]
        total_distance += station_edge["distance"]
        total_risk += station_edge["risk"]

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
        return None

    route.append(hub)

    battery -= return_edge["consumption"]
    total_distance += return_edge["distance"]
    total_risk += return_edge["risk"]

    return {
        "route": route,
        "distance": total_distance,
        "risk": total_risk,
        "recharges": recharges,
        "final_battery": battery
    }



def simulated_annealing(
    instance,
    initial_temperature=1000.0,
    cooling_rate=0.98,
    minimum_temperature=0.1,
    iterations=100,
    risk_weight=1.0,
    seed=42
):
    """Optimiza una ruta mediante Simulated Annealing."""

    random.seed(seed)

    vertices = instance["vertices"]

    deliveries = [
        v["id"] for v in vertices
        if v["type"] == "delivery"
    ]

    # Preparar el grafo de visibilidad.
    edges = {}

    for a in vertices:
        for b in vertices:
            if a["id"] == b["id"]:
                continue

            if is_valid_edge(a, b, instance["no_fly"]):
                edges[(a["id"], b["id"])] = edge_cost(
                    a, b, instance["no_fly"]
                )

    # Solución inicial.
    initial = geometric_heuristic(
        instance,
        risk_weight=risk_weight
    )

    if initial is None:
        return None

    current = initial.copy()
    best = current.copy()

    delivery_ids = set(deliveries)

    current_destinations = [
        vertex for vertex in current["route"]
        if vertex in delivery_ids
    ]

    def score(solution):
        return (
            solution["distance"]
            + risk_weight * solution["risk"]
            + 10 * solution["recharges"]
        )

    # Contadores de funcionamiento.
    generated = 0
    feasible = 0
    accepted = 0
    improvements = 0

    temperature = initial_temperature

    while temperature > minimum_temperature:

        for _ in range(iterations):

            generated += 1

            neighbor_destinations = current_destinations.copy()

            i, j = random.sample(
                range(len(neighbor_destinations)), 2
            )

            neighbor_destinations[i], neighbor_destinations[j] = (
                neighbor_destinations[j],
                neighbor_destinations[i]
            )

            neighbor = build_complete_route(
                instance,
                neighbor_destinations,
                edges
            )

            if neighbor is None:
                continue

            feasible += 1

            difference = score(neighbor) - score(current)

            if (
                difference < 0
                or random.random() < math.exp(
                    -difference / temperature
                )
            ):
                current = neighbor
                current_destinations = neighbor_destinations.copy()
                accepted += 1

                if score(current) < score(best):
                    best = current.copy()
                    improvements += 1

        temperature *= cooling_rate

    best["weight"] = risk_weight

    best["statistics"] = {
        "generated": generated,
        "feasible": feasible,
        "accepted": accepted,
        "improvements": improvements
    }

    return best


if __name__ == "__main__":

    instance = load_instance("instances/instance_10.json")

    solutions = []

    print("\n--- EJECUCION SIMULATED ANNEALING ---")

    for index, weight in enumerate([0.0, 1.0, 5.0]):

        print(f"\nProbando peso de riesgo: {weight}")

        result = simulated_annealing(
            instance,
            risk_weight=weight,
            seed=42 + index
        )

        if result is not None:
            solutions.append(result)
            print("Ruta encontrada.")

            stats = result["statistics"]
            print("Movimientos generados:", stats["generated"])
            print("Movimientos factibles:", stats["feasible"])
            print("Movimientos aceptados:", stats["accepted"])
            print("Mejoras:", stats["improvements"])
        else:
            print("No se ha encontrado una ruta factible.")

    pareto = get_pareto_solutions(solutions)

    print("\n--- RESULTADOS SIMULATED ANNEALING ---")
    print("Intentos:", len(solutions))
    print("Soluciones Pareto:", len(pareto))

    for i, solution in enumerate(pareto, 1):

        print(f"\nSolucion {i}")
        print("Peso del riesgo:", solution["weight"])
        print("Ruta:", solution["route"])
        print("Distancia:", round(solution["distance"], 2))
        print("Riesgo:", round(solution["risk"], 2))
        print("Recargas:", solution["recharges"])
        print("Bateria final:", round(solution["final_battery"], 2))
        
        stats = solution["statistics"]
        
        print("Movimientos generados:", stats["generated"])
        print("Movimientos factibles:", stats["feasible"])
        print("Movimientos aceptados:", stats["accepted"])
        print("Mejoras:", stats["improvements"])