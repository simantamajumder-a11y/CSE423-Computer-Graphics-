from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import random
import time
import random

snow_particles = []
rain_particles = []
MAZE_SIZE = 15
CELL_SIZE = 40
WALL_HEIGHT = 60
PLAYER_SIZE = 20
ZOMBIE_SIZE = 18
BULLET_SIZE = 5
BULLET_SPEED = 18
ZOMBIE_SPEED = 1.0
camera_height = 200
PLAYER_SPEED = 0.15
camera_angle = 0.05
player_pov = False
player_life = 5
cheat_mode = False

MYSTERY_BOX_COUNT = 5
mystery_boxes = []
alive_zombies_count = 5

class GameState:
    PLAYING = 0
    WON = 1
    LOST = 2

# Game variables
game_state = GameState.PLAYING
player_pos = [1.5, 1.5]
player_angle = 0.0
camera_pos = [0, 0, 120]
camera_angle = 45.0
camera_follow = True
camera_height = 60
camera_distance = 80
door_wall = None
weather_mode = None
day_night_mode = 'day'
maze = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,0,0,0,0,0,0,0,1,0,0,0,0,0,1],
    [1,0,1,1,0,1,1,0,1,0,1,1,0,1,1],
    [1,0,0,1,0,0,0,0,0,0,0,1,0,0,1],
    [1,1,0,1,1,1,0,1,1,1,0,1,0,1,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,0,1,0,1,1,1,0,0,0,1,1,1,0,1],
    [1,0,0,0,0,0,0,0,1,0,0,0,0,0,1],
    [1,0,1,1,1,0,1,0,1,0,1,0,1,1,1],
    [1,0,0,0,0,0,0,0,1,0,1,0,0,0,1],
    [1,1,1,0,1,1,1,0,1,0,1,1,1,0,1],
    [1,0,0,0,0,0,0,0,1,0,0,0,0,0,1],
    [1,0,1,1,1,0,1,1,1,1,1,0,1,1,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
]

def bfs_next_step(start, goal):
    """Returns the next (x, y) step from start towards goal using BFS, or None if blocked."""
    sx, sy = int(start[0]), int(start[1])
    gx, gy = int(goal[0]), int(goal[1])
    if (sx, sy) == (gx, gy):
        return None
    queue = [(sx, sy)]
    visited = set()
    visited.add((sx, sy))
    parent = {}
    found = False
    while queue:
        x, y = queue.pop(0)
        if (x, y) == (gx, gy):
            found = True
            break
        for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]:
            nx, ny = x+dx, y+dy
            if 0 <= nx < MAZE_SIZE and 0 <= ny < MAZE_SIZE and maze[ny][nx]==0 and (nx, ny) not in visited:
                visited.add((nx, ny))
                parent[(nx, ny)] = (x, y)
                queue.append((nx, ny))
    if not found:
        return None
    x, y = gx, gy
    path = []
    while (x, y) != (sx, sy):
        path.append((x, y))
        x, y = parent[(x, y)]
    path.reverse()
    return path[0] if path else None

class Zombie:
    def __init__(self, x, y):
        self.x = float(x) + 0.5
        self.y = float(y) + 0.5
        self.alive = True

    def update(self, dt):
        if not self.alive: return
        if cheat_mode:
            angle = random.uniform(0, 2*math.pi)
            step_x = math.cos(angle) * ZOMBIE_SPEED * dt
            step_y = math.sin(angle) * ZOMBIE_SPEED * dt
            new_x = self.x + step_x
            new_y = self.y + step_y
            if is_position_valid(new_x, new_y):
                self.x = new_x
            elif is_position_valid(new_x, self.y):
                self.x = new_x
            elif is_position_valid(self.x, new_y):
                self.y = new_y
        else:
            next_cell = bfs_next_step((self.x, self.y), (player_pos[0], player_pos[1]))
            if next_cell:
                tx, ty = next_cell
                dx = tx + 0.5 - self.x
                dy = ty + 0.5 - self.y
                dist = math.sqrt(dx*dx + dy*dy)
                if dist > 0.01:
                    step = min(ZOMBIE_SPEED * dt, dist)
                    self.x += dx/dist * step
                    self.y += dy/dist * step
            else:
                dx = player_pos[0] - self.x
                dy = player_pos[1] - self.y
                dist = math.sqrt(dx*dx + dy*dy)
                if dist > 0.01:
                    step = min(ZOMBIE_SPEED * dt, dist)
                    self.x += dx/dist * step
                    self.y += dy/dist * step
        dx = player_pos[0] - self.x
        dy = player_pos[1] - self.y
        dist = math.sqrt(dx*dx + dy*dy)
        if dist < 0.6:
            global player_life
            player_life -= 1
            empty_cells = [(x, y) for y in range(1, MAZE_SIZE-1) for x in range(1, MAZE_SIZE-1)
                             if maze[y][x] == 0 and (abs(x-player_pos[0])>2 or abs(y-player_pos[1])>2)]
            if empty_cells:
                rx, ry = random.choice(empty_cells)
                self.x = rx + 0.5
                self.y = ry + 0.5
            if player_life <= 0:
                global game_state
                game_state = GameState.LOST

