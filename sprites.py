import pygame as pg
from pygame.sprite import Sprite
from settings import *
from utils import *
from os import path
from random import randint, choice
from time import sleep

vec = pg.math.Vector2

def collide_hit_rect(one, two):
    return one.hit_rect.colliderect(two.rect)

def collide_with_walls(sprite, group, dir):
    # check for x collision
    if dir == 'x':
        # check collisions
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        if hits:
            # this line checks to see if we're to the left of the wall
            if sprite.vel.x > 0:
                # reposition the player (sprite) to the left side of the wall
                sprite.pos.x = hits[0].rect.left - sprite.hit_rect.width / 2
            if sprite.vel.x < 0:
                sprite.pos.x = hits[0].rect.right + sprite.hit_rect.width / 2 
            sprite.vel.x = 0
            sprite.hit_rect.centerx = sprite.pos.x

    if dir == 'y':
        # check collisions with hitrects
        hits = pg.sprite.spritecollide(sprite, group, False, collide_hit_rect)
        if hits:
            # checks if we're above the wall
            if sprite.vel.y > 0:
                # reposition the player (sprite) to the top of the wall
                sprite.pos.y = hits[0].rect.top - sprite.hit_rect.height / 2
            if sprite.vel.y < 0:
                sprite.pos.y = hits[0].rect.bottom + sprite.hit_rect.height / 2 
            sprite.vel.y = 0
            sprite.hit_rect.centery = sprite.pos.y

class Player(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites
        Sprite.__init__(self, self.groups)
        self.game = game
        #provides us with raster images for use in animations etc
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "sprite_sheet.png"))
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0,0,TILESIZE, TILESIZE)
        self.image.set_colorkey(BLACK)
        self.rect = self.image.get_rect()

        # player acceleration (for friction/ice/etc)
        self.speed = 1
        self.acc = vec(0,0)
        self.vel = vec(0,0)
        self.pos = vec(x,y) * TILESIZE
        self.cofric = PLAYER_FRIC
        self.hit_rect = PLAYER_HIT_RECT.copy()
        self.hit_rect.center = self.pos
        
        # start with current frames and last update at zero so we can cycle through animations
        self.current_frame = 0
        self.last_update = 0

        #accounts for player state (state machine)
        self.moving = False
        self.jumping = False

        # coins and debug prints
        self.coins = 0 
        self.moves = 0
        print("player instance created")
        self.load_images()

    # gets player input
    def get_keys(self):
        #we don't need diagonal normalization anymore
        if self.vel.length() > 0:
            return
        keys = pg.key.get_pressed()

        #vectors make player continuosly move, until hitting a wall
        if keys[pg.K_a]:
            self.vel = vec(-PLAYER_SPEED, 0)

        elif keys[pg.K_d]:
            self.vel = vec(PLAYER_SPEED, 0)

        elif keys[pg.K_w]:
            self.vel = vec(0, -PLAYER_SPEED)

        elif keys[pg.K_s]:
            self.vel = vec(0, PLAYER_SPEED)

        elif keys[pg.K_r]:
            self.pos.x = 130
            self.pos.y = 670

    #loading a spritesheet instead of individual images 
    def load_images(self):
        self.idle_frames = [self.spritesheet.get_image(0,0, TILESIZE,TILESIZE), self.spritesheet.get_image(32,0, TILESIZE,TILESIZE)]
    
    #method swaps between frames in sprietsheet to animate
    def animate(self):
        now = pg.time.get_ticks()
        if not self.jumping and not self.moving:
            if now - self.last_update > 350:
                self.last_update = now
                self.current_frame = (self.current_frame + 1) % len(self.idle_frames)
                bottom = self.rect.bottom
                self.image = self.idle_frames[self.current_frame]
                self.rect = self.image.get_rect()
                self.rect.bottom = bottom

        elif self.moving:
            if now - self.last_update > 350:
                self.last_update = now
                self.current_frame = (self.current_frame + 1) % len(self.moving_frames)
                bottom = self.rect.bottom
                self.image = self.moving_frames[self.current_frame]
                self.rect = self.image.get_rect()
                self.rect.bottom = bottom
            
    def update(self,speed_mult=1):
        self.animate()

        #chatgpt code to count moves
        was_stopped = self.vel.length() == 0
        old_pos = self.hit_rect.center  

        #physics/acceleration math done here before updates (most tweaked/updated code section)
        self.get_keys()

        started_move = was_stopped and self.vel.length() > 0

        #x collisions
        self.pos.x += self.vel.x*speed_mult
        self.hit_rect.centerx = self.pos.x
        collide_with_walls(self, self.game.all_walls, 'x')

        #y collisions
        self.pos.y += self.vel.y*speed_mult
        self.hit_rect.centery = self.pos.y
        collide_with_walls(self, self.game.all_walls, 'y')

        if started_move and self.hit_rect.center != old_pos:
            self.moves += 1

        #actually setting the player's coords to based on collisions
        self.rect.center = self.hit_rect.center

        #collisions = hits, algortihm to check if colliding
        coin_hits = pg.sprite.spritecollide(self, self.game.all_coins, True)
        if coin_hits:
            self.coins += 5
            self.game.score += 5
            self.game.pickup_snd.play()
            for i in range(20):
                Particle(self.game, coin_hits[0].rect.x, coin_hits[0].rect.y)
                coin_hits[0].kill()

        speed_hits = pg.sprite.spritecollide(self, self.game.all_speeds, True)
        if speed_hits:
            self.speed += 0.15
            for i in range(10):
                Particle(self.game, speed_hits[0].rect.x, speed_hits[0].rect.y)
                speed_hits[0].kill()

        dot_hits = pg.sprite.spritecollide(self, self.game.all_dots, True)
        if dot_hits:
            self.coins +=1
            self.game.score+=1
            self.game.pickup_snd.play()
            for i in range(2):
                Particle(self.game, dot_hits[0].rect.x, dot_hits[0].rect.y)
                dot_hits[0].kill()

        spike_hits = pg.sprite.spritecollide(self, self.game.all_spikes, False)

        #copied coin collision logic, made it result in game stop
        if spike_hits:
            self.game.player_died()

