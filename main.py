import os
import pygame

from render.renderer import Renderer
from scenes.scene_manager import SceneManager
from physics.vector import Vector2


WIDTH = 800
HEIGHT = 600
FIXED_DT = 1 / 120

# Prevent a long pause or overloaded frame from creating an unlimited
# physics catch-up backlog. Normal operation at 60 FPS needs only 2 steps.
MAX_FRAME_TIME = 0.25
MAX_PHYSICS_STEPS_PER_FRAME = 8


pygame.init()


screenshot_directory = "screenshots"
os.makedirs(
    screenshot_directory,
    exist_ok=True
)

recording_directory = "recordings"
os.makedirs(
    recording_directory,
    exist_ok=True
)


font = pygame.font.SysFont(None, 24)
profiler_font = pygame.font.SysFont(None, 18)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Physics Simulation Lab")

clock = pygame.time.Clock()

renderer = Renderer(screen)
scene_manager = SceneManager(
    renderer.camera
)


debug_menu = font.render(
    "F2: Collision Grid  F3: Collision Normals  "
    "F4: Velocity Vectors  F5: Force Vectors  "
    "F6: Bounding Boxes  F7: Sleeping",
    True,
    (255, 255, 255)
)

debug = False
show_scene_help = True
show_all_scene_help = False
show_profiler = False

running = True
accumulator = 0.0

screenshot_count = 0
take_screenshot = False

recording_count = 0
recording = False


def build_scene_menu(scene_manager):
    entries = []

    for definition in scene_manager.scene_registry:

        key_name = pygame.key.name(
            definition.shortcut
        )

        entries.append(
            f"{key_name}: {definition.name}"
        )

    return "   ".join(entries)


