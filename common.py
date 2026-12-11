
import json
import math
from pathlib import Path


def load_instance(filename):
    """Carga una instancia desde un archivo JSON."""
    path = Path(filename)

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def distance(a, b):
    """Calcula la distancia euclÃ­dea entre dos puntos."""
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"])


def orientation(p, q, r):
    """Determina la orientaciÃ³n de tres puntos."""
    value = (
        (q["y"] - p["y"]) * (r["x"] - q["x"])
        - (q["x"] - p["x"]) * (r["y"] - q["y"])
    )

    if abs(value) < 1e-10:
        return 0
    return 1 if value > 0 else 2


def on_segment(p, q, r):
    """Comprueba si q estÃ¡ sobre el segmento pr."""
    return (
        min(p["x"], r["x"]) <= q["x"] <= max(p["x"], r["x"])
        and min(p["y"], r["y"]) <= q["y"] <= max(p["y"], r["y"])
    )


def segments_intersect(p1, q1, p2, q2):
    """Comprueba si dos segmentos se cruzan."""
    o1 = orientation(p1, q1, p2)
    o2 = orientation(p1, q1, q2)
    o3 = orientation(p2, q2, p1)
    o4 = orientation(p2, q2, q1)

    if o1 != o2 and o3 != o4:
        return True

    if o1 == 0 and on_segment(p1, p2, q1):
        return True
    if o2 == 0 and on_segment(p1, q2, q1):
        return True
    if o3 == 0 and on_segment(p2, p1, q2):
        return True
    if o4 == 0 and on_segment(p2, q1, q2):
        return True

    return False


def point_in_polygon(point, polygon):
    """Comprueba si un punto estÃ¡ dentro de un polÃ­gono."""
    x, y = point["x"], point["y"]
    inside = False

    for i in range(len(polygon)):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % len(polygon)]

        if (y1 > y) != (y2 > y):
            crossing_x = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x < crossing_x:
                inside = not inside

    return inside


def crosses_no_fly(a, b, no_fly_zones):
    """Indica si un trayecto atraviesa alguna zona prohibida."""
    for polygon in no_fly_zones:
        if point_in_polygon(a, polygon) or point_in_polygon(b, polygon):
            return True

        for i in range(len(polygon)):
            p1 = {"x": polygon[i][0], "y": polygon[i][1]}
            p2 = {
                "x": polygon[(i + 1) % len(polygon)][0],
                "y": polygon[(i + 1) % len(polygon)][1]
            }

            if segments_intersect(a, b, p1, p2):
                return True

    return False


def point_segment_distance(point, a, b):
    """Calculate the minimum distance from a point to a segment."""
    dx = b["x"] - a["x"]
    dy = b["y"] - a["y"]

    length_squared = dx * dx + dy * dy

    if length_squared == 0:
        return distance(point, a)

    t = (
        (point["x"] - a["x"]) * dx
        + (point["y"] - a["y"]) * dy
    ) / length_squared

    t = max(0.0, min(1.0, t))

    projection = {
        "x": a["x"] + t * dx,
        "y": a["y"] + t * dy
    }

    return distance(point, projection)


def segment_distance(a, b, c, d):
    """Calculate the minimum distance between two segments."""
    if segments_intersect(a, b, c, d):
        return 0.0

    return min(
        point_segment_distance(a, c, d),
        point_segment_distance(b, c, d),
        point_segment_distance(c, a, b),
        point_segment_distance(d, a, b)
    )


def segment_risk(a, b, no_fly_zones):
    """Calculate proximity risk for a route segment."""
    risk = 0.0

    for polygon in no_fly_zones:
        min_distance = float("inf")

        for i in range(len(polygon)):
            p1 = {
                "x": polygon[i][0],
                "y": polygon[i][1]
            }

            next_index = (i + 1) % len(polygon)

            p2 = {
                "x": polygon[next_index][0],
                "y": polygon[next_index][1]
            }

            current_distance = segment_distance(a, b, p1, p2)

            min_distance = min(min_distance, current_distance)

        risk += 1.0 / (1.0 + min_distance)

    return risk


def edge_cost(a, b, no_fly_zones):
    """Calculate the costs of travelling between two vertices."""
    dist = distance(a, b)
    risk = segment_risk(a, b, no_fly_zones)
    consumption = dist

    return {
        "distance": dist,
        "risk": risk,
        "consumption": consumption
    }


def is_valid_edge(a, b, no_fly_zones):
    """Check whether a route segment is valid."""
    return not crosses_no_fly(a, b, no_fly_zones)

