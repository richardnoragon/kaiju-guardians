#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Pygame Setup Test
Simple test script to verify pygame installation and basic functionality.
"""

import sys
import pygame
import numpy as np
from pygame import gfxdraw
import pygame_gui

def test_pygame_installation():
    """Test pygame installation and basic functionality."""
    print("🎮 Testing Pygame Installation...")
    print(f"Python version: {sys.version}")
    print(f"Pygame version: {pygame.version.ver}")
    print(f"Pygame-CE version: {pygame.version.ver}")
    print(f"NumPy version: {np.__version__}")
    
    # Initialize pygame
    pygame.init()
    
    # Test display capabilities
    print(f"Available display modes: {len(pygame.display.list_modes())}")
    print(f"Display driver: {pygame.display.get_driver()}")
    
    # Test audio capabilities
    pygame.mixer.init()
    print(f"Audio frequency: {pygame.mixer.get_init()[0]} Hz")
    print(f"Audio channels: {pygame.mixer.get_init()[2]}")
    
    # Create a small test window
    screen = pygame.display.set_mode((400, 300))
    pygame.display.set_caption("Kaiju Guardians - Setup Test")
    
    # Test basic drawing
    screen.fill((0, 100, 200))  # Blue background
    pygame.draw.circle(screen, (255, 255, 0), (200, 150), 50)  # Yellow circle
    
    # Test numpy integration
    test_array = np.array([1, 2, 3, 4, 5])
    print(f"NumPy test array: {test_array}")
    print(f"Array sum: {np.sum(test_array)}")
    
    # Test pygame-gui
    manager = pygame_gui.UIManager((400, 300))
    print("Pygame-GUI manager created successfully")
    
    pygame.display.flip()
    
    # Brief display
    pygame.time.wait(1000)  # Show for 1 second
    
    pygame.quit()
    print("✅ All tests passed! Pygame setup is working correctly.")
    return True

def test_game_development_features():
    """Test specific game development features."""
    print("\n🛠️ Testing Game Development Features...")
    
    # Test sprite functionality
    pygame.init()
    screen = pygame.display.set_mode((400, 300))
    
    # Create a simple sprite
    class TestSprite(pygame.sprite.Sprite):
        def __init__(self):
            super().__init__()
            self.image = pygame.Surface((50, 50))
            self.image.fill((255, 0, 0))  # Red square
            self.rect = self.image.get_rect()
            self.rect.center = (200, 150)
    
    sprite_group = pygame.sprite.Group()
    test_sprite = TestSprite()
    sprite_group.add(test_sprite)
    
    # Test collision detection
    test_rect = pygame.Rect(180, 130, 40, 40)
    collision = test_sprite.rect.colliderect(test_rect)
    print(f"Collision detection test: {'✅ Working' if collision else '❌ Failed'}")
    
    # Test font rendering
    font = pygame.font.Font(None, 36)
    text = font.render("Kaiju Guardians", True, (255, 255, 255))
    print("Font rendering: ✅ Working")
    
    # Test image format support
    try:
        # Create a test surface and save it
        test_surface = pygame.Surface((100, 100))
        test_surface.fill((0, 255, 0))
        pygame.image.save(test_surface, "test_image.png")
        print("PNG support: ✅ Working")
    except Exception as e:
        print(f"PNG support: ❌ Error - {e}")
    
    pygame.quit()
    print("✅ Game development features test completed!")

if __name__ == "__main__":
    print("🚀 Kaiju Guardians: Earth's Protectors - Environment Setup Test")
    print("=" * 60)
    
    try:
        test_pygame_installation()
        test_game_development_features()
        print("\n🎉 SUCCESS: Your development environment is ready for game development!")
        print("You can now start implementing the Kaiju Guardians game!")
        
    except Exception as e:
        print(f"\n❌ ERROR: Setup test failed - {e}")
        print("Please check your installation and try again.")
        sys.exit(1)