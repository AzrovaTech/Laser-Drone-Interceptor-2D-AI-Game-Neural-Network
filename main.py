import pygame
import math
import random
import sys
from data import Data
import inference

pygame.init()

# --------------------------------------------------
# DISPLAY
# --------------------------------------------------

screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
WIDTH, HEIGHT = screen.get_size()
pygame.display.set_caption("Drone Interception Simulator")

clock = pygame.time.Clock()
FPS = 60
my_data = Data()
my_data.data = []
my_data.save()
shooting_angle = 0
# --------------------------------------------------
# COLORS
# --------------------------------------------------

BG = (13, 17, 20)
GRID = (25, 32, 35)
RADAR = (29, 42, 42)

WHITE = (220, 225, 225)
GREEN = (40, 220, 110)
RED = (255, 0, 0)

METAL_DARK = (43, 49, 52)
METAL = (75, 83, 87)
METAL_LIGHT = (112, 120, 122)
BLACK = (15, 18, 19)

# --------------------------------------------------
# GAME SETTINGS
# --------------------------------------------------

DRONE_SPEED = 10
LASER_DURATION = 100  # keep each laser visible for a little over 1 second
SHOOT_INTERVAL = 1000  # fire a few times per second
ROUND_DURATION = 100

TURRET_COLLISION_RADIUS = 43
DRONE_COLLISION_RADIUS = 12

# --------------------------------------------------
# FONTS
# --------------------------------------------------

font_small = pygame.font.SysFont("consolas", 17)
font_medium = pygame.font.SysFont("consolas", 22, bold=True)
font_large = pygame.font.SysFont("consolas", 30, bold=True)

# --------------------------------------------------
# GAME STATE
# --------------------------------------------------

drone_x = WIDTH // 2 + 250
drone_y = HEIGHT // 2 - 150

drone_start = (drone_x, drone_y)

drone_path = []
lasers = []

round_active = False
round_finished = False
allow_to_shoot = False
total_attempts = 0
intercepted = 0
not_intercepted = 0

round_start_time = 0
last_shot_time = 0

# Multiple simultaneous explosions
explosions = []
drone_destroyed = False
turret_destroyed = False

# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def draw_text(text, x, y, color=WHITE, font=font_small):
    surface = font.render(text, True, color)
    screen.blit(surface, (x, y))


