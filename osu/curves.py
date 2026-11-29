import math
from utils import Position

#Parte inteiramente baseada em IA

STEP = 4.0  # distância aproximada (em osu!pixels) entre pontos amostrados


def _dist(a: Position, b: Position) -> float:
    return math.hypot(a.x - b.x, a.y - b.y)


def _samples_for(length: float, minimum: int = 8) -> int:
    return max(minimum, int(length / STEP))


# ---------------------------------------------------------------- Bézier
def _de_casteljau(points: list[Position], t: float) -> Position:
    pts = [(p.x, p.y) for p in points]
    while len(pts) > 1:
        pts = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1])
               for a, b in zip(pts, pts[1:])]
    return Position(pts[0][0], pts[0][1])


def _split_at_red_anchors(vertices: list[Position]) -> list[list[Position]]:
    """No osu!, dois pontos consecutivos iguais dividem o slider em
    várias curvas de Bézier independentes."""
    segments = []
    current = [vertices[0]]
    for p in vertices[1:]:
        if p.x == current[-1].x and p.y == current[-1].y:
            segments.append(current)
            current = [p]
        else:
            current.append(p)
    segments.append(current)
    return [s for s in segments if len(s) >= 2]


def bezier_curve(vertices: list[Position], length: float | None = None) -> list[Position]:
    if len(vertices) < 2:
        return list(vertices)

    result: list[Position] = []
    for segment in _split_at_red_anchors(vertices):
        polyline = sum(_dist(a, b) for a, b in zip(segment, segment[1:]))
        n = _samples_for(polyline)
        start = 1 if result else 0          # evita ponto duplicado na junção
        for i in range(start, n + 1):
            result.append(_de_casteljau(segment, i / n))
    return result


# ----------------------------------------------------------- Arco circular
def circle_curve(vertices: list[Position], length: float | None = None) -> list[Position]:
    if len(vertices) != 3:
        raise ValueError("Slider circular precisa de exatamente 3 pontos")
    a, b, c = vertices

    d = 2 * (a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y))
    if abs(d) < 1e-6:                        # pontos colineares: vira reta
        return linear_curve(vertices)

    a2, b2, c2 = a.x ** 2 + a.y ** 2, b.x ** 2 + b.y ** 2, c.x ** 2 + c.y ** 2
    cx = (a2 * (b.y - c.y) + b2 * (c.y - a.y) + c2 * (a.y - b.y)) / d
    cy = (a2 * (c.x - b.x) + b2 * (a.x - c.x) + c2 * (b.x - a.x)) / d
    center = Position(cx, cy)
    radius = _dist(center, a)

    startAngle = math.atan2(a.y - cy, a.x - cx)
    endAngle = math.atan2(c.y - cy, c.x - cx)

    # Sentido de rotação: A -> B -> C
    cross = (b.x - a.x) * (c.y - b.y) - (b.y - a.y) * (c.x - b.x)
    if cross > 0:
        sweep = (endAngle - startAngle) % (2 * math.pi)
    else:
        sweep = -((startAngle - endAngle) % (2 * math.pi))

    # O osu! usa o length do slider para definir o tamanho do arco
    if length:
        sweep = math.copysign(length / radius, sweep)

    n = _samples_for(radius * abs(sweep))
    return [Position(cx + math.cos(startAngle + sweep * i / n) * radius,
                     cy + math.sin(startAngle + sweep * i / n) * radius)
            for i in range(n + 1)]


# ------------------------------------------------------------------ Reta
def linear_curve(vertices: list[Position], length: float | None = None) -> list[Position]:
    return list(vertices)


# --------------------------------------------------------------- Catmull
def catmull_curve(vertices: list[Position], length: float | None = None) -> list[Position]:
    """Catmull-Rom uniforme (tipo 'C', só aparece em mapas bem antigos)."""
    if len(vertices) < 2:
        return list(vertices)
    result: list[Position] = []
    last = len(vertices) - 1
    for i in range(last):
        v2, v3 = vertices[i], vertices[i + 1]
        v1 = vertices[i - 1] if i > 0 else v2
        v4 = vertices[i + 2] if i + 2 <= last else Position(2 * v3.x - v2.x, 2 * v3.y - v2.y)
        n = _samples_for(_dist(v2, v3), minimum=6)
        for j in range(0 if i == 0 else 1, n + 1):
            t = j / n
            t2, t3 = t * t, t * t * t
            x = 0.5 * (2 * v2.x + (-v1.x + v3.x) * t
                       + (2 * v1.x - 5 * v2.x + 4 * v3.x - v4.x) * t2
                       + (-v1.x + 3 * v2.x - 3 * v3.x + v4.x) * t3)
            y = 0.5 * (2 * v2.y + (-v1.y + v3.y) * t
                       + (2 * v1.y - 5 * v2.y + 4 * v3.y - v4.y) * t2
                       + (-v1.y + 3 * v2.y - 3 * v3.y + v4.y) * t3)
            result.append(Position(x, y))
    return result


# ------------------------------------------------- Ajuste ao length do .osu
def fit_to_length(path: list[Position], length: float) -> list[Position]:
    """Corta o caminho em `length` pixels; se for mais curto, prolonga
    na direção do último segmento (comportamento do osu!)."""
    if length <= 0 or len(path) < 2:
        return path

    result = [path[0]]
    remaining = length
    for a, b in zip(path, path[1:]):
        seg = _dist(a, b)
        if seg == 0:
            continue
        if seg >= remaining:
            t = remaining / seg
            result.append(Position(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t))
            return result
        result.append(b)
        remaining -= seg

    if remaining > 1e-6 and len(result) >= 2:
        a, b = result[-2], result[-1]
        seg = _dist(a, b)
        if seg > 0:
            result.append(Position(b.x + (b.x - a.x) / seg * remaining,
                                   b.y + (b.y - a.y) / seg * remaining))
    return result


def path_length(path: list[Position]) -> float:
    return sum(_dist(a, b) for a, b in zip(path, path[1:]))

def cumulative_lengths(path: list[Position]) -> list[float]:
    out = [0.0]
    for a, b in zip(path, path[1:]):
        out.append(out[-1] + _dist(a, b))
    return out

def point_at_distance(path: list[Position], cumulative: list[float],
                      distance: float) -> Position:
    """Ponto do caminho a `distance` pixels do início (busca binária)."""
    if distance <= 0:
        return path[0]
    if distance >= cumulative[-1]:
        return path[-1]
    lo, hi = 0, len(cumulative) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if cumulative[mid] <= distance:
            lo = mid
        else:
            hi = mid
    seg = cumulative[hi] - cumulative[lo]
    t = (distance - cumulative[lo]) / seg if seg else 0.0
    a, b = path[lo], path[hi]
    return Position(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t)