while running:

    # Clamp unusually long frame times so pauses, window dragging or
    # temporary stalls do not inject a huge amount of time into physics.
    frame_time = min(
        clock.tick(60) / 1000,
        MAX_FRAME_TIME
    )
    accumulator += frame_time

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False
            continue

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_r:
                scene_manager.reset_scene()
                continue

            elif event.key == pygame.K_h:
                show_scene_help = not show_scene_help
                continue

            elif event.key == pygame.K_F10:
                show_all_scene_help = not show_all_scene_help
                continue

            elif event.key == pygame.K_F1:
                scene_manager.world.debug_draw = (
                    not scene_manager.world.debug_draw
                )

                debug = not debug
                continue

            elif event.key == pygame.K_F2:
                scene_manager.world.show_grid_debug = (
                    not scene_manager.world.show_grid_debug
                )
                continue

            elif event.key == pygame.K_F3:
                scene_manager.world.show_collision_normals = (
                    not scene_manager.world.show_collision_normals
                )
                continue

            elif event.key == pygame.K_F4:
                scene_manager.world.show_velocity_vectors = (
                    not scene_manager.world.show_velocity_vectors
                )
                continue

            elif event.key == pygame.K_F5:
                scene_manager.world.show_force_vectors = (
                    not scene_manager.world.show_force_vectors
                )
                continue

            elif event.key == pygame.K_F6:
                scene_manager.world.show_bounding_boxes = (
                    not scene_manager.world.show_bounding_boxes
                )
                continue

            elif event.key == pygame.K_F7:
                scene_manager.world.show_sleeping = (
                    not scene_manager.world.show_sleeping
                )
                continue

            elif event.key == pygame.K_F8:
                take_screenshot = True
                continue

            elif event.key == pygame.K_F9:

                if not recording:
                    renderer.start_recording()
                    recording = True

                else:
                    filename = os.path.join(
                        recording_directory,
                        f"recording_{recording_count:04d}.mp4"
                    )

                    renderer.stop_recording(
                        filename,
                        fps=60
                    )

                    recording = False
                    recording_count += 1

                continue

            elif event.key == pygame.K_EQUALS:
                renderer.camera.zoom *= 1.1
                renderer.camera.zoom = min(
                    renderer.camera.zoom,
                    5.0
                )
                continue

            elif event.key == pygame.K_MINUS:
                renderer.camera.zoom /= 1.1
                renderer.camera.zoom = max(
                    renderer.camera.zoom,
                    0.1
                )
                continue

            elif event.key == pygame.K_F11:
                show_profiler = not show_profiler
                continue

        scene_manager.handle_event(event)

    # Limit catch-up work per rendered frame. If the limit is reached,
    # discard whole overdue steps but retain the fractional remainder.
    # This prevents an overloaded simulation from entering a spiral
    # where catch-up updates make it fall progressively further behind.
    physics_steps = 0

    while (
        accumulator >= FIXED_DT
        and physics_steps < MAX_PHYSICS_STEPS_PER_FRAME
    ):
        scene_manager.update(FIXED_DT)
        accumulator -= FIXED_DT
        physics_steps += 1

    if accumulator >= FIXED_DT:
        accumulator %= FIXED_DT

    keys = pygame.key.get_pressed()

    if keys[pygame.K_LEFT]:
        renderer.camera.move(Vector2(1, 0))

    if keys[pygame.K_RIGHT]:
        renderer.camera.move(Vector2(-1, 0))

    if keys[pygame.K_UP]:
        renderer.camera.move(Vector2(0, 1))

    if keys[pygame.K_DOWN]:
        renderer.camera.move(Vector2(0, -1))

    screen.fill((20, 20, 20))

    scene_manager.draw(renderer)

    menu_text = (
        build_scene_menu(scene_manager)
        + "   R: Reset   H: Scene Help"
    )

    menu = font.render(
        menu_text,
        True,
        (255, 255, 255)
    )

    pygame.draw.rect(
        screen,
        (0, 0, 0),
        (6, 6, 790, 56)
    )

    screen.blit(
        menu,
        (10, 10)
    )

    fps_text = font.render(
        f"FPS: {clock.get_fps():.1f}",
        True,
        (255, 255, 255)
    )

    screen.blit(
        fps_text,
        (10, 35)
    )

    if debug:
        screen.blit(
            debug_menu,
            (10, 60)
        )

    if recording:
        recording_text = font.render(
            "REC",
            True,
            (255, 80, 80)
        )

        screen.blit(
            recording_text,
            (10, 58)
        )

    if show_scene_help:

        current_scene_help = font.render(
            scene_manager.get_current_scene_help(),
            True,
            (200, 200, 200)
        )

        screen.blit(
            current_scene_help,
            (10, 85)
        )

    if show_all_scene_help:

        y = 110

        for entry in scene_manager.get_all_scene_help():

            text = font.render(
                entry,
                True,
                (220, 220, 220)
            )

            screen.blit(
                text,
                (10, y)
            )

            y += 24

    if show_profiler:

        profiler = scene_manager.world.profiler
        averages = profiler.get_averages()

        rows = [
            ("World update", "World update"),
            ("Springs", "Spring updates"),
            ("Body integration", "Body integration"),
            ("Constraint setup", "Constraint setup"),
            ("Constraint batches", "Constraint batch building"),
            ("Constraint solving", "Constraint solving"),
            ("Constraint floor", "Constraint floor resolution"),
            ("Spatial grid", "Spatial grid build"),
            ("Discrete collisions", "Discrete collision detection"),
            ("Swept AABBs", "Swept AABB build"),
            ("CCD tree", "CCD tree build"),
            ("CCD queries", "CCD queries and sweep tests"),
            ("CCD resolution", "CCD resolution"),
            ("Collision resolution", "Collision resolution"),
            ("Velocity / sleep", "Velocity and body sleep"),
            ("Island sleep", "Island sleep")
        ]

        panel_width = 280
        panel_height = 30 + len(rows) * 18

        panel_x = WIDTH - panel_width - 10
        panel_y = 70

        pygame.draw.rect(
            screen,
            (0, 0, 0),
            (
                panel_x,
                panel_y,
                panel_width,
                panel_height
            )
        )

        title = profiler_font.render(
            "PHYSICS PROFILER (average ms)",
            True,
            (255, 220, 100)
        )

        screen.blit(
            title,
            (panel_x + 8, panel_y + 7)
        )

        y = panel_y + 32

        for label, key in rows:

            value = averages.get(key, 0.0)

            label_surface = profiler_font.render(
                label,
                True,
                (220, 220, 220)
            )

            value_surface = profiler_font.render(
                f"{value:.3f} ms",
                True,
                (100, 220, 150)
            )

            screen.blit(
                label_surface,
                (panel_x + 8, y)
            )

            screen.blit(
                value_surface,
                (
                    panel_x + panel_width - value_surface.get_width() - 8,
                    y
                )
            )

            y += 18

    pygame.display.flip()

    if take_screenshot:
        filename = os.path.join(
            screenshot_directory,
            f"screenshot_{screenshot_count:04d}.png"
        )

        renderer.save_screenshot(filename)

        screenshot_count += 1
        take_screenshot = False

    if recording:
        renderer.capture_recording_frame()


pygame.quit()
