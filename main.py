# File created by: Tarun Venkat
# Content inspired by: Chris Bradfield and Chris Cozort
# I do solemnly swear to create concise and informative comments

"""
The game engine consists of three (four) basic components:

Input - keys, buttons, voice, mouse, touch, breath, movement, control stick
Process - input processed (direction of control, magnitude)
Output - draw new pixels, sound, haptic (senses)
(Store)

# GOALS: get to a shark character
# RULES: time limit, no touching cup enemies
# FEEDBACK: screen turns red if touching enemy, gold if touching target
# FREEDOM: movement within walls, ability to touch enemies or targets

GOALS: colelct all the coins
RULES: don't touch blue spikes
FEEDBACK: game freezes if player touches blue spike
FREEDOM: movement in lines until touching a wall, choice of different paths
"""

import pygame as pg
from os import path
from settings import *
from sprites import *
from utils import *

# Game class (blueprint for entire game).
class Game:
    def __init__(self):
        pg.init()
        pg.mixer.init()
        self.screen = pg.display.set_mode((WIDTH, HEIGHT))

        #ensure class is initialized
        print("game class initialized")
        self.clock = pg.time.Clock()
        self.running = True
        self.playing = True
        self.score = 0
        self.highscore = 0

        self.player_dead = False
        self.death_start = 0
        self.player_won = False 

    def player_died(self):  
        if not self.player_dead:
            self.player_dead = True
            self.death_start = pg.time.get_ticks()
            print("PLAYER DIED")

    #physically load map info from map file
    def load_data(self, map):
        self.game_dir = path.dirname(__file__)
        self.game_save_dir = path.join(self.game_dir,"highscore.txt")
        self.img_dir = path.join(self.game_dir, 'images')
        self.snd_dir = path.join(self.game_dir, 'sounds')
        self.pickup_snd = pg.mixer.Sound(path.join(self.snd_dir,"coin_pickup.mp3"))

        self.map = Map(path.join(self.game_dir, map))
        # see if fie exists, create if not
        try:
            with open(self.game_save_dir, "x", encoding ="utf-8") as file:
                file.write("Hello World!")
            print("File created succesfully")
        except FileExistsError:
            print("File already exists, no action taken.")

        # open file and try to set high score with except set high score to zero
        with open(self.game_save_dir, "r") as f:
            try:
                self.highscore = int(f.read())
                print("High score set!")
            except:
                self.highscore = 0
                print("High score is zero")
    
    #make a new level and screen
    def new(self):
        #resets all variables to default values

        self.player_dead = False
        self.player_won = False
        self.playing = True
        self.death_start = 0
        self.score = 0

        self.load_data('level1.txt')
        self.all_sprites = pg.sprite.Group() 
        self.all_walls = pg.sprite.Group()
        self.all_coins = pg.sprite.Group()
        self.all_particles = pg.sprite.Group()
        self.all_spikes = pg.sprite.Group()
        self.all_speeds = pg.sprite.Group()
        self.all_spikes = pg.sprite.Group()
        self.all_dots = pg.sprite.Group()

        #instantiate player
        for row, tiles in enumerate(self.map.data):
            for col, tile in enumerate(tiles):
                if tile == '1':
                    Wall(self, col, row)
                if tile == 'C':
                    Coin(self, col, row)
                if tile == 'P':
                    self.player = Player(self, col, row)
                if tile == 'S':
                    Spike(self, col, row)
                if tile == '4':
                    Bat(self, col, row, 3)
                if tile == '5':
                    Bat(self, col, row, 4)
                if tile == 'E':
                    Speed(self, col, row)
                if tile == 'D':
                    Dot(self, col, row)
                if tile == 'T':
                    TimedWall(self, col, row)

        pg.mixer.music.load(path.join(self.snd_dir, "background_music.wav"))
        pg.mixer.music.play(loops=-1)
                
    #physically run code
    def run(self):
        while self.running and self.playing:
            self.dt = self.clock.tick(FPS) / 1000
            self.events()  #gets player input

            if not self.running or not self.playing:
                break

            #only updates while game is active
            if not self.player_dead and not self.player_won:
                self.update()

            #creates sprites
            self.draw()

    #events like death or whatever
    def events(self):
        for event in pg.event.get():
            if event.type == pg.QUIT:
                if event.type == pg.QUIT:
                    self.running = False
                    self.playing = False

                if event.type == pg.KEYDOWN:

                    if event.key == pg.K_ESCAPE:
                        self.running = False
                        self.playing = False

                    #restart after winning or dying
                    if self.player_dead or self.player_won:
                        if event.key == pg.K_RETURN:
                            self.playing = False

            #saves high score
            if self.score > self.highscore:
                self.highscore = self.score

                with open(self.game_save_dir, "w") as f:
                    f.write(str(self.highscore))

    #refreshes the screen and anything drawn.
    def update(self):
        self.all_sprites.update()

        #checks if all coins + dots have collected
        if not self.player_dead:
            if len(self.all_coins) == 0 and len(self.all_dots) == 0:
                self.player_won = True

    #code prompted wiht cs50ai and chatgpt
    def draw_end_screen(self):
        #transparent black overlay
        overlay = pg.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(200)
        overlay.fill(BLACK)
        self.screen.blit(overlay, (0, 0))

        #death screen
        if self.player_dead:
            self.draw_text("GAME OVER", 64, (255, 50, 50),
                            WIDTH/2, HEIGHT/2 - 150)

        #win screen
        elif self.player_won:
            self.draw_text("LEVEL COMPLETE", 64, YELLOW,
                            WIDTH/2, HEIGHT/2 - 150)

            self.draw_text("All coins and dots collected!", 24,
                            WHITE, WIDTH/2, HEIGHT/2 - 70)

        #player stats
        self.draw_text(f"Score: {self.score}", 32,
                        WHITE, WIDTH/2, HEIGHT/2)

        self.draw_text(f"Moves: {self.player.moves}", 32,
                        WHITE, WIDTH/2, HEIGHT/2 + 40)

        #restart + quit instructions
        self.draw_text("Press ENTER to restart", 24,
                        YELLOW, WIDTH/2, HEIGHT/2 + 110)

        self.draw_text("Press ESC to quit", 20,
                        WHITE, WIDTH/2, HEIGHT/2 + 150)

    #draw text on screen anywhere
    def draw_text(self, text, size, color, x, y):
        font_name = pg.font.match_font('arial')
        font = pg.font.Font(font_name, size)
        text_surface = font.render(text, True, color)
        text_rect = text_surface.get_rect()
        text_rect.midtop = (x,y)
        self.screen.blit(text_surface, text_rect)
    
    #actually draws the objects
    def draw(self):
        self.screen.fill(BLACK)
        self.all_sprites.draw(self.screen)
        self.draw_text("fps: "+str(floor(1/self.dt)),24, WHITE, WIDTH/2, 0)
        self.draw_text(f"coins: {self.player.coins}",24, WHITE, WIDTH/2, 50)
        self.draw_text(f"high score: {self.highscore}",24, WHITE, WIDTH/2, 25)
        self.draw_text(f"moves: {self.player.moves}", 24, WHITE, WIDTH/2, 75)

        #displays remaining collectibles
        self.draw_text(f"Remaining: {len(self.all_coins) + len(self.all_dots)}",24, WHITE, WIDTH/2, 100)

        #display end screen
        if self.player_dead or self.player_won:
            self.draw_end_screen()

        
        pg.display.flip()

#run game loop
if __name__ == "__main__":
    g = Game()

while g.running:
    g.new()
    g.run()

pg.quit()