class Bullet:
    def __init__(self, x, y, angle):
        self.x = float(x)
        self.y = float(y)
        self.angle = angle
        self.alive = True
        self.life_time = 2.0
    
    def update(self, dt):
        global alive_zombies_count
        if not self.alive: return
        self.life_time -= dt
        if self.life_time <= 0: 
            self.alive = False
            return
        speed = BULLET_SPEED * dt
        self.x += math.cos(math.radians(self.angle)) * speed
        self.y += math.sin(math.radians(self.angle)) * speed
        if not is_position_valid(self.x, self.y):
            self.alive = False
            return
        for z in zombies:
            if z.alive and (self.x-z.x)**2 + (self.y-z.y)**2 < 0.4:
                z.alive = False
                alive_zombies_count -= 1
                empty_cells = [(x, y) for y in range(1, MAZE_SIZE-1) for x in range(1, MAZE_SIZE-1)
                                 if maze[y][x] == 0 and (abs(x-player_pos[0])>2 or abs(y-player_pos[1])>2)]
                if empty_cells:
                    rx, ry = random.choice(empty_cells)
                    z.x = rx + 0.5
                    z.y = ry + 0.5
                    z.alive = True
                    alive_zombies_count += 1
                self.alive = False
                break
        for box in mystery_boxes:
            if not box['opened']:
                bx, by = box['x']+0.5, box['y']+0.5
                if (abs(self.x - bx) < 0.5) and (abs(self.y - by) < 0.5):
                    box['hits'] += 1
                    if box['hits'] >= 5:
                        box['opened'] = True
                    self.alive = False
                    break

zombies = []
bullets = []
last_time = 0

def initialize_game():
    global zombies, bullets, game_state, player_pos, player_angle, last_time, camera_height, player_life, alive_zombies_count
    zombies.clear()
    bullets.clear()
    game_state = GameState.PLAYING
    alive_zombies_count = 5
    

    empty_cells = [(x, y) for y in range(1, MAZE_SIZE-1) for x in range(1, MAZE_SIZE-1) if maze[y][x] == 0]
    if empty_cells:
        px, py = random.choice(empty_cells)
        player_pos[:] = [px + 0.5, py + 0.5]
    else:
        player_pos[:] = [1.5, 1.5]
        
    player_angle = 0
    camera_height = 200
    player_life = 5
    last_time = time.time()
    
    empty_cells = [(x, y) for y in range(1, MAZE_SIZE-1) for x in range(1, MAZE_SIZE-1) if maze[y][x] == 0 and (x, y) != (int(player_pos[0]), int(player_pos[1]))]
    random.shuffle(empty_cells)
    
    for i in range(5):
        if empty_cells:
            x, y = empty_cells.pop(0)
            zombies.append(Zombie(x, y))
    place_mystery_boxes()

def is_wall_corner(x, y):
    """Return True if wall at (x, y) is a corner (has two adjacent empty cells at a right angle)."""
    if maze[y][x] != 1:
        return False
    # Check all four corner patterns
    # Top-left
    if y > 0 and x > 0 and maze[y-1][x] == 0 and maze[y][x-1] == 0:
        return True
    # Top-right
    if y > 0 and x < MAZE_SIZE - 1 and maze[y-1][x] == 0 and maze[y][x+1] == 0:
        return True
    # Bottom-left
    if y < MAZE_SIZE - 1 and x > 0 and maze[y+1][x] == 0 and maze[y][x-1] == 0:
        return True
    # Bottom-right
    if y < MAZE_SIZE - 1 and x < MAZE_SIZE - 1 and maze[y+1][x] == 0 and maze[y][x+1] == 0:
        return True
    return False

