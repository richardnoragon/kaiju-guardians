"""
UI System Integration Examples

Demonstrates how to use the UI system in various scenarios including:
- Basic component usage
- Menu integration
- HUD integration
- Custom components
- Event handling
- Performance monitoring
"""

import pygame

from kaiju_guardians.ui import ComponentFactory, UIManager
from kaiju_guardians.ui.components import Button, HealthBar, Label, Panel
from kaiju_guardians.ui.hud import GameHUD
from kaiju_guardians.ui.interfaces import UIEvent
from kaiju_guardians.ui.menus import MainMenu, MenuAction, PauseMenu, PauseMenuAction
from kaiju_guardians.ui.themes import DefaultTheme


def example_1_basic_button():
    """
    Example 1: Basic Button Usage

    Demonstrates creating a simple button with click handler.
    """
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    clock = pygame.time.Clock()

    # Create UI manager
    ui_manager = UIManager(screen)

    # Create component factory
    factory = ComponentFactory()

    # Create button with click callback
    def on_click(event: UIEvent):
        print(f"Button clicked at {event.mouse_pos}!")

    button = factory.create_button(
        text="Click Me!", position=(325, 275), size=(150, 50), on_click=on_click
    )

    ui_manager.add_component(button)

    # Main loop
    running = True
    while running:
        delta_time = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            ui_manager.handle_event(event)

        ui_manager.update(delta_time)

        screen.fill((30, 30, 35))
        ui_manager.render()
        pygame.display.flip()

    pygame.quit()


def example_2_main_menu():
    """
    Example 2: Main Menu Integration

    Demonstrates using the main menu system.
    """
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    clock = pygame.time.Clock()

    # Track game state
    game_state = "menu"

    def on_menu_action(action: MenuAction):
        nonlocal game_state
        if action == MenuAction.START_GAME:
            game_state = "playing"
            menu.visible = False
            print("Starting game...")
        elif action == MenuAction.SETTINGS:
            print("Opening settings...")
        elif action == MenuAction.QUIT:
            nonlocal running
            running = False

    # Create main menu
    menu = MainMenu(screen_size=(1280, 720), on_action=on_menu_action)

    # Main loop
    running = True
    while running:
        delta_time = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            menu.handle_event(event)

        menu.update(delta_time)

        screen.fill((20, 20, 25))
        menu.render(screen)
        pygame.display.flip()

    pygame.quit()


def example_3_game_hud():
    """
    Example 3: Game HUD Integration

    Demonstrates using the HUD system during gameplay.
    """
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    clock = pygame.time.Clock()

    # Create HUD
    hud = GameHUD(screen_size=(1280, 720))

    # Initialize game state
    health = 100.0
    energy = 100.0
    score = 0
    level = 1

    hud.update_character_name("Godzilla")
    hud.update_health(health, 100.0)
    hud.update_energy(energy, 100.0)
    hud.update_score(score)
    hud.update_level(level)

    # Main loop
    running = True
    frame_count = 0
    while running:
        delta_time = clock.tick(60) / 1000.0
        frame_count += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Simulate damage
                    health = max(0, health - 10)
                    hud.update_health(health, 100.0)
                elif event.key == pygame.K_e:
                    # Use energy
                    energy = max(0, energy - 15)
                    hud.update_energy(energy, 100.0)

            hud.handle_event(event)

        # Simulate score increase
        if frame_count % 60 == 0:
            score += 100
            hud.update_score(score)

        hud.update(delta_time)

        screen.fill((20, 20, 25))
        hud.render(screen)

        # Draw instructions
        font = pygame.font.Font(None, 24)
        text = font.render(
            "Press SPACE for damage, E to use energy", True, (200, 200, 200)
        )
        screen.blit(text, (400, 400))

        pygame.display.flip()

    pygame.quit()


