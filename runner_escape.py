import pygame
import random
import sys
from collections import deque
import array

# ==========================================
# CONFIGURATION & CONSTANTS
# ==========================================
GRID_SIZE = 15
CELL_SIZE = 40
UI_HEIGHT = 60
WIDTH = GRID_SIZE * CELL_SIZE
HEIGHT = (GRID_SIZE * CELL_SIZE) + UI_HEIGHT

# Colors (R, G, B)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BLUE = (0, 0, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
GRAY = (100, 100, 100)
DARK_GRAY = (40, 40, 40)

# ==========================================
# HELPER FUNCTIONS
# ==========================================
def generate_beep(freq, duration=0.1):
    """
    Generates a simple square wave beep sound using pygame.mixer.Sound.
    Does not require external audio files, making the game portable!
    """
    if not pygame.mixer.get_init():
        return None
        
    try:
        sample_rate, format, channels = pygame.mixer.get_init()
        wave = array.array('h')
        period = int(sample_rate / freq)
        amplitude = 8000 # Keep it under 32767 to avoid clipping
        
        # Generate raw square wave
        for i in range(int(sample_rate * duration)):
            if (i % period) < (period / 2):
                wave.append(amplitude)
            else:
                wave.append(-amplitude)
                
        # Handle stereo vs mono
        if channels == 2:
            stereo = array.array('h')
            for sample in wave:
                stereo.append(sample) # Left channel
                stereo.append(sample) # Right channel
            return pygame.mixer.Sound(buffer=stereo)
        return pygame.mixer.Sound(buffer=wave)
    except Exception as e:
        print(f"Sound generation failed: {e}")
        return None

def check_path(grid, start, end):
    """
    Helper function to check if a valid path exists between start and end.
    Used during grid generation to ensure the level is physically beatable.
    """
    queue = deque([start])
    visited = set([start])
    while queue:
        cx, cy = queue.popleft()
        if (cx, cy) == end:
            return True
        for nx, ny in [(cx, cy - 1), (cx, cy + 1), (cx - 1, cy), (cx + 1, cy)]:
            if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE and grid[ny][nx] == 0:
                if (nx, ny) not in visited:
                    visited.add((nx, ny))
                    queue.append((nx, ny))
    return False

