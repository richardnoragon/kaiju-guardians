"""Regenerate the current SVG campaign and zone reference maps from game content.

Run with: PYTHONPATH=src .venv/bin/python scripts/art_map_status.py
"""
from pathlib import Path
from html import escape

from kaiju_guardians.gameplay.campaign_content import ZONES
from kaiju_guardians.gameplay.first_playable_content import LEVELS, STARTS
from kaiju_guardians.gameplay.player_markers import PLAYER_COLORS

DEST = Path(__file__).resolve().parents[1] / 'assets' / 'maps'


def text(x, y, value, color='#deeee9', size=18):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}">{escape(value)}</text>'


def circle(x, y, color, radius=17):
    return f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{color}"/>'


def save(name, heading, elements):
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="760" viewBox="0 0 1100 760" font-family="sans-serif">'
    svg += '<rect width="1100" height="760" fill="#0d1e2d"/>'
    svg += text(30, 40, heading, size=28)
    svg += text(30, 73, '2026-10-03 | Implemented: seven zones, local 1-3 players, saves, training and outcome animations')
    svg += text(30, 102, 'Pending: hands-on play, audible sound review, platform confirmation and release decision', '#ffc057')
    svg += ''.join(elements)
    svg += text(30, 703, 'Later candidates: accessibility/content polish; online/account work after local stability.')
    svg += text(30, 733, 'Static reference: progress and markers are examples. The game displays the active party and save.')
    (DEST / name).write_text(svg + '</svg>\n')


def main():
    DEST.mkdir(exist_ok=True)
    nodes = [(440, 490), (300, 365), (430, 235), (635, 315), (845, 470), (895, 270), (700, 170)]
    parts = [text(30, 155, 'CAMPAIGN EXAMPLE'), text(30, 184, '2 cleared / 3 unlocked'),
             text(30, 220, 'Gold: cleared', '#edd16f'), text(30, 248, 'Green: available', '#62e0ab'),
             text(30, 276, 'Gray: locked', '#8291a5')]
    parts.append('<polyline points="' + ' '.join(f'{x},{y}' for x, y in nodes) + '" fill="none" stroke="#638384" stroke-width="5"/>')
    for i, ((x, y), zone) in enumerate(zip(nodes, ZONES)):
        parts.extend([circle(x, y, '#edd16f' if i < 2 else '#62e0ab' if i == 2 else '#8291a5', 26),
                      text(x-5, y+6, str(i+1), '#0d1e2d'), text(x-85, y+52, zone.name),
                      text(x-85, y+76, 'Implemented | ' + ('cleared' if i < 2 else 'available' if i == 2 else 'locked'), size=15)])
    for slot, color in enumerate(PLAYER_COLORS):
        parts.append(text(375 + slot*43, 195, f'P{slot+1}', '#%02x%02x%02x' % color))
    parts.extend([text(30, 572, 'Training Nexus + Kaiju Camp: implemented'),
                  text(30, 608, 'Party example: zone 3. Rift Sovereign is the zone 7 boss, not a separate eighth zone.')])
    save('00-current-campaign.svg', 'EARTH’S PROTECTORS — CURRENT CAMPAIGN', parts)
    for i, (zone, level) in enumerate(zip(ZONES, LEVELS)):
        parts = [text(30, 145, 'IMPLEMENTED | Example: active zone, objectives incomplete'),
                 '<rect x="30" y="170" width="960" height="490" rx="16" fill="#203d4b"/>']
        for slot, (x, y) in enumerate(STARTS):
            color = '#%02x%02x%02x' % PLAYER_COLORS[slot]
            parts.extend([circle(x+30, y+100, color), text(x+55, y+106, f'P{slot+1} spawn', color)])
        for x, y in level.crystals:
            parts.extend([circle(x+30, y+100, '#62e0ab', 10), text(x+45, y+106, 'Crystal', size=15)])
        for x, y in level.enemies:
            parts.append(circle(x+30, y+100, '#e87b76', 12))
        x, y = level.beacon
        parts.extend([circle(x+30, y+100, '#edd16f', 22), text(x-20, y+145, 'Exit beacon', size=15),
                      text(280, 615, 'Red: initial enemies | Boss: ' + zone.boss, size=16),
                      text(280, 640, 'Chambers: ' + ' / '.join(c.name for c in zone.chambers), size=15)])
        save(f'{i+1:02d}-current-zone.svg', f'{i+1}. {zone.name} — PLAYABLE ARENA', parts)


if __name__ == '__main__':
    main()