def example_4_pause_menu():
    """
    Example 4: Pause Menu Integration

    Demonstrates integrating pause menu with gameplay.
    """
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    clock = pygame.time.Clock()

    # Game state
    paused = False
    running = True

    def on_pause_action(action: PauseMenuAction):
        nonlocal paused, running
        if action == PauseMenuAction.RESUME:
            paused = False
        elif action == PauseMenuAction.MAIN_MENU:
            print("Returning to main menu...")
        elif action == PauseMenuAction.SETTINGS:
            print("Opening settings...")

    # Create pause menu
    pause_menu = PauseMenu(screen_size=(1280, 720), on_action=on_pause_action)

    # Main loop
    while running:
        delta_time = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # Pause menu handles ESC key
            if pause_menu.handle_event(event):
                paused = pause_menu.visible

        if not paused:
            # Game update logic
            pass
        else:
            # Pause menu update
            pause_menu.update(delta_time)

        # Render
        screen.fill((20, 20, 25))

        # Draw game content
        font = pygame.font.Font(None, 48)
        text = font.render("Game Running", True, (100, 200, 100))
        screen.blit(text, (500, 350))

        instructions = pygame.font.Font(None, 24)
        inst_text = instructions.render("Press ESC to pause", True, (200, 200, 200))
        screen.blit(inst_text, (550, 450))

        # Draw pause menu on top
        if paused:
            pause_menu.render(screen)

        pygame.display.flip()

    pygame.quit()


def example_5_custom_panel():
    """
    Example 5: Custom Panel with Multiple Components

    Demonstrates creating a panel with multiple child components.
    """
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    clock = pygame.time.Clock()

    ui_manager = UIManager(screen)
    factory = ComponentFactory()

    # Create panel
    panel = factory.create_panel(position=(200, 150), size=(400, 300))

    # Create components inside panel
    title = factory.create_label(
        text="Character Stats",
        position=(280, 170),
        font_size=24,
        color=pygame.Color(70, 130, 180),
    )

    health_label = factory.create_label(
        text="Health:", position=(220, 220), font_size=16
    )

    health_bar = factory.create_health_bar(
        position=(300, 220), size=(250, 20), current_health=75, max_health=100
    )

    close_button = factory.create_button(
        text="Close",
        position=(325, 370),
        size=(150, 40),
        on_click=lambda e: print("Closing panel..."),
    )

    # Add to panel
    panel.add_child(title)
    panel.add_child(health_label)
    panel.add_child(health_bar)
    panel.add_child(close_button)

    ui_manager.add_component(panel)

    # Main loop
    running = True
    while running:
        delta_time = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            ui_manager.handle_event(event)

        # Animate health bar
        health_bar.current_health = 50 + 45 * (1 + pygame.time.get_ticks() / 2000 % 1)

        ui_manager.update(delta_time)

        screen.fill((30, 30, 35))
        ui_manager.render()
        pygame.display.flip()

    pygame.quit()


def example_6_performance_monitoring():
    """
    Example 6: Performance Monitoring

    Demonstrates monitoring UI system performance.
    """
    pygame.init()
    screen = pygame.display.set_mode((1280, 720))
    clock = pygame.time.Clock()

    ui_manager = UIManager(screen)
    factory = ComponentFactory()

    # Create many components to test performance
    for i in range(50):
        button = factory.create_button(
            text=f"Button {i+1}",
            position=(100 + (i % 10) * 110, 100 + (i // 10) * 70),
            size=(100, 50),
        )
        ui_manager.add_component(button)

    # Stats display
    stats_label = factory.create_label(
        text="", position=(50, 20), font_size=14, color=pygame.Color(100, 255, 100)
    )
    ui_manager.add_component(stats_label)

    # Main loop
    running = True
    while running:
        delta_time = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            ui_manager.handle_event(event)

        ui_manager.update(delta_time)

        # Get and display performance stats
        stats = ui_manager.get_performance_stats()
        stats_label.text = (
            f"Components: {stats['component_count']} | "
            f"Update: {stats['update_time_ms']:.2f}ms | "
            f"Render: {stats['render_time_ms']:.2f}ms | "
            f"Total: {stats['total_time_ms']:.2f}ms"
        )

        screen.fill((30, 30, 35))
        ui_manager.render()
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    print("UI System Integration Examples")
    print("=" * 50)
    print("1. Basic Button Usage")
    print("2. Main Menu Integration")
    print("3. Game HUD Integration")
    print("4. Pause Menu Integration")
    print("5. Custom Panel with Multiple Components")
    print("6. Performance Monitoring")
    print()

    choice = input("Enter example number (1-6): ")

    examples = {
        "1": example_1_basic_button,
        "2": example_2_main_menu,
        "3": example_3_game_hud,
        "4": example_4_pause_menu,
        "5": example_5_custom_panel,
        "6": example_6_performance_monitoring,
    }

    if choice in examples:
        examples[choice]()
    else:
        print("Invalid choice!")
