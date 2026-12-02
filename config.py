SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 500
FPS = 60
MAX_DT = 0.1
GROUND_Y = 425

BASE_HP = 1000
BASE_WIDTH = 100
PLAYER_BASE_X = 20
ENEMY_BASE_X = 880

STARTING_GOLD = 50
GOLD_PER_SECOND = 5
KILL_REWARD_FRACTION = 0.5

ULTIMATE_COOLDOWN = 20.0
ULTIMATE_DAMAGE = 80
ULTIMATE_SHAKE_DURATION = 0.3
METEOR_DARKEN_DURATION = 0.5
METEOR_MESSAGE_DURATION = 1.0
PROJECTILE_SPEED = 600

BGM_PATH = "assets/bgm.ogg"

COLOR_BACKGROUND = (34, 39, 48)
COLOR_GROUND = (112, 82, 56)
COLOR_PLAYER = (74, 139, 255)
COLOR_ENEMY = (220, 65, 65)
COLOR_GOLD = (255, 205, 72)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_FALLBACK = (255, 0, 255)

UNIT_STATS = {
    "melee": {
        "cost": 15,
        "hp": 100,
        "damage": 15,
        "range": 35,
        "speed": 80,
        "attack_cd": 1.0,
        "spawn_cd": 1.5,
        "size": (48, 48),
    },
    "ranger": {
        "cost": 25,
        "hp": 60,
        "damage": 20,
        "range": 180,
        "speed": 70,
        "attack_cd": 1.5,
        "spawn_cd": 2.5,
        "size": (48, 48),
    },
    "tank": {
        "cost": 40,
        "hp": 250,
        "damage": 10,
        "range": 35,
        "speed": 50,
        "attack_cd": 1.2,
        "spawn_cd": 4.0,
        "size": (64, 64),
    },
}

SPRITE_RENDER_SIZES = {
    "melee": (64, 64),
    "ranger": (64, 64),
    "tank": (80, 80),
}
