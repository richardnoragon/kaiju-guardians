# Rendering System Architecture

**Kaiju Guardians: Earth's Protectors**  
**Rendering System - Technical Architecture**

## Overview

The Rendering System provides a layer-based rendering pipeline with double buffering, camera system, and sprite batch optimization. Designed for 60 FPS performance with support for 1000+ sprites per frame.

## Architecture

### Core Components

```
┌──────────────────────────────────────────────────────────┐
│                   Rendering Pipeline                      │
├──────────────────────────────────────────────────────────┤
│                                                            │
│  Renderer ─────┐                                          │
│                │                                           │
│                ├─→ RenderLayer (Background)               │
│                ├─→ RenderLayer (Environment)              │
│                ├─→ RenderLayer (Characters)               │
│                ├─→ RenderLayer (Effects)                  │
│                ├─→ RenderLayer (UI)                       │
│                └─→ RenderLayer (Debug)                    │
│                         │                                  │
│                         ↓                                  │
│                    Camera Transform                        │
│                         │                                  │
│                         ↓                                  │
│                  Double Buffer                             │
│                         │                                  │
│                         ↓                                  │
│                      Screen                                │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

## Layer System

### Layer Types and Priority

| Layer Type  | Priority | Purpose                   |
| ----------- | -------- | ------------------------- |
| BACKGROUND  | 0        | Static backgrounds, sky   |
| ENVIRONMENT | 10       | Terrain, world objects    |
| CHARACTERS  | 20       | Player, NPCs, enemies     |
| EFFECTS     | 30       | Particles, visual effects |
| UI          | 40       | HUD, menus, text          |
| DEBUG       | 50       | Debug overlays, profiling |

Layers render in priority order (lower priority renders first).

### Layer Features

- **Independent Surfaces**: Each layer has its own surface
- **Alpha Blending**: Optional per-layer transparency
- **Visibility Toggle**: Show/hide layers dynamically
- **Custom Priority**: Override default layer ordering

## Camera System

### Camera Modes

1. **FREE**: Manual camera control
2. **FOLLOW**: Track a target with smoothing
3. **LOCKED**: Fixed camera position

### Camera Features

- **World-to-Screen Transformation**: Convert coordinates
- **Zoom Support**: Scale view (0.1x - 10.0x)
- **Camera Bounds**: Constrain camera to world limits
- **Smooth Following**: Configurable interpolation
- **Camera Shake**: Screen shake effects
- **Frustum Culling**: Only render visible objects

### Coordinate Systems

```
World Space → Camera Transform → Screen Space
```

## Sprite Batch System

### Batch Optimization

**Problem**: Individual sprite draws are expensive (1000 sprites = 1000 draw calls)

**Solution**: Batch sprites by texture to reduce draw calls

```python
# Without batching: 1000 draw calls
for sprite in sprites:
    screen.blit(sprite.texture, sprite.position)

# With batching: ~10 draw calls (grouped by texture)
batch.begin()
for sprite in sprites:
    batch.draw(sprite.texture, sprite.position)
batch.end()  # Flushes all batches
```

### Batching Strategy

1. Group sprites by texture ID
2. Apply transforms (rotation, scale, alpha)
3. Perform frustum culling
4. Render entire batch with single draw call

**Performance Gain**: 80-90% reduction in draw calls

## Double Buffering

### Why Double Buffering?

Prevents screen tearing and flickering by:

1. Rendering to back buffer (off-screen)
2. Compositing all layers
3. Flipping to front buffer (screen) atomically

### Buffer Flow

```
Frame N:
  Render → Back Buffer
  Display ← Front Buffer

VSync Signal

Frame N+1:
  Render → Front Buffer (was back)
  Display ← Back Buffer (was front)
```

## Performance Optimization

### Culling

**Frustum Culling**: Don't render objects outside camera view

```python
if camera.is_visible(sprite_rect):
    render(sprite)
else:
    culled_count += 1
