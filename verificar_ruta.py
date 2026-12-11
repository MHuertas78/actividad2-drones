from pathlib import Path
from collections import Counter
from common import load_instance, is_valid_edge, edge_cost

instance = load_instance(
    Path(__file__).parent / "instances" / "instance_10.json"
)

vertices = {v["id"]: v for v in instance["vertices"]}
no_fly = instance["no_fly"]

route = [0, 2, 1, 10, 9, 11, 11, 11, 8, 7, 6, 5, 4, 12, 12, 12, 3, 0]

capacity = instance["battery_capacity"]
recharge_amount = instance["recharge_amount"]

battery = capacity
distance_total = 0
risk_total = 0
recharges = 0

print("\n--- VERIFICACION DE RUTA ---")

for i in range(len(route) - 1):

    origen = route[i]
    destino = route[i + 1]

    # Dos identificadores iguales indican una recarga
    if origen == destino:

        if vertices[origen]["type"] != "recharge":
            raise ValueError("Recarga en un vertice que no es estacion")

        battery = min(capacity, battery + recharge_amount)
        recharges += 1

        print(
            f"RECARGA en estacion {origen} | "
            f"Bateria: {battery:.2f}"
        )

    else:
        a = vertices[origen]
        b = vertices[destino]

        if not is_valid_edge(a, b, no_fly):
            raise ValueError(
                f"Desplazamiento no valido: {origen} -> {destino}"
            )

        cost = edge_cost(a, b, no_fly)

        if cost["consumption"] > battery:
            raise ValueError(
                f"Bateria insuficiente: {origen} -> {destino}"
            )

        battery -= cost["consumption"]
        distance_total += cost["distance"]
        risk_total += cost["risk"]

        print(
            f"{origen} -> {destino} | "
            f"Consumo: {cost['consumption']:.2f} | "
            f"Bateria restante: {battery:.2f}"
        )

# Comprobar que todos los destinos aparecen exactamente una vez
destinos = [
    v["id"] for v in instance["vertices"]
    if v["type"] == "delivery"
]

visitas = Counter(route[1:-1])

for destino in destinos:
    if visitas[destino] != 1:
        raise ValueError(
            f"El destino {destino} aparece {visitas[destino]} veces"
        )

print("\n--- RESUMEN ---")
print("Distancia:", round(distance_total, 2))
print("Riesgo:", round(risk_total, 2))
print("Recargas:", recharges)
print("Bateria final:", round(battery, 2))
print("Todos los destinos visitados exactamente una vez.")
print("Ruta verificada correctamente.")