def draw_background():
    screen.fill(BG)

    for x in range(0, WIDTH, 50):
        pygame.draw.line(screen, GRID, (x, 0), (x, HEIGHT), 1)

    for y in range(0, HEIGHT, 50):
        pygame.draw.line(screen, GRID, (0, y), (WIDTH, y), 1)

    center = (WIDTH // 2, HEIGHT // 2)

    for radius in range(150, max(WIDTH, HEIGHT), 150):
        pygame.draw.circle(screen, RADAR, center, radius, 1)

    pygame.draw.line(
        screen, RADAR,
        (center[0], 0), (center[0], HEIGHT), 1
    )

    pygame.draw.line(
        screen, RADAR,
        (0, center[1]), (WIDTH, center[1]), 1
    )


# --------------------------------------------------
# HEAVY MACHINE GUN TURRET
# --------------------------------------------------

def draw_gun(x, y):
    pygame.draw.circle(screen, BLACK, (x, y), 39)
    pygame.draw.circle(screen, METAL_DARK, (x, y), 35)
    pygame.draw.circle(screen, METAL, (x, y), 29, 3)

    for i in range(8):
        a = math.radians(i * 45)

        bx = int(x + math.cos(a) * 29)
        by = int(y + math.sin(a) * 29)

        pygame.draw.circle(screen, METAL_LIGHT, (bx, by), 3)

    pygame.draw.circle(screen, METAL_DARK, (x, y), 23)
    pygame.draw.circle(screen, METAL, (x, y), 19, 2)

    rx = x + math.cos(shooting_angle) * 13
    ry = y + math.sin(shooting_angle) * 13

    receiver_surface = pygame.Surface((68, 34), pygame.SRCALPHA)

    pygame.draw.rect(
        receiver_surface, METAL_DARK,
        (4, 5, 58, 24), border_radius=5
    )

    pygame.draw.rect(
        receiver_surface, METAL_LIGHT,
        (10, 5, 45, 3), border_radius=2
    )

    pygame.draw.rect(
        receiver_surface, BLACK,
        (18, 23, 30, 5), border_radius=2
    )

    pygame.draw.rect(
        receiver_surface, METAL,
        (23, 0, 17, 8), border_radius=2
    )

    rotated_receiver = pygame.transform.rotate(
        receiver_surface, -math.degrees(shooting_angle)
    )

    receiver_rect = rotated_receiver.get_rect(
        center=(int(rx), int(ry))
    )

    screen.blit(rotated_receiver, receiver_rect)

    barrel_length = 78

    barrel_start = (
        x + math.cos(shooting_angle) * 26,
        y + math.sin(shooting_angle) * 26
    )

    barrel_end = (
        x + math.cos(shooting_angle) * barrel_length,
        y + math.sin(shooting_angle) * barrel_length
    )

    pygame.draw.line(
        screen, BLACK,
        (int(barrel_start[0]), int(barrel_start[1])),
        (int(barrel_end[0]), int(barrel_end[1])),
        13
    )

    pygame.draw.line(
        screen, METAL_DARK,
        (int(barrel_start[0]), int(barrel_start[1])),
        (int(barrel_end[0]), int(barrel_end[1])),
        9
    )

    pygame.draw.line(
        screen, METAL_LIGHT,
        (int(barrel_start[0]), int(barrel_start[1])),
        (int(barrel_end[0]), int(barrel_end[1])),
        2
    )

    for distance in (39, 58, 70):

        bx = int(x + math.cos(shooting_angle) * distance)
        by = int(y + math.sin(shooting_angle) * distance)

        pygame.draw.circle(screen, METAL, (bx, by), 6, 2)

    muzzle_x = int(barrel_end[0])
    muzzle_y = int(barrel_end[1])

    pygame.draw.circle(screen, BLACK, (muzzle_x, muzzle_y), 8)
    pygame.draw.circle(screen, METAL_LIGHT, (muzzle_x, muzzle_y), 6, 2)
    pygame.draw.circle(screen, BLACK, (muzzle_x, muzzle_y), 3)


# --------------------------------------------------
# DRONE
# --------------------------------------------------

def draw_drone(x, y):

    for angle in (45, 135, 225, 315):

        a = math.radians(angle)

        end_x = int(x + math.cos(a) * 16)
        end_y = int(y + math.sin(a) * 16)

        pygame.draw.line(
            screen, METAL_LIGHT,
            (x, y), (end_x, end_y), 4
        )

        pygame.draw.circle(screen, METAL_DARK, (end_x, end_y), 7)
        pygame.draw.circle(screen, METAL_LIGHT, (end_x, end_y), 6, 1)

    pygame.draw.rect(
        screen, METAL_DARK,
        (x - 9, y - 11, 18, 22),
        border_radius=4
    )

    pygame.draw.rect(
        screen, METAL,
        (x - 5, y - 7, 10, 14),
        border_radius=2
    )

    pygame.draw.line(
        screen, METAL_LIGHT,
        (x, y + 10), (x, y + 17), 3
    )

    pygame.draw.ellipse(
        screen, BLACK,
        (x - 5, y + 15, 10, 19)
    )

    pygame.draw.ellipse(
        screen, METAL,
        (x - 4, y + 16, 8, 16)
    )

    pygame.draw.line(
        screen, METAL_LIGHT,
        (x - 4, y + 19), (x + 4, y + 19), 2
    )

    pygame.draw.line(
        screen, METAL_LIGHT,
        (x - 4, y + 28), (x + 4, y + 28), 2
    )


# --------------------------------------------------
# DRONE TRAJECTORY
# --------------------------------------------------

def draw_drone_path():

    if len(drone_path) > 1:

        pygame.draw.lines(
            screen,
            GREEN,
            False,
            drone_path,
            2
        )

    if drone_path:

        start_x, start_y = drone_path[0]
        pygame.draw.circle(
            screen, GREEN,
            (int(start_x), int(start_y)), 7, 2
        )

        pygame.draw.circle(
            screen, GREEN,
            (int(start_x), int(start_y)), 2
        )


# --------------------------------------------------
# LASER
# --------------------------------------------------

def draw_lasers():
    """Draw bright red laser beams that remain visible for about one second."""
    now = pygame.time.get_ticks()

    for laser in lasers[:]:
        elapsed = now - laser["start"]
        if elapsed > LASER_DURATION:
            lasers.remove(laser)
            continue

        # Keep the beam bright, then fade it near the end of its lifetime.
        fade_start = LASER_DURATION * 0.75
        if elapsed <= fade_start:
            alpha = 255
        else:
            alpha = max(0, int(255 * (1 - (elapsed - fade_start) / (LASER_DURATION - fade_start))))
        start = laser["start_pos"]
        end = laser["end_pos"]

        glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        pygame.draw.line(glow, (255, 0, 0, alpha // 4), start, end, 22)
        pygame.draw.line(glow, (255, 0, 0, alpha // 2), start, end, 12)
        pygame.draw.line(glow, (255, 25, 25, alpha), start, end, 6)
        pygame.draw.line(glow, (255, 220, 220, alpha), start, end, 2)
        screen.blit(glow, (0, 0))


def distance_point_to_segment(px, py, x1, y1, x2, y2):
    """Return the shortest distance from a point to a line segment."""
    dx = x2 - x1
    dy = y2 - y1
    length_squared = dx * dx + dy * dy

    if length_squared == 0:
        return math.hypot(px - x1, py - y1)

    t = ((px - x1) * dx + (py - y1) * dy) / length_squared
    t = max(0, min(1, t))

    closest_x = x1 + t * dx
    closest_y = y1 + t * dy
    return math.hypot(px - closest_x, py - closest_y)


def shoot_laser():
    global last_shot_time
    global shooting_angle

    center_x = WIDTH // 2
    center_y = HEIGHT // 2

    last_positions = []
    last_positions.extend(drone_path[-5:])
    while len(last_positions) < 5:
        last_positions.append(drone_path[-1])
    target_x, target_y = inference.predict(last_positions)

    angle = math.atan2(
        target_y - center_y,
        target_x - center_x
    )

    shooting_angle = angle

    muzzle_distance = 78

    start_x = center_x + math.cos(angle) * muzzle_distance
    start_y = center_y + math.sin(angle) * muzzle_distance

    # Extend the laser far enough to reach the edge of the screen.
    laser_length = math.hypot(WIDTH, HEIGHT) * 1.5
    end_x = start_x + math.cos(angle) * laser_length
    end_y = start_y + math.sin(angle) * laser_length

    lasers.append({
        "start_pos": (int(start_x), int(start_y)),
        "end_pos": (int(end_x), int(end_y)),
        "start": pygame.time.get_ticks()
    })

    last_shot_time = pygame.time.get_ticks()

    # Check whether the drone intersects the laser beam.
    distance = distance_point_to_segment(
        drone_x, drone_y,
        start_x, start_y,
        end_x, end_y
    )

    if distance <= DRONE_COLLISION_RADIUS + 5:
        end_round(True, explosion=True)


# --------------------------------------------------
# EXPLOSION
# --------------------------------------------------

def create_explosion(x, y, scale=1.0):
    """Create an independent explosion; scale controls its size and force."""
    explosion = {
        "x": float(x),
        "y": float(y),
        "start": pygame.time.get_ticks(),
        "scale": scale,
        "particles": []
    }

    for _ in range(int(65 * scale)):
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(1.8, 7.5) * scale
        explosion["particles"].append({
            "x": float(x), "y": float(y),
            "vx": math.cos(angle) * speed,
            "vy": math.sin(angle) * speed,
            "life": random.randint(28, 58),
            "size": random.randint(2, max(3, int(5 * scale)))
        })

    explosions.append(explosion)


def update_explosion():
    now = pygame.time.get_ticks()
    for explosion in explosions[:]:
        for particle in explosion["particles"]:
            particle["x"] += particle["vx"]
            particle["y"] += particle["vy"]
            particle["vx"] *= 0.965
            particle["vy"] *= 0.965
            particle["life"] -= 1

        if now - explosion["start"] > 1250:
            explosions.remove(explosion)


def draw_explosion():
    now = pygame.time.get_ticks()

    for explosion in explosions:
        x, y = int(explosion["x"]), int(explosion["y"])
        scale = explosion["scale"]
        elapsed = now - explosion["start"]

        radius = int(elapsed * 0.34 * scale)
        if 0 < radius < 230 * scale:
            size = radius * 2 + 12
            blast_surface = pygame.Surface((size, size), pygame.SRCALPHA)
            alpha = max(0, 125 - int(elapsed * 0.09))
            pygame.draw.circle(
                blast_surface, (255, 145, 45, alpha),
                (radius + 6, radius + 6), radius, max(2, int(4 * scale))
            )
            screen.blit(blast_surface, (x - radius - 6, y - radius - 6))

        if elapsed < 230:
            flash_radius = max(2, int((58 - elapsed * 0.22) * scale))
            pygame.draw.circle(screen, (255, 225, 155), (x, y), flash_radius)
            pygame.draw.circle(
                screen, (255, 125, 35), (x, y),
                int(flash_radius * 1.55), max(2, int(4 * scale))
            )

        for particle in explosion["particles"]:
            if particle["life"] <= 0:
                continue
            color = random.choice([
                (255, 190, 65), (255, 105, 30),
                (190, 55, 25), (220, 220, 185)
            ])
            pygame.draw.circle(
                screen, color,
                (int(particle["x"]), int(particle["y"])),
                max(1, particle["size"])
            )


# --------------------------------------------------
# HUD
# --------------------------------------------------

def draw_hud():

    panel = pygame.Rect(25, 25, 230, 105)

    pygame.draw.rect(screen, (19, 25, 28), panel)
    pygame.draw.rect(screen, (65, 80, 83), panel, 1)

    draw_text("STATISTICS", 40, 35, GREEN, font_medium)

    draw_text(f"Total Attempts: {total_attempts}", 40, 65)
    draw_text(f"Intercepted: {intercepted}", 40, 85)
    draw_text(f"Not Intercepted: {not_intercepted}", 40, 105)


# --------------------------------------------------
# ROUND MANAGEMENT
# --------------------------------------------------

def start_round():

    global drone_x, drone_y
    global drone_start, drone_path
    global round_active, round_finished
    global round_start_time, total_attempts
    global lasers, last_shot_time
    global explosions, drone_destroyed, turret_destroyed
    global allow_to_shoot
    allow_to_shoot = False

    my_data.data.append([])

    inference.retrain()

    x = random.randint(0,1)
    if x == 0: 
        drone_x = random.randint(0, int((WIDTH / 2)) - 200) 
    else:
        drone_x = random.randint(int((WIDTH / 2)) + 200, WIDTH)

    y = random.randint(0,1)
    if y == 0: 
        drone_y = random.randint(0, int((HEIGHT / 2)) - 200) 
    else:
        drone_y = random.randint(int((HEIGHT / 2)) + 200, HEIGHT)

    while math.hypot(
        drone_x - WIDTH // 2,
        drone_y - HEIGHT // 2
    ) < 180:

        drone_x = random.randint(100, WIDTH - 100)
        drone_y = random.randint(100, HEIGHT - 100)

    drone_start = (drone_x, drone_y)
    drone_path = [drone_start]
    my_data.data[total_attempts-1].append((drone_x, drone_y))

    lasers = []

    explosions = []
    drone_destroyed = False
    turret_destroyed = False

    round_active = True
    round_finished = False

    total_attempts += 1

    round_start_time = pygame.time.get_ticks()
    last_shot_time = round_start_time


def end_round(hit, explosion=False, turret_hit=False):
    global round_active, round_finished
    global intercepted, not_intercepted
    global lasers, drone_destroyed, turret_destroyed

    if not round_active:
        return

    round_active = False
    round_finished = True

    if hit:
        intercepted += 1
    else:
        not_intercepted += 1

    # Keep the final laser visible after the round ends.

    if explosion:
        drone_destroyed = True
        create_explosion(drone_x, drone_y, scale=1.0)

        # Only a physical drone–interceptor collision destroys the interceptor.
        # A bullet hitting the drone must leave the interceptor intact.
        if turret_hit:
            turret_destroyed = True
            create_explosion(WIDTH // 2, HEIGHT // 2, scale=2.15)


# --------------------------------------------------
# MAIN GAME LOOP
# --------------------------------------------------

running = True

while running:

    clock.tick(FPS)

    # EVENTS
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                running = False

            if event.key == pygame.K_SPACE:

                if not round_active:
                    start_round()

            if event.key == pygame.K_r:

                total_attempts = 0
                intercepted = 0
                not_intercepted = 0

    # DRONE MOVEMENT
    if round_active:

        keys = pygame.key.get_pressed()

        if keys[pygame.K_w]:
            drone_y -= DRONE_SPEED
            allow_to_shoot = True
        if keys[pygame.K_s]:
            drone_y += DRONE_SPEED
            allow_to_shoot = True
        if keys[pygame.K_a]:
            drone_x -= DRONE_SPEED
            allow_to_shoot = True
        if keys[pygame.K_d]:
            drone_x += DRONE_SPEED
            allow_to_shoot = True

        drone_x = max(20, min(WIDTH - 20, drone_x))
        drone_y = max(20, min(HEIGHT - 20, drone_y))

        # Record trajectory
        if not drone_path or (
            drone_path[-1][0] != drone_x
            or drone_path[-1][1] != drone_y
        ):

            drone_path.append((drone_x, drone_y))
            my_data.data[total_attempts-1].append((drone_x, drone_y))
            my_data.save()

        # CHECK DRONE-INTERCEPTOR COLLISION
        distance_to_turret = math.hypot(
            drone_x - WIDTH // 2,
            drone_y - HEIGHT // 2
        )

        if distance_to_turret <= (
            TURRET_COLLISION_RADIUS + DRONE_COLLISION_RADIUS
        ):

            end_round(False, explosion=True, turret_hit=True)

        # AUTOMATIC SHOOTING
        current_time = pygame.time.get_ticks()

        if round_active:

            if current_time - last_shot_time >= SHOOT_INTERVAL and len(drone_path) > 10:
                shoot_laser()

            # ROUND TIMEOUT
            elapsed = (current_time - round_start_time) / 1000

            if elapsed >= ROUND_DURATION:
                end_round(False)

    # UPDATE EXPLOSION
    if explosions:
        update_explosion()

    # DRAWING
    draw_background()

    # Keep the complete trajectory visible
    draw_drone_path()

    # Turret
    # Hide the interceptor after its destruction
    if not turret_destroyed:
        draw_gun(
            WIDTH // 2,
            HEIGHT // 2
        )

    # Don't draw the drone after it explodes
    if not drone_destroyed:
        draw_drone(drone_x, drone_y)

    draw_lasers()

    # Explosion animation
    draw_explosion()

    # HUD
    draw_hud()

    # ROUND INFORMATION
    if not round_active and not round_finished:

        message = font_large.render(
            "PRESS SPACE TO START",
            True, WHITE
        )

        screen.blit(
            message,
            message.get_rect(
                center=(WIDTH // 2, HEIGHT - 70)
            )
        )

    elif round_finished:

        message = font_large.render(
            "ROUND FINISHED - PRESS SPACE",
            True, GREEN
        )

        screen.blit(
            message,
            message.get_rect(
                center=(WIDTH // 2, HEIGHT - 70)
            )
        )

    else:

        elapsed = (
            pygame.time.get_ticks() - round_start_time
        ) / 1000

        remaining = max(0, ROUND_DURATION - elapsed)

        timer_text = font_medium.render(
            f"TIME: {remaining:.1f}s",
            True, WHITE
        )

        screen.blit(timer_text, (WIDTH - 170, 35))

    pygame.display.flip()


pygame.quit()
sys.exit()
