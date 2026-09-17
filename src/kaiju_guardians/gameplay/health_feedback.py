"""Shared health thresholds and readable, non-flashing damage indicators."""


def health_ratio(health: float, maximum: float) -> float:
    return min(1.0, max(0.0, health / max(0.001, maximum)))


def health_band(ratio: float) -> str:
    if ratio <= 0.25:
        return "critical"
    if ratio <= 0.5:
        return "wounded"
    return "healthy"


def draw_health(surface, pg, body, entity, maximum, *, width=50, offset=-37):
    ratio = health_ratio(entity.health, maximum)
    color = {
        "healthy": (115, 225, 177),
        "wounded": (248, 201, 105),
        "critical": (242, 113, 120),
    }[health_band(ratio)]
    x, y = int(entity.x) - width // 2, int(entity.y) + offset
    pg.draw.rect(surface, (8, 20, 31), (x - 1, y - 1, width + 2, 8))
    if ratio > 0:
        pg.draw.rect(surface, color, (x, y, max(1, round(width * ratio)), 6))
    if entity.damage_flash > 0 and entity.health > 0:
        # A short outline and damage number; no full-screen flash or strobing.
        pg.draw.rect(surface, (255, 226, 193), (x - 2, y - 2, width + 4, 10), 1)
        label = body.render(f"-{entity.last_damage:g}", True, (255, 220, 194))
        surface.blit(label, label.get_rect(center=(int(entity.x), y - 13)))