def place_mystery_boxes():
    global mystery_boxes
    wall_corners = [(x, y) for y in range(1, MAZE_SIZE-1) for x in range(1, MAZE_SIZE-1)
                     if is_wall_corner(x, y)]
    if len(wall_corners) < MYSTERY_BOX_COUNT:
        chosen = wall_corners
    else:
        chosen = []
        available = wall_corners[:]
        chosen.append(random.choice(available))
        available.remove(chosen[0])
        for _ in range(MYSTERY_BOX_COUNT-1):
            max_dist = -1
            best_cell = None
            for cell in available:
                min_dist = min((cell[0]-c[0])**2 + (cell[1]-c[1])**2 for c in chosen)
                if min_dist > max_dist:
                    max_dist = min_dist
                    best_cell = cell
            if best_cell:
                chosen.append(best_cell)
                available.remove(best_cell)
    
    box_contents = ['stick'] * 3 + ['bomb'] * 2
    random.shuffle(box_contents)
    
    mystery_boxes = []
    for i, (x, y) in enumerate(chosen):
        content = box_contents[i] if i < len(box_contents) else 'stick'
        mystery_boxes.append({'x': x, 'y': y, 'hits': 0, 'opened': False, 'content': content})

def draw_mystery_boxes():
    glDisable(GL_DEPTH_TEST)
    for box in mystery_boxes:
        px = box['x'] * CELL_SIZE + CELL_SIZE/2
        py = box['y'] * CELL_SIZE + CELL_SIZE/2
        pz = 30 
        glPushMatrix()
        glTranslatef(px, py, pz)
        if box['opened']:
            glColor3f(1, 1, 0.2)
            glutSolidCube(18)
            glColor3f(0,0,0)
            glRasterPos3f(-6, -6, 10)
            for c in b"O": glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, c)
            glRasterPos3f(-6, -6, 0)
            for c in b"P": glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, c)
            glRasterPos3f(-6, -6, -10)
            for c in b"E": glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, c)
            glRasterPos3f(-6, -6, -20)
            for c in b"N": glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, c)
        else:
            glColor3f(0.812, 0.710, 0.231)
            glutSolidCube(18)
            
            if box['content'] == 'stick':
                glPushMatrix()
                glColor3f(0.600, 0.396, 0.082)
                glRotatef(45, 0, 0, 1)
                glScalef(0.3, 1.5, 0.3)
                glutSolidCube(8)
                glPopMatrix()
            else:  # bomb
                # Draw red bomb
                glPushMatrix()
                glColor3f(1.0, 0.0, 0.0)
                glutSolidSphere(6, 10, 10)
                
                # Draw black wire
                glColor3f(0.0, 0.0, 0.0)
                glTranslatef(0, 0, 6)
                glRotatef(90, 1, 0, 0)
                gluCylinder(gluNewQuadric(), 0.5, 0.5, 8, 8, 8)
                glPopMatrix()
        glPopMatrix()
    glEnable(GL_DEPTH_TEST)

def is_position_valid(x, y, radius=0.20):
    for dx in [-radius, radius]:
        for dy in [-radius, radius]:
            mx, my = int(x + dx), int(y + dy)
            if not (0 <= mx < MAZE_SIZE and 0 <= my < MAZE_SIZE and maze[my][mx] == 0):
                return False
    return True

def draw_weather():
    global snow_particles, rain_particles

    if weather_mode == 'snow':
        if len(snow_particles) < 100:
            for _ in range(100 - len(snow_particles)):
                snow_particles.append([random.uniform(0, MAZE_SIZE*CELL_SIZE),
                                         random.uniform(0, MAZE_SIZE*CELL_SIZE),
                                         random.uniform(80, 200)])
        glDisable(GL_LIGHTING)
        glColor3f(1,1,1)
        glPointSize(5)
        glBegin(GL_POINTS)
        for p in snow_particles:
            glVertex3f(p[0], p[1], p[2])
        glEnd()
        glEnable(GL_LIGHTING)

        for p in snow_particles:
            p[2] -= 1
            if p[2] < 0:
                p[0] = random.uniform(0, MAZE_SIZE*CELL_SIZE)
                p[1] = random.uniform(0, MAZE_SIZE*CELL_SIZE)
                p[2] = random.uniform(120, 500)

    elif weather_mode == 'rain':
        if len(rain_particles) < 300:
            for _ in range(300 - len(rain_particles)):
                rain_particles.append([random.uniform(0, MAZE_SIZE*CELL_SIZE),
                                         random.uniform(0, MAZE_SIZE*CELL_SIZE),
                                         random.uniform(200, 900)])
        glDisable(GL_LIGHTING)
        glColor3f(0.8,0.8,1)
        glLineWidth(4)
        glBegin(GL_LINES)
        for p in rain_particles:
            glVertex3f(p[0], p[1], p[2])
            glVertex3f(p[0], p[1], p[2]-14)
        glEnd()
        glLineWidth(1)
        glEnable(GL_LIGHTING)
        for p in rain_particles:
            p[2] -= 4
            if p[2] < 0:
                p[0] = random.uniform(0, MAZE_SIZE*CELL_SIZE)
                p[1] = random.uniform(0, MAZE_SIZE*CELL_SIZE)
                p[2] = random.uniform(120, 200)