#walls are an essential part of the game
class Wall(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_walls
        Sprite.__init__(self, self.groups)
        self.game = game
        #brick texture makes the game look a lot better
        self.textures = ["brick.png","brick2.png","brick3.png"]
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, choice(self.textures)))
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0,0,TILESIZE, TILESIZE)
        self.rect = self.image.get_rect()
        self.vel = vec(0,0)
        self.pos = vec(x,y) *TILESIZE
        self.rect.center = self.pos

#PROMPTED WITH CS50AI FOR THE DETECTION LOGIC AND CHAT MADE THE EXTRACTING THING
class TimedWall(Wall):
    def __init__(self, game, x, y):
        #inherits wall class cuz it still acts basically like a wall
        Wall.__init__(self, game, x, y)

        #wall texture
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "timedspike.png"))
        self.image = self.spritesheet.get_image(0, 0, TILESIZE, TILESIZE)

        self.x = x
        self.y = y

        self.triggered = False
        self.active = False
        self.start_time = 0
        self.direction = (0, 0)
        self.spike = None

        self.delay = 1500
        self.duration = 1000
        self.warning_size = TILESIZE // 4

    def update(self):
        now = pg.time.get_ticks()
        player = self.game.player.hit_rect

        #detects which side of the spike player touches
        if not self.triggered:
            if player.colliderect(self.rect.move(-2, 0)):
                self.direction = (-1, 0)
            elif player.colliderect(self.rect.move(2, 0)):
                self.direction = (1, 0)
            elif player.colliderect(self.rect.move(0, -2)):
                self.direction = (0, -1)
            elif player.colliderect(self.rect.move(0, 2)):
                self.direction = (0, 1)
            else:
                return

            #states to make sure when the obstacle is in the spikegroup
            self.triggered = True
            self.start_time = now

            dx, dy = self.direction

            #initializes spike
            self.spike = Spike(self.game,self.x + dx,self.y + dy)

            #makes warning spike harmless but still there
            self.spike.remove(self.game.all_spikes)

            #saves original image+rectangle
            self.full_image = self.spike.image.copy()
            self.full_rect = self.spike.rect.copy()

            #partially extends horizontally
            if dx != 0:
                self.spike.image = pg.transform.scale(self.full_image,(self.warning_size, TILESIZE))

            #partially extends vertically
            else:
                self.spike.image = pg.transform.scale(self.full_image,(TILESIZE, self.warning_size))

            self.spike.rect = self.spike.image.get_rect()

            #keeps warning spike near wall
            if dx == -1:
                self.spike.rect.midright = self.rect.midleft
            elif dx == 1:
                self.spike.rect.midleft = self.rect.midright
            elif dy == -1:
                self.spike.rect.midbottom = self.rect.midtop
            elif dy == 1:
                self.spike.rect.midtop = self.rect.midbottom

        #fully extend after 1.5s
        elif not self.active:
            if now - self.start_time >= self.delay:

                self.spike.image = self.full_image
                self.spike.rect = self.full_rect.copy()

                #makes the spike dangerous
                self.spike.add(self.game.all_spikes)

                self.active = True
                self.start_time = now

                #detect collisions
                if player.colliderect(self.spike.rect):
                    self.game.player_died()

        #retraction after 1s
        else:
            if now - self.start_time >= self.duration:

                self.spike.kill()
                self.spike = None
                self.triggered = False
                self.active = False