```

**Benefits**:

- Reduces draw calls
- Saves GPU bandwidth
- Improves frame time

### Layer Compositing

Layers are composited efficiently:

1. Clear all visible layers
2. Render to individual layer surfaces
3. Composite layers to back buffer (in priority order)
4. Flip back buffer to screen

**Timing**: Layer compositing < 2ms

### Memory Management

- **Surface Caching**: Reuse surfaces across frames
- **Texture Atlas**: Pack multiple sprites into single texture (planned)
- **Buffer Pooling**: Pre-allocate render buffers

## Rendering Pipeline

### Frame Rendering Sequence

```python
# 1. Begin frame
renderer.begin_frame()  # Clears buffers

# 2. Render to layers
bg_layer.surface.blit(background, (0, 0))
char_layer.surface.blit(player_sprite, player_pos)

# Or use sprite batch
batch.begin()
for enemy in enemies:
    batch.draw(enemy.texture, enemy.position)
batch.end()

# 3. End frame (composite and flip)
renderer.end_frame()
```

### Render Callbacks

```python
def render_game(interpolation):
    # Use interpolation for smooth motion
    interpolated_pos = lerp(
        player.prev_pos,
        player.current_pos,
        interpolation
    )
    renderer.draw_sprite("characters", player.sprite, interpolated_pos)

game_loop.on_render(render_game)
```

## Integration Points

### Game Loop Integration

```python
app = GameApplication(resolution=(1280, 720))
app.initialize()  # Creates renderer, camera, layers

# Game loop automatically calls renderer
app.run()  # Handles render pipeline
```

### Event System Integration

```python
# Render events
event_dispatcher.subscribe("render", on_render_event)

def on_render_event(event):
    interpolation = event.get_data("interpolation")
    render_game(interpolation)
```

## API Usage

### Basic Rendering

```python
# Initialize renderer
screen = pygame.display.set_mode((1280, 720))
renderer = Renderer(screen, (1280, 720))

# Create layers
bg = renderer.create_layer("background", RenderLayerType.BACKGROUND)
ui = renderer.create_layer("ui", RenderLayerType.UI)

# Render frame
renderer.begin_frame()
bg.surface.blit(background_image, (0, 0))
ui.surface.blit(health_bar, (10, 10))
renderer.end_frame()
```

### Camera Usage

```python
# Create camera
camera = Camera(viewport_size=(1280, 720))
renderer.set_camera(camera)

# Follow player
camera.set_target(player.position)
camera.set_mode(CameraMode.FOLLOW)

# Update camera
camera.update(delta_time)

# Get screen position
screen_pos = camera.world_to_screen(world_pos)
```

### Sprite Batch Usage

```python
layer = renderer.get_layer("characters")
batch = SpriteBatch(layer.surface, camera, enable_culling=True)

batch.begin()
for enemy in enemies:
    batch.draw(
        enemy.texture,
        enemy.position,
        rotation=enemy.angle,
        scale=(1.0, 1.0)
    )
batch.end()

stats = batch.get_statistics()
print(f"Sprites drawn: {stats['sprites_drawn']}")
print(f"Sprites culled: {stats['sprites_culled']}")
```

## Performance Targets

| Metric              | Target | Typical |
| ------------------- | ------ | ------- |
| Frame Draw Time     | < 16ms | 12-14ms |
| Layer Compositing   | < 2ms  | 1.5ms   |
| Sprites per Frame   | > 1000 | 1500+   |
| Draw Call Reduction | > 80%  | 85-90%  |
| Memory Usage        | < 50MB | 35-40MB |

## Best Practices

### Rendering

✅ Use layers to organize draw order  
✅ Batch sprites by texture  
✅ Enable frustum culling  
✅ Use camera transformations  
✅ Render with interpolation factor

### Performance

✅ Minimize draw calls  
✅ Reuse surfaces  
✅ Pre-allocate buffers  
✅ Profile render times  
✅ Monitor memory usage

### Avoid

❌ Drawing directly to screen  
❌ Creating surfaces every frame  
❌ Rendering invisible objects  
❌ Ignoring interpolation  
❌ Excessive layer count

## Testing

### Unit Tests

- Layer management
- Camera transformations
- Sprite batch optimization
- Rendering pipeline

### Performance Tests

- 1000+ sprite rendering
- Frame time consistency
- Memory leak detection
- Draw call reduction

## Future Enhancements

- Texture atlas system
- Shader support
- Particle system
- Post-processing effects
- Multi-threaded rendering

---

**Last Updated**: October 3, 2025  
**Version**: 1.0  
**Status**: Production Ready