def apply_day_night():
    if day_night_mode == 'day':
        # Blue sky gradient
        glClearColor(0.3, 0.7, 1.0, 1.0)
        # Brighter sunlight
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [1.2, 1.1, 0.9, 1.0])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0.6, 0.6, 0.5, 1.0])
        glLightfv(GL_LIGHT0, GL_POSITION, [MAZE_SIZE * CELL_SIZE / 2, MAZE_SIZE * CELL_SIZE / 2, 800, 1.0])
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT, GL_AMBIENT_AND_DIFFUSE)
    else:
        glClearColor(0.05, 0.05, 0.15, 1.0)
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.2, 0.2, 0.4, 1.0])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0.1, 0.1, 0.2, 1.0])

# Drawing
def draw_text(x,y,text,font=GLUT_BITMAP_HELVETICA_18):
    glDisable(GL_LIGHTING)
    glColor3f(1,1,1)
    glWindowPos2f(x,y)
    for c in text: glutBitmapCharacter(font, ord(c))
    glEnable(GL_LIGHTING)

def draw_floor():
    for y in range(MAZE_SIZE):
        for x in range(MAZE_SIZE):
            if maze[y][x]==0:
                glBegin(GL_QUADS)
                glColor3f(0.85, 0.1 + 0.05*((x+y)%2), 0.5)
                px,py=x*CELL_SIZE,y*CELL_SIZE
                glVertex3f(px,py,0)
                glVertex3f(px+CELL_SIZE,py,0)
                glVertex3f(px+CELL_SIZE,py+CELL_SIZE,0)
                glVertex3f(px,py+CELL_SIZE,0)
                glEnd()

def label_wall_sections():
    """Assign a unique section id to each connected wall section."""
    section_map = [[-1 for _ in range(MAZE_SIZE)] for _ in range(MAZE_SIZE)]
    section_id = 0
    for y in range(MAZE_SIZE):
        for x in range(MAZE_SIZE):
            if maze[y][x] == 1 and section_map[y][x] == -1:
                # BFS to fill this section
                queue = [(x, y)]
                section_map[y][x] = section_id
                while queue:
                    cx, cy = queue.pop(0)
                    for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]:
                        nx, ny = cx+dx, cy+dy
                        if 0 <= nx < MAZE_SIZE and 0 <= ny < MAZE_SIZE:
                            if maze[ny][nx] == 1 and section_map[ny][nx] == -1:
                                section_map[ny][nx] = section_id
                                queue.append((nx, ny))
                section_id += 1
    return section_map, section_id

wall_section_map, wall_section_count = label_wall_sections()
wall_palette = [
    (0.09, 0.23, 0.1), # teal
    (0.85, 0.1, 0.5),   # pink
    (0.98, 0.82, 0.09), # yellow
    (0.13, 0.7, 0.4),   # green
    (0.8, 0.0, 0.2),    # red
    (0.5, 0.3, 0.7),    # purple
    (0.2, 0.2, 0.2),    # dark gray
    (0.1, 0.5, 0.8),    # blue
    (0.9, 0.4, 0.1),    # orange
    (0.4, 0.9, 0.2),    # lime
    (0.7, 0.7, 0.7),    # light gray
    (0.9, 0.1, 0.1),    # bright red
    (0.1, 0.9, 0.7),    # aqua
    (0.7, 0.5, 0.2),    # brown
    (0.6, 0.2, 0.6),    # magenta
]