#copy wall class to make a coin class
class Coin(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_coins
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "coin.png"))
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0,0,TILESIZE, TILESIZE)
        self.rect = self.image.get_rect()
        
        self.vel = vec(0,0)
        self.pos = vec(x,y) *TILESIZE
        self.rect.center = self.pos

#copied the coin class but made it smaller
class Dot(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_dots
        Sprite.__init__(self, self.groups)
        self.game = game
        # self.spritesheet = Spritesheet(path.join(self.game.img_dir, "dot.png"))
        self.image = pg.Surface((8, 8),pg.SRCALPHA)
        # self.image = self.spritesheet.get_image(0,0,TILESIZE, TILESIZE)
        pg.draw.circle(self.image, YELLOW, (4,4), 4)
        self.rect = self.image.get_rect()
        
        self.vel = vec(0,0)
        self.pos = vec(x,y) *TILESIZE
        self.rect.center = self.pos

class Speed(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_speeds
        Sprite.__init__(self, self.groups)
        self.game = game
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "speed.png"))
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0,0,TILESIZE, TILESIZE)
        self.rect = self.image.get_rect()
        
        self.vel = vec(0,0)
        self.pos = vec(x,y) *TILESIZE
        self.rect.center = self.pos

#spike class coppied from wall class and code helped from cs50ai
class Spike(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_spikes
        Sprite.__init__(self, self.groups)
        self.game = game
        #spike texture makes the game look a lot better
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "spike.png"))
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0,0,TILESIZE, TILESIZE)
        self.rect = self.image.get_rect()
        self.vel = vec(0,0)
        self.pos = vec(x,y) *TILESIZE
        self.rect.center = self.pos
        print("spike instance created")

class Bat(Sprite):
    def __init__(self, game, x, y, num):
        self.groups = game.all_sprites, game.all_spikes
        Sprite.__init__(self, self.groups)
        self.game = game
        #bat texture makes the game look a lot better
        self.spritesheet = Spritesheet(path.join(self.game.img_dir, "bat.png"))
        self.image = pg.Surface((TILESIZE, TILESIZE))
        self.image = self.spritesheet.get_image(0,0,TILESIZE, TILESIZE)
        self.rect = self.image.get_rect()
        self.pos = vec(x,y) *TILESIZE
        self.base_speed = 2
        self.dir = 1
        
        self.vel = vec(self.base_speed * self.dir, 0)  # Moves right at 2 pixels per frame

        #start and ending 
        self.start_x = self.pos.x
        #the multiplier to tile size is the amount of grids patrolled
        self.end_x = self.pos.x + TILESIZE*num
        self.rect.center = self.pos

    def update(self):
        self.vel.x = self.base_speed * self.game.player.speed*self.dir
        self.pos += self.vel

        #reversal of direction code gotten from prompting through ai (cs50ai and chatgpt)
        if self.pos.x >= self.end_x:
            self.pos.x = self.end_x
            self.dir = -1

        elif self.pos.x <= self.start_x:
            self.pos.x = self.start_x
            self.dir = 1
        self.rect.center = self.pos

#particle called when coin is gotten
class Particle(Sprite):
    def __init__(self, game, x, y):
        self.groups = game.all_sprites, game.all_particles
        Sprite.__init__(self, self.groups)
        self.game = game
        self.image = pg.Surface((TILESIZE/4, TILESIZE/4))
        self.image.fill(YELLOW)
        self.rect = self.image.get_rect()
        self.vel = vec(randint(-180,180),randint(-180,180)) 
        # self.vel = vec(0,0)
        self.pos = vec(x,y)
        self.speed = 2
        self.rect.center = self.pos
        
        self.countdown = Cooldown()
        self.countdown.event_time = floor(pg.time.get_ticks()/1000)

    def update(self):
        self.countdown.ticking()
        # i tried to set the random speed multipliers before the particle was made, it didnt work
        # self.randx = 
        # self.randy = randint(-3,3)
        self.pos += self.vel * self.speed * self.game.dt
        # self.rect.x += self.speed* randint(-3,3)
        # self.rect.y += self.speed* randint(-3,3)
        if self.countdown.delta > 1:
            self.kill()
            print(str(len(self.game.all_particles)))
        self.rect.x = self.pos.x
        self.rect.y = self.pos.y