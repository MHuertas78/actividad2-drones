from common import (
    load_instance,
    distance,
    crosses_no_fly,
    edge_cost,
    is_valid_edge
)


# Cargar una instancia de prueba
instance = load_instance("instances/instance_10.json")

vertices = instance["vertices"]
no_fly = instance["no_fly"]

# Seleccionar dos vértices
a = vertices[0]
b = vertices[1]

print("Instancia:", instance["name"])
print("Número de vértices:", len(vertices))
print("Número de zonas restringidas:", len(no_fly))

# Comprobar distancia
print("\n--- Distancia ---")
print("Distancia entre hub y destino 1:", distance(a, b))

# Comprobar coste del trayecto
print("\n--- Coste del trayecto ---")
cost = edge_cost(a, b, no_fly)
print("Distancia:", cost["distance"])
print("Riesgo:", cost["risk"])
print("Consumo de batería:", cost["consumption"])

# Comprobar validez
print("\n--- Validez del trayecto ---")
print("¿Es válido?:", is_valid_edge(a, b, no_fly))
print("¿Cruza zona restringida?:", crosses_no_fly(a, b, no_fly))

# Comprobar un trayecto que atraviesa una zona restringida
print("\n--- Prueba de zona restringida ---")

polygon = no_fly[0]

restricted_a = {
    "x": polygon[0][0],
    "y": polygon[0][1]
}

restricted_b = {
    "x": polygon[2][0],
    "y": polygon[2][1]
}

print(
    "¿Es válido el trayecto?:",
    is_valid_edge(restricted_a, restricted_b, no_fly)
)

print(
    "¿Cruza zona restringida?:",
    crosses_no_fly(restricted_a, restricted_b, no_fly)
)