def draw_maze():
    wall_thickness = CELL_SIZE * 1
    brick_height = 20
    brick_length = 20
    for y in range(MAZE_SIZE):
        for x in range(MAZE_SIZE):
            if maze[y][x]==1:
                px = x*CELL_SIZE + CELL_SIZE/2
                py = y*CELL_SIZE + CELL_SIZE/2
                section_id = wall_section_map[y][x]
                is_door = door_wall and (x, y) == door_wall
                if is_door:
                    color = (0.2, 0.2, 1.0)  # Blue for the door wall
                else:
                    color = wall_palette[section_id % len(wall_palette)]
                glPushMatrix()
                glTranslatef(px, py, WALL_HEIGHT/2)
                glScalef(CELL_SIZE, wall_thickness, WALL_HEIGHT)
                glColor3f(*color)
                glutSolidCube(1)
                glPopMatrix()

                # Draw the door as a half-height blue rectangle in the wall
                if is_door:
                    glPushMatrix()
                    glTranslatef(px, py, WALL_HEIGHT/4)  # Half the wall height
                    glScalef(CELL_SIZE * 0.6, wall_thickness + 0.1, WALL_HEIGHT/2)
                    glColor3f(0.2, 0.2, 1.0)
                    glutSolidCube(1)
                    glPopMatrix()

                for face in range(4):
                    glPushMatrix()
                    glTranslatef(px, py, 0)
                    if face == 0:
                        glTranslatef(0, wall_thickness/2, 0)
                    elif face == 1:
                        glTranslatef(0, -wall_thickness/2, 0)
                    elif face == 2:
                        glRotatef(90, 0, 0, 1)
                        glTranslatef(0, wall_thickness/2, 0)
                    else:
                        glRotatef(90, 0, 0, 1)
                        glTranslatef(0, -wall_thickness/2, 0)
                    glColor3f(0.1, 0.05, 0.05)
                    glLineWidth(2)
                    glBegin(GL_LINES)

                    for h in range(0, int(WALL_HEIGHT)+1, brick_height):
                        glVertex3f(-CELL_SIZE/2, 0, h)
                        glVertex3f(CELL_SIZE/2, 0, h)

                    row = 0
                    for h in range(0, int(WALL_HEIGHT), brick_height):
                        offset = (brick_length//2) if (row%2==1) else 0
                        for l in range(offset, int(CELL_SIZE), brick_length):
                            glVertex3f(-CELL_SIZE/2 + l, 0, h)
                            glVertex3f(-CELL_SIZE/2 + l, 0, h+brick_height)
                        row += 1
                    glEnd()
                    glLineWidth(1)
                    glPopMatrix()

def draw_player():
    px, py = player_pos[0] * CELL_SIZE, player_pos[1] * CELL_SIZE
    
    glPushMatrix()
    glTranslatef(px, py, 0)
    glRotatef(player_angle, 0, 0, 1)
    
    # DrawBody
    glPushMatrix()
    glTranslatef(0, 0, 15)
    glColor3f(0.2, 0.5, 0.2)
    glScalef(0.8, 0.6, 1.2)
    glutSolidCube(12)
    glPopMatrix()
    
    # Draw Head
    glPushMatrix()
    glTranslatef(0, 0, 25)
    glColor3f(0.9, 0.7, 0.6)
    glutSolidSphere(6, 10, 10)
    glPopMatrix()
    
    # Draw Helmet
    glPushMatrix()
    glTranslatef(0, 0, 28)
    glColor3f(0.15, 0.4, 0.15)
    glScalef(1.1, 1.1, 0.7)
    glutSolidSphere(6, 8, 8)
    glPopMatrix()
    
    # Draw Arms
    
    # Right arm (holding gun)
    glPushMatrix()
    glTranslatef(5, 5, 15)
    glRotatef(-20, 0, 1, 0)
    glColor3f(0.2, 0.5, 0.2)
    gluCylinder(gluNewQuadric(), 2.5, 2, 10, 8, 8)
    glPopMatrix()
    

    # Left hand
    glPushMatrix()
    glTranslatef(8, -8, 12)
    glColor3f(0.9, 0.7, 0.6)
    glutSolidSphere(2, 6, 6)
    glPopMatrix()
    
    # Right hand
    glPushMatrix()
    glTranslatef(8, 8, 12)
    glColor3f(0.9, 0.7, 0.6)
    glutSolidSphere(2, 6, 6)
    glPopMatrix()
    
    # Left leg
    glPushMatrix()
    glTranslatef(-4, 0, 2)
    glColor3f(0.2, 0.5, 0.2)
    gluCylinder(gluNewQuadric(), 3, 2.5, 12, 8, 8)
    glPopMatrix()
    
    # Right leg
    glPushMatrix()
    glTranslatef(4, 0, 2)
    glColor3f(0.2, 0.5, 0.2)
    gluCylinder(gluNewQuadric(), 3, 2.5, 12, 8, 8)
    glPopMatrix()
    
    # Left boot
    glPushMatrix()
    glTranslatef(-4, 1, 1)
    glColor3f(0.1, 0.1, 0.1)
    glScalef(1.2, 1.5, 0.8)
    glutSolidCube(4)
    glPopMatrix()
    
    # Right boot
    glPushMatrix()
    glTranslatef(4, 1, 1)
    glColor3f(0.1, 0.1, 0.1)
    glScalef(1.2, 1.5, 0.8)
    glutSolidCube(4)
    glPopMatrix()
    
    # DrawRifle
    glPushMatrix()
    glTranslatef(9, 0, 13)
    glScalef(0.6, 0.6, 0.6)
    
    # Gun barrel 
    glPushMatrix()
    glColor3f(0.1, 0.1, 0.1)
    glRotatef(90, 0, 1, 0)
    gluCylinder(gluNewQuadric(), 0.6, 0.6, 10, 8, 8) 
    glPopMatrix()
    # Gun body
    glPushMatrix()
    glTranslatef(-4, 0, 0)
    glColor3f(0.15, 0.15, 0.15)
    glScalef(1.5, 0.8, 0.6) 
    glutSolidCube(3)
    glPopMatrix()
    
    # Gun handle
    glPushMatrix()
    glTranslatef(-2.5, 0, -2)
    glColor3f(0.1, 0.1, 0.1)
    glScalef(0.6, 1.0, 1.2)
    glutSolidCube(2)
    glPopMatrix()
    
    # Gun trigger
    glPushMatrix()
    glTranslatef(-1.5, 0, -0.5)
    glColor3f(0.1, 0.1, 0.1)
    glScalef(1.2, 0.4, 0.6)
    glutSolidCube(1.5)
    glPopMatrix()
    
    # Muzzle flash 
    glPushMatrix()
    glTranslatef(10, 0, 0) 
    glColor3f(0.05, 0.05, 0.05)
    glRotatef(90, 0, 1, 0)
    gluCylinder(gluNewQuadric(), 0.8, 0.8, 1.5, 6, 6) 
    glPopMatrix()
    
    glPopMatrix()
    
    # Draw tactical vest
    glPushMatrix()
    glTranslatef(0, -2, 15)
    glColor3f(0.15, 0.3, 0.15)
    glScalef(0.9, 0.4, 1.3)
    glutSolidCube(10)
    glPopMatrix()
    
    # Draw belt
    glPushMatrix()
    glTranslatef(0, 0, 8)
    glColor3f(0.1, 0.08, 0.05)
    glScalef(1.1, 0.8, 0.3)
    glutSolidCube(8)
    glPopMatrix()
    
    glPopMatrix()

def draw_zombies():
    for z in zombies:
        if z.alive:
            px,py=z.x*CELL_SIZE,z.y*CELL_SIZE
            glPushMatrix()
            glTranslatef(px, py, 0)
            glRotatef(math.degrees(math.atan2(player_pos[1] - z.y, player_pos[0] - z.x)), 0, 0, 1)
            
            # Draw Zombie Body
            glPushMatrix()
            glTranslatef(0, 0, 15)
            glColor3f(0.274, 0.263, 0.231)
            glScalef(0.8, 0.6, 1.2)
            glutSolidCube(10)
            glPopMatrix()
            
            # Draw Zombie Head
            glPushMatrix()
            glTranslatef(0, 0, 25)
            glColor3f(0.7, 0.3, 0.3)
            glutSolidSphere(5, 10, 10)
            glPopMatrix()
            
            # Draw Zombie Arms
            glPushMatrix()
            glTranslatef(5, 5, 15)
            glColor3f(0.274, 0.263, 0.231)
            gluCylinder(gluNewQuadric(), 2, 1.5, 10, 8, 8)
            glPopMatrix()

            glPushMatrix()
            glTranslatef(5, -5, 15)
            glColor3f(0.274, 0.263, 0.231)
            gluCylinder(gluNewQuadric(), 2, 1.5, 10, 8, 8)
            glPopMatrix()

            # Draw Zombie Legs
            glPushMatrix()
            glTranslatef(-3, 0, 2)
            glColor3f(0.1, 0.1, 0.1)
            gluCylinder(gluNewQuadric(), 2.5, 2, 10, 8, 8)
            glPopMatrix()

            glPushMatrix()
            glTranslatef(3, 0, 2)
            glColor3f(0.1, 0.1, 0.1)
            gluCylinder(gluNewQuadric(), 2.5, 2, 10, 8, 8)
            glPopMatrix()
            
            glPopMatrix()


def draw_bullets():
    for b in bullets:
        if b.alive:
            px,py=b.x*CELL_SIZE,b.y*CELL_SIZE
            glPushMatrix()
            glTranslatef(px,py,15)
            glColor3f(1,1,0)
            glutSolidSphere(BULLET_SIZE,8,8)
            glPopMatrix()

def initialize_game():
    global zombies, bullets, game_state, player_pos, player_angle, last_time, camera_height, player_life, alive_zombies_count
    zombies.clear()
    bullets.clear()
    game_state = GameState.PLAYING
    alive_zombies_count = 5

    empty_cells = [(x, y) for y in range(1, MAZE_SIZE-1) for x in range(1, MAZE_SIZE-1) if maze[y][x] == 0]
    if empty_cells:
        px, py = random.choice(empty_cells)
        player_pos[:] = [px + 0.5, py + 0.5]
    else:
        player_pos[:] = [1.5, 1.5]
        
    player_angle = 0
    camera_height = 200
    player_life = 5
    last_time = time.time()
    
    empty_cells = [(x, y) for y in range(1, MAZE_SIZE-1) for x in range(1, MAZE_SIZE-1) if maze[y][x] == 0 and (x, y) != (int(player_pos[0]), int(player_pos[1]))]
    random.shuffle(empty_cells)
    
    for i in range(5):
        if empty_cells:
            x, y = empty_cells.pop(0)
            zombies.append(Zombie(x, y))
    place_mystery_boxes()
    place_door_wall()  # Place the door wall

# Camera
def setup_camera():
    """Set up the camera with better positioning"""
    global camera_distance, camera_height

    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(60, 1000 / 800, 0.1, 2000)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()

    px = player_pos[0] * CELL_SIZE
    py = player_pos[1] * CELL_SIZE

    if camera_follow:
        cam_x = px - math.cos(math.radians(player_angle)) * camera_distance
        cam_y = py - math.sin(math.radians(player_angle)) * camera_distance
        cam_z = camera_height

        gluLookAt(cam_x, cam_y, cam_z,
                  px, py, 0,
                  0, 0, 1)
    else:
        gluLookAt(camera_pos[0], camera_pos[1], camera_pos[2],
                  px, py, 0,
                  0, 0, 1)

def setup_lighting():
    glEnable(GL_LIGHTING)
    glEnable(GL_LIGHT0)

    glLightfv(GL_LIGHT0, GL_AMBIENT, [0.4, 0.4, 0.4, 1.0])
    glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.9, 0.9, 0.9, 1.0])
    glLightfv(GL_LIGHT0, GL_SPECULAR, [1.0, 1.0, 1.0, 1.0])
    glLightfv(GL_LIGHT0, GL_POSITION, [MAZE_SIZE * CELL_SIZE / 2, MAZE_SIZE * CELL_SIZE / 2, 500, 1.0])

    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT, GL_AMBIENT_AND_DIFFUSE)


