
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from common import load_instance, edge_cost, is_valid_edge


def dominates(a, b):
    """Comprueba si a domina a b en los tres objetivos."""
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


def branch_and_bound(instance):

    vertices = instance["vertices"]
    no_fly_zones = instance["no_fly"]

    hub = next(v for v in vertices if v["type"] == "hub")
    deliveries = [v for v in vertices if v["type"] == "delivery"]
    stations = [v for v in vertices if v["type"] == "recharge"]

    capacity = instance["battery_capacity"]
    recharge_amount = instance["recharge_amount"]

    delivery_ids = [v["id"] for v in deliveries]
    station_ids = [v["id"] for v in stations]

    all_visited = (1 << len(delivery_ids)) - 1

    # Construir las aristas válidas.
    edges = {}

    for a in vertices:
        for b in vertices:
            if a["id"] == b["id"]:
                continue

            if is_valid_edge(a, b, no_fly_zones):
                edges[(a["id"], b["id"])] = edge_cost(
                    a, b, no_fly_zones
                )

    # Distancias euclidianas para la cota inferior.
    lower_distances = {}

    for a in vertices:
        for b in vertices:
            lower_distances[(a["id"], b["id"])] = (
                edge_cost(a, b, no_fly_zones)["distance"]
            )

    solutions = []
    labels = {}
    mst_cache = {}

    explored = 0
    pruned = 0
    complete_routes = 0

    def add_solution(solution):
        """Conserva las soluciones no dominadas."""

        nonlocal complete_routes
        complete_routes += 1

        for old in solutions:
            if dominates(old, solution):
                return

            if (
                old["distance"] == solution["distance"]
                and old["risk"] == solution["risk"]
                and old["recharges"] == solution["recharges"]
            ):
                return

        solutions[:] = [
            old for old in solutions
            if not dominates(solution, old)
        ]

        solutions.append(solution)

    def lower_bound_mst(current, visited):
        """Cota inferior de distancia mediante Prim y caché."""

        cache_key = (current, visited)

        if cache_key in mst_cache:
            return mst_cache[cache_key]

        remaining = [
            delivery_ids[i]
            for i in range(len(delivery_ids))
            if not (visited & (1 << i))
        ]

        nodes = list(dict.fromkeys(
            [current] + remaining + [hub["id"]]
        ))

        if len(nodes) <= 1:
            mst_cache[cache_key] = 0.0
            return 0.0

        connected = {nodes[0]}
        total = 0.0

        while len(connected) < len(nodes):

            best_distance = float("inf")
            best_node = None

            for a in connected:
                for b in nodes:
                    if b in connected:
                        continue

                    d = lower_distances[(a, b)]

                    if d < best_distance:
                        best_distance = d
                        best_node = b

            if best_node is None:
                total = float("inf")
                break

            total += best_distance
            connected.add(best_node)

        mst_cache[cache_key] = total
        return total

    
    def can_be_pruned_by_bound(dist, risk, recharges, lower_bound):
        """
        Poda una rama únicamente si una solución conocida
        es igual o mejor que cualquier continuación posible
        en los tres objetivos.

        Cotas inferiores:
        - Distancia: distancia acumulada + MST.
        - Riesgo: riesgo acumulado.
        - Recargas: recargas acumuladas.
        """

        lower_bounds = {
            "distance": dist + lower_bound,
            "risk": risk,
            "recharges": recharges
        }

        for solution in solutions:

            if (
                solution["distance"] <= lower_bounds["distance"]
                and solution["risk"] <= lower_bounds["risk"]
                and solution["recharges"] <= lower_bounds["recharges"]
            ):
                return True

        return False

        """Comprueba si una solución conocida domina la cota optimista."""

        estimated_distance = dist + lower_bound

        for solution in solutions:
            if (
                solution["distance"] <= estimated_distance
                and solution["risk"] <= risk
                and solution["recharges"] <= recharges
            ):
                return True

        return False

    def search(current, visited, battery,
               dist, risk, recharges, route):

        nonlocal explored, pruned
        explored += 1

        # Poda por dominancia de estados.
        key = (current, visited)
        state_labels = labels.setdefault(key, [])

        for old in state_labels:
            if (
                old["battery"] >= battery
                and old["distance"] <= dist
                and old["risk"] <= risk
                and old["recharges"] <= recharges
            ):
                pruned += 1
                return

        labels[key] = [
            old for old in state_labels
            if not (
                battery >= old["battery"]
                and dist <= old["distance"]
                and risk <= old["risk"]
                and recharges <= old["recharges"]
            )
        ]

        labels[key].append({
            "battery": battery,
            "distance": dist,
            "risk": risk,
            "recharges": recharges
        })

        # Cota inferior MST y poda Branch and Bound.
        lower_bound = lower_bound_mst(current, visited)

        if can_be_pruned_by_bound(
            dist, risk, recharges, lower_bound
        ):
            pruned += 1
            return

        # Comprobar si se han visitado todos los destinos.
        if visited == all_visited:

            return_edge = edges.get((current, hub["id"]))

            if return_edge is not None:
                if return_edge["consumption"] <= battery:
                    add_solution({
                        "distance": dist + return_edge["distance"],
                        "risk": risk + return_edge["risk"],
                        "recharges": recharges,
                        "route": route + [hub["id"]]
                    })

        # Visitar destinos pendientes.
        for i, destination_id in enumerate(delivery_ids):

            if visited & (1 << i):
                continue

            edge = edges.get((current, destination_id))

            if edge is None:
                continue

            if edge["consumption"] > battery:
                continue

            search(
                destination_id,
                visited | (1 << i),
                battery - edge["consumption"],
                dist + edge["distance"],
                risk + edge["risk"],
                recharges,
                route + [destination_id]
            )

        # Desplazarse a estaciones de recarga.
        for station_id in station_ids:

            if station_id == current:
                continue

            edge = edges.get((current, station_id))

            if edge is None:
                continue

            if edge["consumption"] > battery:
                continue

            search(
                station_id,
                visited,
                battery - edge["consumption"],
                dist + edge["distance"],
                risk + edge["risk"],
                recharges,
                route + [station_id]
            )

        # Recargar en la estación actual.
        if current in station_ids and battery < capacity:

            new_battery = min(
                capacity,
                battery + recharge_amount
            )

            if new_battery > battery:
                search(
                    current,
                    visited,
                    new_battery,
                    dist,
                    risk,
                    recharges + 1,
                    route + [current]
                )

    # Inicio en el hub con batería llena.
    search(
        hub["id"],
        0,
        capacity,
        0.0,
        0.0,
        0,
        [hub["id"]]
    )

    print("\n--- RESULTADOS BRANCH-AND-BOUND ---")
    print("Estados explorados:", explored)
    print("Estados podados:", pruned)
    print("Rutas completas encontradas:", complete_routes)
    print("Soluciones Pareto:", len(solutions))

    solutions.sort(
        key=lambda s: (
            s["distance"],
            s["risk"],
            s["recharges"]
        )
    )

    for i, solution in enumerate(solutions, 1):
        print(f"\nSolucion {i}")
        print("Ruta:", solution["route"])
        print("Distancia:", round(solution["distance"], 2))
        print("Riesgo:", round(solution["risk"], 2))
        print("Recargas:", solution["recharges"])

    return solutions


if __name__ == "__main__":

    import sys

    # Si no se indica una instancia, se utiliza la de 10 destinos.
    if len(sys.argv) > 1:
        instance_name = sys.argv[1]
    else:
        instance_name = "instance_10.json"

    instance_path = (
        Path(__file__).resolve().parent.parent
        / "instances"
        / instance_name
    )

    instance = load_instance(instance_path)
    branch_and_bound(instance)