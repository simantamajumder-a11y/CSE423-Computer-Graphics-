
from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import random
import math
import time

cheat_mode = False
cheat_camera = False  
cheat_last_fire = 0.0
cheat_fire_interval = 0.2
paused = False  

GRID_HALF = 600
WINDOW_W, WINDOW_H = 1200,1200
STAR_COUNT = 200
stars = [(random.uniform(-GRID_HALF*2, GRID_HALF*2), 
         random.uniform(-GRID_HALF*2, GRID_HALF*2),
         random.uniform(0, 500)) for _ in range(STAR_COUNT)]

TILE = 50

player_pos = [0.0, -350.0, 12.0]  
player_speed = 33.0
player_lives = 10
player_max_lives = 10
player_missiles = 1
player_score = 0
power_mode_end = 0  
power_mode = False  


powerups = {
    'speed': {'active': False, 'end_time': 0, 'duration': 5, 'multiplier': 1.5},
    'spread': {'active': False, 'end_time': 0, 'duration': 8},
    'shield': {'active': False, 'end_time': 0, 'duration': 4}
}

combo_state = {
    'count': 0,
    'last_hit': 0,
    'timeout': 2.0,  
    'multiplier': 1.0
}

achievements = {
    'marksman': {'desc': 'Kill 5 enemies without missing', 'done': False},
    'survivor': {'desc': 'Complete a mission with full health', 'done': False},
    'combo_master': {'desc': 'Get 10x combo multiplier', 'done': False}
}

game_state = "menu"   
current_level = 1
missions = [
    {  
        "description": "Survive 60 seconds",
        "time_limit": 60,
        "enemy_count": 10,
        "enemy_type": "basic"
    },
    {   
        "description": "Destroy all 20 enemies",
        "time_limit": 30,
        "enemy_count": 20,
        "enemy_type": "mixed"
    },
    {   
        "description": "Defeat the boss",
        "time_limit": 10,
        "enemy_count": 1,
        "enemy_type": "boss"
    }
]
enemy_kills = 0

dt = None
bullets = []
missiles = []
boss_missiles = []  
bullet_speed = 100.0    
missile_speed = 100.0   
boss_missile_speed = 80.0  
bullet_ttl = 10.0
missile_ttl = 8.0
boss_missile_damage = 4  
boss_fire_interval = 2.0  
last_boss_fire = 0.0

enemies = []
enemy_spawn_y = GRID_HALF + 80
max_enemies = 2
spawn_interval = 1.0
last_spawn = 0.0

enemy_types = {
    'small':  {'hp': 1, 'damage': 1, 'speed': 2.8, 'score': 10,  'size': 30, 'ai': 'straight'},
    'medium': {'hp': 3, 'damage': 2, 'speed': 2.2, 'score': 30,  'size': 40, 'ai': 'zigzag'},
    'large':  {'hp': 5, 'damage': 3, 'speed': 1.6, 'score': 70,  'size': 50, 'ai': 'kamikaze'},
    'boss':   {'hp': 50, 'damage': 5, 'speed': 1.0, 'score': 500, 'size': 100, 'ai': 'hover'}  
}

obstacles = []
obstacle_spawn_interval = 2.2
last_obstacle_spawn = 0.0

tokens = []  
token_ttl = 12.0
last_token_spawn = 0.0
token_spawn_interval = 3.0  

score = 0
lives = player_lives
missiles_count = player_missiles
running = True   

last_time = time.time()

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

def spawn_enemy(count=1, etype=None):
    global enemies
    for _ in range(count):
        if len(enemies) >= max_enemies:
            return
        if etype is None or etype == "mixed":
            et = random.choices(['small', 'medium', 'large'], weights=[0.5, 0.35, 0.15], k=1)[0]
        elif etype == "basic":
            et = 'small'
        elif etype == "boss":
            et = 'boss'   
        else:
            et = etype

        x = random.uniform(-GRID_HALF + 60, GRID_HALF - 60)
        y = GRID_HALF - 40
        spec = enemy_types[et]
        enemies.append({
            'pos': [x, y],
            'type': et,
            'hp': spec['hp'],
            'damage': spec['damage'],
            'speed': spec['speed'],
            'size': spec['size'] * 3,
            'ai': spec['ai']
        })