def update_game():
    global last_time, game_state
    t = time.time(); dt = t - last_time; last_time = t
    if dt > 0.05: dt = 0.05
    if game_state != GameState.PLAYING: return
    for z in zombies: z.update(dt)
    for b in bullets: b.update(dt)
    bullets[:] = [b for b in bullets if b.alive]

    # Win if player is directly adjacent (not diagonal) to the blue wall door
    if door_wall:
        px, py = int(player_pos[0]), int(player_pos[1])
        dx = abs(px - door_wall[0])
        dy = abs(py - door_wall[1])
        if (dx == 1 and dy == 0) or (dx == 0 and dy == 1):
            game_state = GameState.WON
# Input
def keyboardListener(key, x, y):
    global player_angle, weather_mode, day_night_mode, cheat_mode
    
    ROTATION_SPEED = 5.0
    
    if key in [b'o', b'O']:
        cheat_mode = not cheat_mode
    
    if key in [b'r', b'R']:
        if game_state == GameState.WON or game_state == GameState.LOST:
            initialize_game()
            
    if game_state == GameState.PLAYING:
        gun_tip_offset = 0.6 * 0.6
        
        if key in [b'w', b'W']:
            nx = player_pos[0] + math.cos(math.radians(player_angle)) * PLAYER_SPEED
            ny = player_pos[1] + math.sin(math.radians(player_angle)) * PLAYER_SPEED
            
            gun_nx = nx + math.cos(math.radians(player_angle)) * gun_tip_offset
            gun_ny = ny + math.sin(math.radians(player_angle)) * gun_tip_offset
            
            if is_position_valid(nx, ny) and is_position_valid(gun_nx, gun_ny, radius=0.05):
                player_pos[0], player_pos[1] = nx, ny

        elif key in [b's', b'S']:
            nx = player_pos[0] - math.cos(math.radians(player_angle)) * PLAYER_SPEED
            ny = player_pos[1] - math.sin(math.radians(player_angle)) * PLAYER_SPEED
            
            gun_nx = nx + math.cos(math.radians(player_angle)) * gun_tip_offset
            gun_ny = ny + math.sin(math.radians(player_angle)) * gun_tip_offset
            
            if is_position_valid(nx, ny) and is_position_valid(gun_nx, gun_ny, radius=0.05):
                player_pos[0], player_pos[1] = nx, ny

        elif key in [b'a', b'A']:
            new_angle = player_angle + ROTATION_SPEED
            gun_x_pred = player_pos[0] + math.cos(math.radians(new_angle)) * gun_tip_offset
            gun_y_pred = player_pos[1] + math.sin(math.radians(new_angle)) * gun_tip_offset
            
            if is_position_valid(gun_x_pred, gun_y_pred, radius=0.05):
                player_angle = new_angle
                if player_angle >= 360:
                    player_angle -= 360
    
        elif key in [b'd', b'D']:
            new_angle = player_angle - ROTATION_SPEED
            gun_x_pred = player_pos[0] + math.cos(math.radians(new_angle)) * gun_tip_offset
            gun_y_pred = player_pos[1] + math.sin(math.radians(new_angle)) * gun_tip_offset
            
            if is_position_valid(gun_x_pred, gun_y_pred, radius=0.05):
                player_angle = new_angle
                if player_angle < 0:
                    player_angle += 360
    
    # Weather and other controls
    if key in [b'g', b'G']:
        if weather_mode != 'snow':
            weather_mode = 'snow'
        else:
            weather_mode = None

    elif key in [b'm', b'M']:
        if day_night_mode != 'day':
            day_night_mode = 'day'

    elif key in [b'f', b'F']:
        if weather_mode != 'rain':
            weather_mode = 'rain'
        else:
            weather_mode = None
    elif key in [b'n', b'N']:
        day_night_mode = 'night'

