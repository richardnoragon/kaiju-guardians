"""Stable player-slot colors and position badges shared by campaign views."""

PLAYER_COLORS = ((101, 210, 255), (255, 192, 87), (226, 153, 255))


def draw_player_marker(surface, pg, font, slot, position, *, fallen=False):
    """Anchor a readable badge to a position, even at the canvas edge."""
    color = PLAYER_COLORS[slot]
    label = font.render(f"P{slot + 1}" + (" DOWN" if fallen else ""), True, color)
    rect = label.get_rect(center=(int(position[0]), int(position[1]) - 51))
    box = rect.inflate(12, 6)
    box.clamp_ip(surface.get_rect())
    rect.center = box.center
    pg.draw.line(surface, color, box.midbottom,
                 (int(position[0]), int(position[1])), 2)
    pg.draw.rect(surface, (9, 23, 36), box, border_radius=5)
    pg.draw.rect(surface, color, box, 2, border_radius=5)
    surface.blit(label, rect)