def spawn_obstacle():
    safe_distance = 120  
    while True:
        x = random.uniform(-GRID_HALF + 100, GRID_HALF - 100)
        y = random.uniform(-GRID_HALF + 100, GRID_HALF - 100)
        if distance((x, y), player_pos) > safe_distance:
            break
    size = random.choice([60, 80, 100])
    obstacles.append({
        'pos': [x, y],
        'speed': random.choice([-1, 1]) * random.uniform(3.0, 6.0),
        'size': size
    })

def spawn_token():
    ttype = random.choice(['missile', 'life', 'white', 'speed', 'spread', 'shield'])  
    x = random.uniform(-GRID_HALF + 60, GRID_HALF - 60)
    y = random.uniform(-GRID_HALF + 60, GRID_HALF - 60)
    tokens.append([x, y, ttype, time.time() + token_ttl])

def draw_text_2d(x, y, s, scale=1.0):
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, WINDOW_W, 0, WINDOW_H)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glRasterPos2f(x, y)
    for ch in s:
        glutBitmapCharacter(GLUT_BITMAP_9_BY_15, ord(ch))
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

def draw_grid():
    glPushMatrix()
    glBegin(GL_POINTS)
    for x, y, z in stars:
        intensity = 0.5 + 0.5 * math.sin(time.time() + x * y)  
        glColor3f(intensity, intensity, intensity)
        glVertex3f(x, y, z)
    glEnd()
    glPopMatrix()

    glPushMatrix()
    glBegin(GL_QUADS)
    for x in range(-GRID_HALF, GRID_HALF, TILE):
        if ((x // TILE) % 2) == 0:
            glColor4f(0.1, 0.2, 0.4, 0.3)  
        else:
            glColor4f(0.0, 0.1, 0.2, 0.2)  

        for y in range(-GRID_HALF, GRID_HALF, TILE):
            glVertex3f(x, y, 0)
            glVertex3f(x + TILE, y, 0)
            glVertex3f(x + TILE, y + TILE, 0)
            glVertex3f(x, y + TILE, 0)
    h = GRID_HALF
    glColor3f(1,1,0)
    glVertex3f(-h, h, 0)
    glVertex3f(-h, h, 60)
    glVertex3f(-h, -h, 60)
    glVertex3f(-h, -h, 0)
    glColor3f(0,1,1)
    glVertex3f(h, h, 0)
    glVertex3f(h, h, 60)
    glVertex3f(h, -h, 60)
    glVertex3f(h, -h, 0)
    glColor3f(1,0,1)
    glVertex3f(-h, h, 0)
    glVertex3f(-h, h, 60)
    glVertex3f(h, h, 60)
    glVertex3f(h, h, 0)
    glColor3f(0,0,1)
    glVertex3f(-h, -h, 0)
    glVertex3f(-h, -h, 60)
    glVertex3f(h, -h, 60)
    glVertex3f(h, -h, 0)
    glEnd()
    glPopMatrix()

def draw_player():
    glPushMatrix()
    glTranslatef(player_pos[0], player_pos[1], player_pos[2])
    if cheat_mode:
        glPushMatrix()
        glTranslatef(0, 45, 5)
        glColor3f(0.0, 1.0, 0.0)  
        laser_length = GRID_HALF - (player_pos[1] + 45)  
        glBegin(GL_LINES)
        glVertex3f(0, 0, 0)
        glVertex3f(0, laser_length, 0) 
        glEnd()
        glPopMatrix()

    sz = 40  
    base = (1.0, 0.8, 0.0)    
    accent = (1.0, 0.9, 0.2)  

    glColor3f(*base)
    glPushMatrix()
    glScalef(sz * 0.6, sz * 1.5, sz * 0.4)  
    glutSolidCube(1.0)
    glPopMatrix()

    glColor3f(*accent)
    glPushMatrix()
    glTranslatef(0, sz * 0.8, 0)  
    glRotatef(-90, 1, 0, 0)
    gluCylinder(gluNewQuadric(), sz * 0.3, sz * 0.05, sz * 0.6, 12, 4)  
    glPopMatrix()

    glColor3f(*base)
    glPushMatrix()
    glTranslatef(0, 0, 0)
    glScalef(sz * 2.0, sz * 0.4, sz * 0.15)  
    glutSolidCube(1.0)
    glPopMatrix()

    glColor3f(*accent)
    glPushMatrix()
    glTranslatef(0, -sz * 0.4, sz * 0.2)
    glScalef(sz * 0.1, sz * 0.3, sz * 0.3)
    glutSolidCube(1.0)
    glPopMatrix()

    flame_intensity = 0.5 + 0.5 * math.sin(time.time() * 15)
    glColor3f(1.0, 0.4 + flame_intensity * 0.5, 0.1)
    glPushMatrix()
    glTranslatef(0, -26, 0)
    glRotatef(90, 1, 0, 0)
    gluCylinder(gluNewQuadric(), 6, 1, 14 + flame_intensity * 6, 16, 4)
    glPopMatrix()

    glPopMatrix()

def draw_bullets():
    glColor3f(1.0, 0.2, 0.2)  
    for b in bullets:
        glPushMatrix()
        glTranslatef(b[0], b[1], 12)
        glRotatef(-90, 1, 0, 0)
        glutSolidCylinder(3, 14, 10, 10)
        glPopMatrix()

    glColor3f(1.0, 0.8, 0.2)  
    for m in missiles:
        glPushMatrix()
        glTranslatef(m[0], m[1], 14)
        glRotatef(-90, 1, 0, 0)
        gluCylinder(gluNewQuadric(), 5, 1, 20, 12, 4)
        glPopMatrix()

    glColor3f(0.8, 0.2, 1.0)  
    for m in boss_missiles:
        glPushMatrix()
        glTranslatef(m[0], m[1], 14)
        glRotatef(90, 1, 0, 0)  
        gluCylinder(gluNewQuadric(), 6, 1, 24, 12, 4)  
        glPopMatrix()

def draw_enemies():
    for e in enemies:
        ex, ey = e['pos']
        sz = e['size'] * 0.5
        glPushMatrix()
        glTranslatef(ex, ey, 18)
        glRotatef(180, 0, 0, 1)  

        if e['type'] == 'small':
            base = (0.1, 0.2, 1.0)   
            accent = (0.2, 0.6, 1.0)
        elif e['type'] == 'medium':
            base = (0.0, 0.7, 0.0)    
            accent = (0.3, 1.0, 0.3)
        elif e['type'] == 'large':
            base = (0.8, 0.1, 0.1)    
            accent = (1.0, 0.4, 0.4)
        elif e['type'] == 'boss':
            base = (0.6, 0.0, 0.8)    
            accent = (0.9, 0.4, 1.0)

        glColor3f(*base)
        glPushMatrix()
        glScalef(sz * 0.6, sz * 1.5, sz * 0.4)  
        glutSolidCube(1.0)
        glPopMatrix()

        glColor3f(*accent)
        glPushMatrix()
        glTranslatef(0, sz * 0.8, 0)  
        glRotatef(-90, 1, 0, 0)
        gluCylinder(gluNewQuadric(), sz * 0.3, sz * 0.05, sz * 0.6, 10, 4)  
        glPopMatrix()

        glColor3f(*base)
        glPushMatrix()
        glTranslatef(0, 0, 0)
        glScalef(sz * 2.0, sz * 0.4, sz * 0.15)  
        glutSolidCube(1.0)
        glPopMatrix()

        glColor3f(*accent)
        glPushMatrix()
        glTranslatef(0, -sz * 0.4, sz * 0.2)
        glScalef(sz * 0.1, sz * 0.3, sz * 0.3)
        glutSolidCube(1.0)
        glPopMatrix()

        glColor3f(0.8, 0.3, 0.0)
        glPushMatrix()
        glTranslatef(sz * 0.15, -sz * 0.5, 0)
        glRotatef(90, 1, 0, 0)
        glutSolidCylinder(sz * 0.08, sz * 0.2, 8, 8)
        glPopMatrix()
        
        glPushMatrix()
        glTranslatef(-sz * 0.15, -sz * 0.5, 0)
        glRotatef(90, 1, 0, 0)
        glutSolidCylinder(sz * 0.08, sz * 0.2, 8, 8)
        glPopMatrix()

        glPopMatrix()


def draw_obstacles():
    for ob in obstacles:
        ox, oy = ob['pos']
        sz = ob['size']
        glPushMatrix()
        glTranslatef(ox, oy, sz * 0.5)
        glColor3f(0.5, 0.5, 0.5) 
        gluSphere(gluNewQuadric(), sz * 0.5, 10, 10)
        glPopMatrix()

def draw_tokens():
    for t in tokens:
        x, y, ttype, _ = t
        glPushMatrix()
        glTranslatef(x, y, 14)
        if ttype == 'missile':
            glColor3f(1.0, 0.1, 0.1)  
            gluSphere(gluNewQuadric(), 12, 10, 10)
        elif ttype == 'life':
            glColor3f(0.1, 0.2, 1.0)  
            gluSphere(gluNewQuadric(), 12, 10, 10)
        else:  
            glColor3f(1.0, 1.0, 1.0)  
            gluSphere(gluNewQuadric(), 12, 10, 10)
        glPopMatrix()

def update_bullets(dt):
    to_rm = []
    for i, b in enumerate(bullets):
        b[0] += b[2] * dt * 60
        b[1] += b[3] * dt * 60
        b[4] -= dt
        if b[4] <= 0 or abs(b[0]) > GRID_HALF + 400 or abs(b[1]) > GRID_HALF + 400:
            to_rm.append(i)
    for idx in reversed(to_rm):
        bullets.pop(idx)

    to_rm = []
    for i, m in enumerate(missiles):
        m[0] += m[2] * dt * 60
        m[1] += m[3] * dt * 60
        m[4] -= dt
        if m[4] <= 0 or abs(m[0]) > GRID_HALF + 400 or abs(m[1]) > GRID_HALF + 400:
            to_rm.append(i)
    for idx in reversed(to_rm):
        missiles.pop(idx)

def update_enemies(dt):
    global lives, player_score, enemies, cheat_mode, enemy_types, boss_missiles,last_boss_fire
    to_rm = []
    for i, m in enumerate(boss_missiles):
        m[0] += m[2] * dt * 60  
        m[1] += m[3] * dt * 60  
        m[4] -= dt              
        
        if not cheat_mode and distance([m[0], m[1]], player_pos) < 20:
            lives -= boss_missile_damage
            to_rm.append(i)
        elif m[4] <= 0:  
            to_rm.append(i)
            
    for idx in reversed(to_rm):
        boss_missiles.pop(idx)
    to_rm = []
    for i in range(len(enemies)):

        ex, ey = enemies[i]['pos']
        e = enemies[i]

        if e['ai'] == 'straight':  
            ey -= e['speed'] * dt * 60

        elif e['ai'] == 'zigzag':
            ey -= e['speed'] * dt * 60
            e['pos'][0] += math.sin(time.time() * 3) * 2.5  

        elif e['ai'] == 'kamikaze':
            dx = player_pos[0] - ex
            dy = player_pos[1] - ey
            d = math.hypot(dx, dy)
            if d > 0:
                ex += (dx / d) * e['speed'] * dt * 60
                ey += (dy / d) * e['speed'] * dt * 60

        elif e['ai'] == 'hover':
            ey -= e['speed'] * dt * 20  
            e['pos'][0] += math.cos(time.time() * 2) * 3 
            
            now = time.time()
            if now - last_boss_fire > boss_fire_interval:
                dx = player_pos[0] - ex
                dy = player_pos[1] - ey
                dist = math.hypot(dx, dy)
                if dist > 0:
                    vx = (dx/dist) * boss_missile_speed
                    vy = (dy/dist) * boss_missile_speed
                    boss_missiles.append([ex, ey, vx, vy, missile_ttl])
                    last_boss_fire = now  

        e['pos'][0], e['pos'][1] = ex, ey
        if ey < -GRID_HALF - 20:
            lives -= 2
            to_rm.append(i)
        else:
            if not cheat_mode and distance(e['pos'], player_pos) < (e['size'] * 0.6 + 18):
                lives -= e['damage']
                to_rm.append(i)

    for idx in reversed(to_rm):
        enemies.pop(idx)

def bullet_enemy_collisions(dt):
    global bullets, missiles, enemies, player_score, combo_state, achievements
    now = time.time()
    new_bullets = []
    if now - combo_state['last_hit'] > combo_state['timeout']:
        combo_state['count'] = 0
        combo_state['multiplier'] = 1.0

    if 'marksman_streak' not in combo_state:
        combo_state['marksman_streak'] = 0

    for b in bullets:
        bx, by, vx, vy, ttl = b
        bx += vx * dt
        by += vy * dt
        ttl -= dt

        hit = False
        for i, e in enumerate(enemies):
            ex, ey = e['pos']
            radius = e['size'] * 0.5  
            if math.hypot(bx - ex, by - ey) < radius:
                e['hp'] -= 1  
                if e['hp'] <= 0:
                    combo_state['count'] += 1
                    combo_state['last_hit'] = now
                    combo_state['multiplier'] = min(10.0, 1.0 + combo_state['count'] * 0.2)
                    score_value = enemy_types[e['type']]['score'] * combo_state['multiplier']
                    player_score += int(score_value)

                    combo_state['marksman_streak'] += 1
                    if combo_state['marksman_streak'] >= 5:
                        achievements['marksman']['done'] = True
                        
                        
                    if combo_state['multiplier'] >= 10.0:
                        achievements['combo_master']['done'] = True
                        
                    enemies.pop(i)
                
                hit = True
                if current_mission["enemy_type"] == "mixed":
                    global enemy_kills
                    enemy_kills += 1
                break
            else: hit = False
            
        if not hit:
            if abs(bx) > GRID_HALF or abs(by) > GRID_HALF: 
                combo_state['marksman_streak'] = 0
            elif ttl > 0:
                new_bullets.append([bx, by, vx, vy, ttl])
               
    bullets = new_bullets

    new_missiles = []
    for m in missiles:
        mx, my, vx, vy, ttl = m
        mx += vx * dt
        my += vy * dt
        ttl -= dt
        hit = False
        for i, e in enumerate(enemies):
            ex, ey = e['pos']
            radius = e['size'] * 0.5
            if math.hypot(mx - ex, my - ey) < radius:
                e['hp'] -= 3  
                if e['hp'] <= 0:
                    player_score += enemy_types[e['type']]['score']
                    enemies.pop(i)
                hit = True
                break

        if not hit and ttl > 0:
            new_missiles.append([mx, my, vx, vy, ttl])
    missiles = new_missiles

def update_obstacles(dt):
    global lives, running, cheat_mode
    to_rm = []
    for i, ob in enumerate(obstacles):
        ob['pos'][0] += ob['speed'] * dt * 60
        ox, oy = ob['pos']
        if (ox < -GRID_HALF or ox > GRID_HALF or 
            oy < -GRID_HALF or oy > GRID_HALF):
            to_rm.append(i)

        else:
            if not cheat_mode and distance(ob['pos'], player_pos) < ob['size'] * 0.5 + 16:
                lives = 0
                running = False
                to_rm.append(i)
    for idx in reversed(to_rm):
        obstacles.pop(idx)

def update_tokens(dt):
    global missiles_count, lives, power_mode, power_mode_end, powerups
    now = time.time()
    if power_mode and now >= power_mode_end:
        power_mode = False
    for powerup in powerups.values():
        if powerup['active'] and now >= powerup['end_time']:
            powerup['active'] = False
    
    tokens[:] = [t for t in tokens if t[3] > now]
    to_rm = []
    for i, t in enumerate(tokens):
        if distance(t, player_pos) < 22:
            if t[2] == 'missile':
                missiles_count += 1
            elif t[2] == 'life':
                lives = min(player_max_lives, lives + 1)
            elif t[2] == 'white':  
                power_mode = True
                power_mode_end = now + 10.0
            elif t[2] in powerups:
                powerups[t[2]]['active'] = True
                powerups[t[2]]['end_time'] = now + powerups[t[2]]['duration']
            to_rm.append(i)
    for idx in reversed(to_rm):
        tokens.pop(idx)

def start_mission(level):
    global enemies, mission_timer, current_mission, game_state, enemy_kills
    if level > len(missions):
        game_state = "menu"
        return
    current_mission = missions[level - 1]
    mission_timer = time.time()
    enemies.clear()
    enemy_kills = 0  
    spawn_enemy(current_mission["enemy_count"], current_mission["enemy_type"])
    game_state = "mission"

    for ach in achievements.values():
        ach['done'] = False
    combo_state['count'] = 0
    combo_state['multiplier'] = 1.0
    combo_state['last_hit'] = 0
    combo_state['marksman_streak'] = 0

def check_mission_status():
    global game_state, current_level, enemy_kills

    if game_state != "mission":
        return
    if current_level == 1:
        elapsed_time = time.time() - mission_timer
        if elapsed_time >= current_mission["time_limit"]:
            game_state = "victory"
    elif current_level == 2:
        if enemy_kills >= 20:  
            game_state = "victory"
            
    
    elif current_level == 3:
        if len(enemies) == 0 and current_mission["enemy_type"] == "boss":
            game_state = "victory"
    if game_state == "victory":
        if lives == player_max_lives:
            achievements['survivor']['done'] = True
        
        current_level += 1
        if current_level > len(missions):
            print("Missions Completed")
            game_state = "menu"
        else:
            start_mission(current_level)

def keyboardListener(key, x, y):
    vx, vy = 0.0, 0.0
    if key == b"r":
        reset_game()
        return
    if key == b"p":
        global paused
        paused = not paused
        return
    if not paused:
        if key == b"c":
            global cheat_mode
            cheat_mode = not cheat_mode
            
        if key == b"v" and cheat_mode:
            global cheat_camera
            cheat_camera = not cheat_camera
        if key == b'w':
            vy += 1
        if key == b's':
            vy -= 1
        if key == b'a':
            vx -= 1
        if key == b'd':
            vx += 1
        l = math.hypot(vx, vy)
        if l > 0:
            vx /= l
            vy /= l
            player_pos[0] += vx * player_speed
            player_pos[1] += vy * player_speed
            player_pos[0] = clamp(player_pos[0], -GRID_HALF + 20, GRID_HALF - 20)
            player_pos[1] = clamp(player_pos[1], -GRID_HALF + 20, GRID_HALF - 20)

def mouse(button, state, x, y):
    global bullets, missiles, missiles_count, running
    if not running and (button == GLUT_LEFT_BUTTON and state == GLUT_DOWN):
        return
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN:
        bx = player_pos[0]
        by = player_pos[1] + 22 
        vx = 0.0
        vy = 1.0 * bullet_speed
        bullets.append([bx, by, vx, vy, bullet_ttl])
    if button == GLUT_RIGHT_BUTTON and state == GLUT_DOWN:
        if power_mode or missiles_count > 0:  
            if not power_mode and missiles_count > 0: 
                missiles_count = max(0, missiles_count - 1)
            mx = player_pos[0]
            my = player_pos[1] + 22
            vx = 0.0
            vy = 1.0 * missile_speed
            missiles.append([mx, my, vx, vy, missile_ttl])

def display():
    global WINDOW_W, WINDOW_H
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    if game_state == "mission":
        draw_text_2d(WINDOW_W // 2 - 80, WINDOW_H - 40, f"Mission {current_level}: {current_mission['description']}")
        if paused:
            draw_text_2d(WINDOW_W // 2 - 40, WINDOW_H // 2, "PAUSED")


    if cheat_mode and cheat_camera:
        cam_x, cam_y, cam_z = player_pos[0], player_pos[1] + 15, player_pos[2] + 40
        look_x, look_y, look_z = player_pos[0], player_pos[1] + 100, player_pos[2] +40
        gluLookAt(cam_x, cam_y, cam_z, look_x, look_y, look_z, 0, 0, 1)
    else:
        gluLookAt(0, -800, 600, 0, 0, 0, 0, 0, 1)

    draw_grid()
    draw_tokens()
    draw_obstacles()
    draw_enemies()
    draw_bullets()
    draw_player()

    draw_text_2d(10, WINDOW_H - 20, f"Score: {player_score}")
    draw_text_2d(10, WINDOW_H - 40, f"Lives: {lives}/{player_max_lives}")
    draw_text_2d(10, WINDOW_H - 60, f"Missiles: {missiles_count}")
    draw_text_2d(10, WINDOW_H - 80, f"Enemies: {len(enemies)}/{max_enemies}")
    draw_text_2d(10, WINDOW_H - 100, f"Combo: x{combo_state['multiplier']:.1f}")
    draw_text_2d(10, WINDOW_H - 120, f"Streak: {combo_state.get('marksman_streak', 0)}")

    y_pos = WINDOW_H - 140
    draw_text_2d(10, y_pos, "Achievements:")
    for name, ach in achievements.items():
        y_pos -= 20
        status = "✓" if ach['done'] else "×"
        draw_text_2d(10, y_pos, f"{status} {name}: {ach['desc']}")

    if not running or lives <= 0:
        draw_text_2d(WINDOW_W // 2 - 60, WINDOW_H // 2, "GAME OVER")

    glutSwapBuffers()

def idle():
    global last_time, last_spawn, last_obstacle_spawn, last_token_spawn, running, dt
    now = time.time()
    dt = now - last_time
    last_time = now
    if not running or paused:
        glutPostRedisplay()
        return

    if len(enemies) < max_enemies and now - last_spawn > spawn_interval:
        spawn_enemy()
        last_spawn = now

    if now - last_obstacle_spawn > obstacle_spawn_interval:
        spawn_obstacle()
        last_obstacle_spawn = now

    if now - last_token_spawn > token_spawn_interval:
        spawn_token()
        last_token_spawn = now

    update_bullets(dt)
    update_enemies(dt)
    bullet_enemy_collisions(dt)
    update_obstacles(dt)
    update_tokens(dt)
    check_mission_status()


    if lives <= 0:
        running = False
    global cheat_last_fire
    if cheat_mode and enemies:
        now = time.time()
        if now - cheat_last_fire > cheat_fire_interval:
            sorted_enemies = sorted(enemies, key=lambda e: distance(e['pos'], player_pos))
            targets = sorted_enemies[:2]  
            for target in targets:
                bx = player_pos[0]
                by = player_pos[1] + 45
                dx = target['pos'][0] - bx
                dy = target['pos'][1] - by
                dist = math.hypot(dx, dy)
                if dist > 0:
                    vx = (dx/dist) * bullet_speed
                    vy = (dy/dist) * bullet_speed
                    bullets.append([bx, by, vx, vy, bullet_ttl])
            
            cheat_last_fire = now

    glutPostRedisplay()

def reset_game():
    global player_pos, lives, missiles_count, player_score
    global bullets, missiles, enemies, obstacles, tokens
    global last_spawn, last_obstacle_spawn, last_token_spawn, running, last_time
    global current_level, game_state, current_mission, mission_timer, enemy_kills
    global achievements, combo_state
    
    player_pos[:] = [0.0, -350.0, 12.0]
    lives = player_lives
    missiles_count = player_missiles
    player_score = 0
    bullets.clear()
    missiles.clear()
    enemies.clear()
    obstacles.clear()
    tokens.clear()
    last_spawn = time.time()
    last_obstacle_spawn = time.time()
    last_token_spawn = time.time()
    running = True
    last_time = time.time()
    current_level = 1
    game_state = "mission"
    current_mission = missions[0]  
    mission_timer = time.time()
    combo_state['marksman_streak'] = 0
    combo_state['multiplier'] = 1.0
    combo_state['count'] = 0
    combo_state['last_hit'] = 0
    achievements['survivor']['done'] = False
    achievements['combo_master']['done'] = False
    achievements['marksman']['done'] = False
    spawn_enemy(current_mission["enemy_count"], current_mission["enemy_type"])

def init_gl():
    glClearColor(0.02, 0.02, 0.05, 1.0)  
    glPointSize(2.0)  

def reshape(w, h):
    glViewport(0, 0, w, h)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(60.0, w / float(max(1, h)), 1.0, 5000.0)
    glMatrixMode(GL_MODELVIEW)

def main():
    global WINDOW_W, WINDOW_H
    glutInit()
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(WINDOW_W, WINDOW_H)
    glutCreateWindow(b"Fighter Jet 3D Grid Shooter")
    init_gl()
    reset_game()
    start_mission(1)
    glutDisplayFunc(display)
    glutReshapeFunc(reshape)
    glutIdleFunc(idle)
    glutKeyboardFunc(keyboardListener)
    glutMouseFunc(mouse)
    glutMainLoop()

if __name__ == '__main__':
    main()