def specialKeyListener(key, x, y):
    """Handle special keys - ARROW KEYS FOR CAMERA CONTROL"""
    global camera_follow, camera_pos, camera_height, camera_distance
    
    print(f"Special key pressed: {key}")
    
    # Camera controls with arrow keys
    if key == GLUT_KEY_UP:
        if camera_follow:
            camera_height += 20
            if camera_height > 500:
                camera_height = 300
        else:
            camera_pos[2] += 10
        print(f"Camera UP - Height: {camera_height}")
        
    elif key == GLUT_KEY_DOWN:
        if camera_follow:
            camera_height -= 10
            if camera_height < 20:
                camera_height = 20
        else:
            camera_pos[2] -= 10
        print(f"Camera DOWN - Height: {camera_height}")
        
    elif key == GLUT_KEY_LEFT:
        if camera_follow:
            camera_distance += 10
            if camera_distance > 200:
                camera_distance = 200
        else:
            camera_pos[0] -= 10
        camera_follow = False 
        print(f"Camera LEFT - Distance: {camera_distance}")
        
    elif key == GLUT_KEY_RIGHT:
        if camera_follow:
            camera_distance -= 10
            if camera_distance < 30:
                camera_distance = 30
        else:
            camera_pos[0] += 10
        camera_follow = False
        print(f"Camera RIGHT - Distance: {camera_distance}")
    
