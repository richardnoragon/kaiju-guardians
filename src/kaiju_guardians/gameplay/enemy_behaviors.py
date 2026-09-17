"""Readable enemy archetypes: charges, burrows, mirrors, ranged fire and phases."""

from math import hypot, sin

FAST = {"Stone Scarab", "Magma Crawler", "Lava Sprite", "Graviton Leech"}
FLYING = {"Echo Bat", "Tunnel Drake", "Skyborn Wyrm", "Photon Serpent"}
MIRRORS = {"Mirror Wraith", "Arena Phantom", "Chrono Shade", "Void Echo"}
PHASING = {"Ash Wraith", "Signal Wraith", "Void Wisp", "Rift Beast"}
HEAVY = {"Titan Warden", "Molten Titan", "Rune Sentinel", "Mirror Sentinel"}


def update_enemy(game, enemy, living, dt):
    enemy.age += dt
    enemy.damage_flash = max(0, enemy.damage_flash - dt)
    if enemy.stunned > 0 or (enemy.boss and game.sovereign):
        return
    if enemy.boss and not game.objective.complete:
        return  # Chamber guardian awakens when the final puzzle is solved.
    target = min(living, key=lambda p: hypot(p.x - enemy.x, p.y - enemy.y))
    dx, dy = target.x - enemy.x, target.y - enemy.y
    distance = hypot(dx, dy)
    speed = 72
    if enemy.name in FAST:
        speed = 102
    elif enemy.name in FLYING:
        speed = 150 if enemy.age % 3 > 2 else 40
    elif enemy.name in HEAVY or enemy.boss:
        speed = 155 if enemy.age % 4 > 3 else 28
    elif enemy.name in MIRRORS:
        fx, fy = game.combat.fighters[target.role].facing
        enemy.x = min(910, max(50, enemy.x - fx * 40 * dt))
        enemy.y = min(480, max(110, enemy.y + fy * 40 * dt))
    elif enemy.name in PHASING and enemy.age % 4 < 1.5:
        speed = 130
    elif enemy.name == "Cave Wyrm":
        speed = 140 if enemy.age % 4 < 1.5 else 30
    elif enemy.name == "Urban Drone":
        speed = 0 if distance < 210 else 60
        if enemy.age % 3 > 2.7 and distance < 210 and abs(dy) < 25:
            if "Light Prism Cloak" in game.rewards:
                game.damage_enemy(enemy, 0.6)
            else:
                _damage(game, target, enemy.element, 0.6, enemy)
    if game.combat.slow_until > game.combat.clock:
        speed *= 0.3
    if distance > 25:
        enemy.x += dx / distance * speed * dt
        enemy.y += dy / distance * speed * dt
    if enemy.name in FLYING:
        enemy.y = min(480, max(110, enemy.y + sin(enemy.age * 4) * 20 * dt))
    if distance < 37:
        if enemy.name in ("Shardling", "Orbital Mine"):
            if enemy.age % 2 > 1.6:
                _damage(game, target, enemy.element, 1.2, enemy)
                game.eliminate_enemy(enemy)
        else:
            _damage(game, target, enemy.element, 1, enemy)
            if enemy.name == "Void Wisp":
                state = game.combat.fighters[target.role]
                state.energy = max(0, state.energy - 12 * dt)


def _damage(game, player, element, amount, enemy=None):
    if player.damage_cooldown <= 0:
        if enemy is not None:
            game.sound("attack", enemy.name or "Training Target", enemy.x)
        damage = game.combat.incoming(player, amount, element)
        game.hurt_player(player, damage)
        player.damage_cooldown = 1
