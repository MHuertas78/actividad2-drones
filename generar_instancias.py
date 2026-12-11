
import json
import random
import math
from pathlib import Path

random.seed(42)

CARPETA = Path(__file__).resolve().parent / "instances"
CARPETA.mkdir(exist_ok=True)

NO_FLY = [
    [[35, 30], [45, 30], [45, 40], [35, 40]],
    [[65, 65], [78, 65], [78, 75], [65, 75]],
    [[10, 45], [20, 45], [20, 55], [10, 55]]
]


def punto_en_segmento(p, a, b):
    """Comprueba si un punto está sobre un segmento."""
    cross = (
        (p[0] - a[0]) * (b[1] - a[1])
        - (p[1] - a[1]) * (b[0] - a[0])
    )

    if abs(cross) > 1e-9:
        return False

    return (
        min(a[0], b[0]) - 1e-9 <= p[0] <= max(a[0], b[0]) + 1e-9
        and min(a[1], b[1]) - 1e-9 <= p[1] <= max(a[1], b[1]) + 1e-9
    )


def punto_en_poligono(punto, poligono):
    """Comprueba si un punto está dentro o en el borde de un polígono."""

    x, y = punto
    dentro = False

    for i in range(len(poligono)):
        a = poligono[i]
        b = poligono[(i + 1) % len(poligono)]

        if punto_en_segmento((x, y), a, b):
            return True

        x1, y1 = a
        x2, y2 = b

        if (y1 > y) != (y2 > y):
            cruce_x = (x2 - x1) * (y - y1) / (y2 - y1) + x1

            if x < cruce_x:
                dentro = not dentro

    return dentro


def posicion_valida(x, y):
    """Comprueba que una posición no pertenece a ninguna zona restringida."""

    return not any(
        punto_en_poligono((x, y), poligono)
        for poligono in NO_FLY
    )


def generar_instancia(n):

    vertices = [
        {"id": 0, "x": 50, "y": 50, "type": "hub"}
    ]

    for i in range(1, n + 1):

        angulo = 2 * math.pi * (i - 1) / n

        # Intentar generar una posición fuera de las zonas restringidas.
        posicion_encontrada = False

        for intento in range(1000):

            radio = random.uniform(25, 40)

            x = round(50 + radio * math.cos(angulo), 2)
            y = round(50 + radio * math.sin(angulo), 2)

            if posicion_valida(x, y):
                posicion_encontrada = True
                break

        if not posicion_encontrada:
            raise ValueError(
                f"No se pudo generar una posición válida para el destino {i}"
            )

        vertices.append({
            "id": i,
            "x": x,
            "y": y,
            "type": "delivery"
        })

    # Dos estaciones de recarga.
    vertices.append({
        "id": n + 1,
        "x": 50,
        "y": 20,
        "type": "recharge"
    })

    vertices.append({
        "id": n + 2,
        "x": 50,
        "y": 80,
        "type": "recharge"
    })

    return {
        "name": f"instance_{n}",
        "hub": 0,
        "battery_capacity": 100,
        "recharge_amount": 50,
        "vertices": vertices,
        "no_fly": NO_FLY
    }


# Generar las cuatro instancias.
for n in [10, 15, 20, 25]:

    instancia = generar_instancia(n)

    archivo = CARPETA / f"instance_{n}.json"

    with archivo.open("w", encoding="utf-8") as f:
        json.dump(instancia, f, indent=4)

    print(f"Generada: {archivo}")

    # Verificación de los destinos.
    destinos = [
        v for v in instancia["vertices"]
        if v["type"] == "delivery"
    ]

    invalidos = [
        v["id"] for v in destinos
        if not posicion_valida(v["x"], v["y"])
    ]

    if invalidos:
        raise ValueError(
            f"Destinos dentro de zonas restringidas: {invalidos}"
        )

    print(f"  Destinos comprobados: {len(destinos)}")
    print("  Destinos dentro de zonas prohibidas: 0")

print("\nTodas las instancias se han generado correctamente.")