# ==========================================
# CORE GAME FUNCTIONS
# ==========================================
def generate_grid(level=1):
    """
    Generates a 15x15 grid with ~15% random walls.
    Guarantees that the goal and enemies are reachable by verifying paths.
    """
    # Define locations that must not contain walls (spawn points)
    safe_spots = [(0, 0), (GRID_SIZE - 1, GRID_SIZE - 1), (GRID_SIZE // 2, GRID_SIZE // 2)]
    if level >= 2:
        safe_spots.append((GRID_SIZE - 1, 0)) # Top-right enemy
    if level >= 3:
        safe_spots.append((0, GRID_SIZE - 1)) # Bottom-left enemy
        
    while True:
        grid = [[0 for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                # 15% chance to spawn a wall
                if random.random() < 0.15:
                    if (x, y) not in safe_spots:
                        grid[y][x] = 1 # 1 represents a wall
        
        # Verify the player can actually reach the goal
        if not check_path(grid, (0, 0), (GRID_SIZE - 1, GRID_SIZE - 1)):
            continue # If blocked, throw away this grid and try again
            
        # Verify all enemies can reach the player's start position
        all_enemies_reachable = True
        for enemy_pos in safe_spots[2:]:
            if not check_path(grid, enemy_pos, (0, 0)):
                all_enemies_reachable = False
                break
                
        if all_enemies_reachable:
            return grid # We found a valid grid!

def bfs_pathfind(grid, start, goal):
    """
    Finds the shortest path from start to goal using Breadth-First Search (BFS).
    Returns the exact NEXT cell the enemy should move to.
    """
    # 1. Initialize a queue for BFS and add the starting position with an empty path.
    # The queue stores tuples of: (current_position, path_taken_to_reach_it)
    queue = deque()
    queue.append((start, []))
    
    # 2. Keep track of visited cells to prevent infinite loops and redundant checks.
    visited = set()
    visited.add(start)

    while queue:
        # 3. Get the oldest cell from the queue (FIFO ensures Breadth-First exploration)
        current, path = queue.popleft()
        
        # 4. Check if we have reached the goal (the player's position)
        if current == goal:
            if len(path) > 0:
                # 5. Return the very FIRST step in the completed path. 
                # This ensures the enemy only takes one step per turn towards the player.
                return path[0] 
            # If path is empty, we are already at the goal.
            return current
            
        cx, cy = current
        
        # 6. Define possible movement directions: Up, Down, Left, Right
        neighbors = [(cx, cy - 1), (cx, cy + 1), (cx - 1, cy), (cx + 1, cy)]
        
        for nx, ny in neighbors:
            # 7. Check if the neighbor is within the grid boundaries
            if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE:
                # 8. Check if the neighbor is a walkable path (0) and not already visited
                if grid[ny][nx] == 0 and (nx, ny) not in visited:
                    visited.add((nx, ny))
                    # 9. Add the valid neighbor to the queue, appending it to the current path
                    queue.append(((nx, ny), path + [(nx, ny)]))
    
    # 10. If the queue is exhausted and no path is found (e.g., player is fully walled off), 
    # the enemy stays in its current position.
    return start

def handle_input(player, grid):
    """
    Handles player input for movement.
    Waits for a valid key press.
    Returns: (new_position, player_moved_boolean, quit_game_boolean)
    """
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return player, False, True
            
        if event.type == pygame.KEYDOWN:
            px, py = player
            nx, ny = px, py
            
            # Map arrow keys to grid movement
            if event.key == pygame.K_UP:
                ny -= 1
            elif event.key == pygame.K_DOWN:
                ny += 1
            elif event.key == pygame.K_LEFT:
                nx -= 1
            elif event.key == pygame.K_RIGHT:
                nx += 1
            else:
                return player, False, False # Ignore non-arrow keys
                
            # Validate the desired move
            if 0 <= nx < GRID_SIZE and 0 <= ny < GRID_SIZE:
                if grid[ny][nx] == 0: # 0 means no wall
                    return (nx, ny), True, False
                    
            # Valid key pressed but hit a wall/boundary
            return player, False, False
            
    return player, False, False

def draw_grid(screen, grid, player, enemies, goal, moves, level, font):
    """
    Renders the current game state to the screen.
    """
    screen.fill(BLACK)
    
    # 1. Draw the UI panel at the top
    ui_rect = pygame.Rect(0, 0, WIDTH, UI_HEIGHT)
    pygame.draw.rect(screen, DARK_GRAY, ui_rect)
    
    moves_text = font.render(f"Moves: {moves}", True, WHITE)
    level_text = font.render(f"Level: {level}", True, WHITE)
    screen.blit(moves_text, (20, UI_HEIGHT // 2 - moves_text.get_height() // 2))
    screen.blit(level_text, (WIDTH - 120, UI_HEIGHT // 2 - level_text.get_height() // 2))
    
    # 2. Draw the grid cells and walls
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            rect = pygame.Rect(x * CELL_SIZE, y * CELL_SIZE + UI_HEIGHT, CELL_SIZE, CELL_SIZE)
            # Draw cell border
            pygame.draw.rect(screen, DARK_GRAY, rect, 1)
            
            # Draw solid wall
            if grid[y][x] == 1:
                pygame.draw.rect(screen, GRAY, rect)
                
    # 3. Draw the Goal (Green Square)
    goal_rect = pygame.Rect(goal[0] * CELL_SIZE, goal[1] * CELL_SIZE + UI_HEIGHT, CELL_SIZE, CELL_SIZE)
    pygame.draw.rect(screen, GREEN, goal_rect)
    
    # 4. Draw the Player (Blue Square)
    player_rect = pygame.Rect(player[0] * CELL_SIZE, player[1] * CELL_SIZE + UI_HEIGHT, CELL_SIZE, CELL_SIZE)
    pygame.draw.rect(screen, BLUE, player_rect)
    
    # 5. Draw the Enemies (Red Squares)
    for enemy in enemies:
        enemy_rect = pygame.Rect(enemy[0] * CELL_SIZE, enemy[1] * CELL_SIZE + UI_HEIGHT, CELL_SIZE, CELL_SIZE)
        pygame.draw.rect(screen, RED, enemy_rect)
        
    pygame.display.flip()

def show_screen(screen, title, subtitle, font_large, font_small):
    """
    Displays a full-screen message (Start, Win, Lose) and waits for a key press.
    """
    screen.fill(BLACK)
    title_surface = font_large.render(title, True, WHITE)
    sub_surface = font_small.render(subtitle, True, GRAY)
    
    # Center text
    screen.blit(title_surface, (WIDTH // 2 - title_surface.get_width() // 2, HEIGHT // 2 - 50))
    screen.blit(sub_surface, (WIDTH // 2 - sub_surface.get_width() // 2, HEIGHT // 2 + 30))
    
    pygame.display.flip()
    
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                waiting = False

# ==========================================
# MAIN LOOP
# ==========================================
def main():
    # Initialize Pygame and audio mixer
    pygame.init()
    pygame.mixer.init()
    
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Runner Escape")
    
    # Fonts
    font_small = pygame.font.SysFont(None, 36)
    font_large = pygame.font.SysFont(None, 72)
    
    # Pre-generate custom sound effects (Bonus Feature)
    snd_move = generate_beep(440, 0.05)  # Short beep for movement
    snd_win = generate_beep(880, 0.3)    # Higher pitched beep for winning
    snd_lose = generate_beep(220, 0.4)   # Lower pitched beep for game over
    
    def play_sound(snd):
        if snd:
            snd.play()

    # Show Start Screen
    show_screen(screen, "RUNNER ESCAPE", "Press any key to start", font_large, font_small)
    
    level = 1
    
    while True:
        # Initialize level state
        grid = generate_grid(level)
        player = (0, 0) # Top-left
        goal = (GRID_SIZE - 1, GRID_SIZE - 1) # Bottom-right
        
        # Add enemies dynamically based on the current level
        enemies = [(GRID_SIZE // 2, GRID_SIZE // 2)] # Center enemy
        if level >= 2:
            enemies.append((GRID_SIZE - 1, 0)) # Top-right enemy
        if level >= 3:
            enemies.append((0, GRID_SIZE - 1)) # Bottom-left enemy
            
        moves = 0
        state = "PLAYING"
        
        # Show level intro
        show_screen(screen, f"LEVEL {level}", "Use Arrow Keys to reach the Green Goal!", font_large, font_small)
        
        while state == "PLAYING":
            # Render current state
            draw_grid(screen, grid, player, enemies, goal, moves, level, font_small)
            
            # Wait for player input
            new_player, moved, quit_game = handle_input(player, grid)
            
            if quit_game:
                pygame.quit()
                sys.exit()
                
            if moved:
                # Update player state
                player = new_player
                moves += 1
                play_sound(snd_move)
                
                # Check Win condition (Player reached goal)
                if player == goal:
                    state = "WIN"
                    draw_grid(screen, grid, player, enemies, goal, moves, level, font_small)
                    play_sound(snd_win)
                    pygame.time.delay(500) # Short pause before next screen
                    break
                    
                # Check Lose condition BEFORE enemies move (Player walked into an enemy)
                if player in enemies:
                    state = "LOSE"
                    draw_grid(screen, grid, player, enemies, goal, moves, level, font_small)
                    play_sound(snd_lose)
                    pygame.time.delay(500)
                    break
                    
                # Enemy Turn (AI Execution)
                new_enemies = []
                for enemy in enemies:
                    # AI recalculates path every single turn using BFS
                    next_step = bfs_pathfind(grid, enemy, player)
                    new_enemies.append(next_step)
                enemies = new_enemies
                
                # Check Lose condition AFTER enemies move (Enemy caught the player)
                if player in enemies:
                    state = "LOSE"
                    draw_grid(screen, grid, player, enemies, goal, moves, level, font_small)
                    play_sound(snd_lose)
                    pygame.time.delay(500)
                    break

        # Handle End of Level Status
        if state == "WIN":
            show_screen(screen, "YOU WIN!", f"Level {level} cleared in {moves} moves. Press key for next.", font_large, font_small)
            level += 1 # Progress to next level
        elif state == "LOSE":
            show_screen(screen, "GAME OVER", f"Caught on Level {level} after {moves} moves. Press key to restart level.", font_large, font_small)
            # Level is not reset, so the player retries the current level

if __name__ == "__main__":
    main()