def mouseListener(button, state, x, y):
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN and game_state == GameState.PLAYING:
        bullets.append(Bullet(player_pos[0], player_pos[1], player_angle))

# Loop
def idle():
    update_game()
    glutPostRedisplay()

def place_door_wall():
    global door_wall
    # Pick a random wall cell that is on the edge of the maze and adjacent to an empty cell
    candidates = []
    for y in range(MAZE_SIZE):
        for x in range(MAZE_SIZE):
            if maze[y][x] == 1:
                # Check if adjacent to an empty cell
                for dx, dy in [(-1,0),(1,0),(0,-1),(0,1)]:
                    nx, ny = x+dx, y+dy
                    if 0 <= nx < MAZE_SIZE and 0 <= ny < MAZE_SIZE and maze[ny][nx] == 0:
                        # Only allow edge walls (optional, comment out if not needed)
                        if x == 0 or x == MAZE_SIZE-1 or y == 0 or y == MAZE_SIZE-1:
                            candidates.append((x, y))
                        # If you want to allow any wall, use:
                        # candidates.append((x, y))
                        break
    if candidates:
        door_wall = random.choice(candidates)
    else:
        door_wall = (1, 1)





def showScreen():
    apply_day_night()
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    setup_camera()
    draw_floor()
    draw_maze()
    draw_mystery_boxes()
    # draw_door()  # REMOVE THIS LINE
    draw_player()
    draw_zombies()
    draw_bullets()
    draw_weather()
    if game_state == GameState.WON:
        draw_text(400, 400, "You Won! Press 'R' to Restart", GLUT_BITMAP_TIMES_ROMAN_24)
    elif game_state == GameState.LOST:
        draw_text(400, 400, "You Lost! Press 'R' to Restart", GLUT_BITMAP_TIMES_ROMAN_24)
    draw_text(10, 770, f"Zombies: {alive_zombies_count}   Life: {player_life}")
    glutSwapBuffers()

def main():
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE|GLUT_RGB|GLUT_DEPTH)
    glutInitWindowSize(1000,800)
    glutCreateWindow(b"Zombie Maze Shooter")
    setup_lighting()
    glEnable(GL_DEPTH_TEST)
    glutKeyboardFunc(keyboardListener)
    glutSpecialFunc(specialKeyListener)
    initialize_game()
    place_mystery_boxes()
    glutDisplayFunc(showScreen)
    glutKeyboardFunc(keyboardListener)
    glutMouseFunc(mouseListener)
    glutIdleFunc(idle)
    glutMainLoop()

if __name__=="__main__":
    main()