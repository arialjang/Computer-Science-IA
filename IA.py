#/opt/miniconda3/lib/python3.13/site-packages (2.6.1)
#/opt/miniconda3/envs/comsciIA
#conda activate comsciIA
#python3 IA.py
#git status
#git add .
#git commit -m "message"
#git push origin main
import pygame
import random
from sys import exit

game_active = False
successful_game = False
RL_success = 0
pygame.init()


class Player(pygame.sprite.Sprite):
    def __init__(self, image_name):
        super().__init__() #parent class
        self.image = pygame.transform.scale((pygame.image.load(f'graphics/firefighters/{image_name}').convert_alpha()),(50,50))
        #required attribute for sprite
        self.rect = self.image.get_rect(topleft = (100, 500))
        self.player_visited_houses = set()
    def set_image(self, image_name): 
        self.image = pygame.transform.scale((pygame.image.load(f'graphics/firefighters/{image_name}').convert_alpha()),(50,50))
    def move(self, dx, dy):
        self.rect.x += dx
        self.rect.y += dy
    def player_interact(self, obstacle_group):
        global game_active
        for obstacle in obstacle_group:
            if self.rect.colliderect(obstacle.rect):
                if isinstance(obstacle, Fire):
                    game_active = False
                if isinstance(obstacle, House):
                    player_position = (self.rect.x, self.rect.y)
                    if player_position in house_coords:
                        self.player_visited_houses.add(obstacle.rect.topleft)
    def update(self):
        self.rect.clamp_ip(player_area_rect.inflate(-100, -100))
        self.player_interact(obstacle_group)
    
class Obstacle(pygame.sprite.Sprite):
    def __init__(self, x, y, image_path):
        super().__init__()
        self.image = pygame.transform.scale((pygame.image.load(image_path).convert()),(50,50))
        self.rect = self.image.get_rect(topleft = (x, y))
   
class Fire(Obstacle):
    def __init__(self, x, y):
        super().__init__(x, y, 'graphics/fire.jpg')

class House(Obstacle):
    def __init__(self, x, y):
        super().__init__(x, y,'graphics/house.png')

Qtable = {}
RLepisodes = 0
RL_finished = False
visited_houses = set()

alpha = 0.5 #learning rate 0.01 - 0.5
gamma = 0.9 #discount factor 0 - 1
epsilon = 1.0  #exploration rate 0 - 1
RL_actions = [(0, -50),(0, 50),(-50, 0),(50, 0)]

current_path = [(50, 500)]
best_path = []

def search_QValues(state): 
    if state not in Qtable: #just in case theres no value
        Qtable[state] = [0.0, 0.0, 0.0, 0.0]
    return Qtable[state] #returns state so agent can choose action

def resetRLepisode():
    global agent_pos, visited_houses, RLepisodes, current_path
    agent_pos = [50, 500]
    visited_houses.clear()
    RLepisodes += 1
    current_path = [(50, 500)]

#executes one single step of the agent
def stepRLagent():
    global RL_finished, RL_success, epsilon, best_path
    if RL_finished:
        return
    reward = -1
    done = False

    state = (agent_pos[0], agent_pos[1], tuple(sorted(visited_houses))) #visited houses so rewards have already been collected
    #(x, y, visited houses)
    q_values = search_QValues(state) #search for values tied to each action

    if random.random() < epsilon: #if number generated is less than epsilon it picks a completely random direction of 0,1,2,3
        action_index = random.randint(0, 3)
    else:
        max_qvalue = max(q_values) #randomly chooses first 
        best_actions = [i for i, q in enumerate(q_values) if q == max_qvalue]
        action_index = random.choice(best_actions)
    dx, dy = RL_actions[action_index] #looks up numerical direction index with agents action
    next_x = agent_pos[0] + dx #takes current coordinate and adds horizontal change
    next_y = agent_pos[1] + dy

    #checks if agent within the border
    if not (50 <= next_x <= 500 and 50 <= next_y <= 500):
        next_x, next_y = agent_pos[0], agent_pos[1]
        done = False
    else:
        agent_pos[0], agent_pos[1] = next_x, next_y #shifts if within border
        next_position = (next_x, next_y)
        current_path.append(next_position)

        if next_position in fire_coords:
            reward = -100
            done = True

        elif next_position in house_coords and next_position not in visited_houses:
            visited_houses.add(next_position)
            reward = 50
            if len(visited_houses) == len(house_coords):
                if not best_path or len(current_path) < len(best_path):
                    best_path = current_path.copy() #changes each time based on length
                reward = 200
                RL_success += 1
                done = True
                if RL_success >= 10:
                    RL_finished = True 
                    run_optimal_path()
        else:
            reward = -1
            done = False

    next_state = (next_x, next_y, tuple(sorted(visited_houses)))

    if (done or RL_finished):
        epsilon = max(0.05, epsilon * 0.98)
        next_max_q = 0.0
    else:
        next_max_q = max(search_QValues(next_state))

    q_values[action_index] += alpha * (reward + gamma * next_max_q - q_values[action_index])

    if done and not RL_finished:
        resetRLepisode()


def display_timescore(ref_start_time, timer_pos, record):
  
    elapsed_time = int(pygame.time.get_ticks() / 1000) - int(ref_start_time) #subtracts subtracting ending time of last round = 0
    
    timescore_surf = main_font.render(f'Time: {elapsed_time}', False, ('Red'))
    timescore_rect = timescore_surf.get_rect(center = (timer_pos,575))
    if record == "Player":
        screen.blit(timescore_surf, timescore_rect)
    return elapsed_time

screen = pygame.display.set_mode((1450, 600))
player_area_rect = pygame.Rect(0, 0, 600, 600) #player is bound to left half
pygame.display.set_caption('Firefighting game')
clock = pygame.time.Clock()
main_font = pygame.font.Font(None, 50)
sub_font = pygame.font.Font(None, 40)
table_font = pygame.font.Font(None, 24)
start_time = 0
RL_start_time = None

timescore = 0
RL_timescore = 0

timeLimit = 60


player = pygame.sprite.GroupSingle() #declare player as GroupSingle variable
player.add(Player('default.png'))
base_surface = pygame.transform.scale((pygame.image.load('graphics/base.png').convert()),(600,600)) 

def low_visibility(screen, player_rect):
    px, py = player_rect.topleft
    for x in range(0, 600, 50): #checks every 50 blocks
        for y in range(0, 600, 50):
            distance_x = abs(x - px)
            distance_y = abs(y - py)

            if distance_x > 50 or distance_y > 50: #one block radius
                pygame.draw.rect(screen, (15, 15, 15), (x, y, 50, 50))
                #draws dark gray rgb on x,y top left corner

house_coords = []
fire_coords = []
agent_pos = [50,500]
houseCount = 5
fireCount = 15

def generate_obstacle():
    global house_coords, fire_coords, agent_pos
    
    obstacle_group.empty()
    house_coords.clear()
    fire_coords.clear()
    player.sprite.player_visited_houses.clear()
    

    player_spawn_pos = (50, 500)
    player.sprite.rect.topleft = player_spawn_pos

    occupied = {player_spawn_pos, (50, 450), (100, 500)}
    reserved_count = len(occupied)

    while len(occupied) < reserved_count + houseCount:
        obstacle_x = (random.randint(1, 10)) * 50
        obstacle_y = (random.randint(1, 10)) * 50
        if (obstacle_x, obstacle_y) not in occupied:
            occupied.add((obstacle_x, obstacle_y))
            house_coords.append((obstacle_x, obstacle_y))
            obstacle_group.add(House(obstacle_x, obstacle_y))

    while len(occupied) < reserved_count + fireCount + houseCount:
        obstacle_x = (random.randint(1, 10)) * 50
        obstacle_y = (random.randint(1, 10)) * 50
        if (obstacle_x, obstacle_y) not in occupied:
            occupied.add((obstacle_x, obstacle_y))
            fire_coords.append((obstacle_x, obstacle_y))
            obstacle_group.add(Fire(obstacle_x,obstacle_y))

ff_selection = ['default.png','arial.png','aurora.png', 'giulia.png', 'carly.png']
ff_index = 0
player_present = pygame.transform.scale((pygame.image.load(f'graphics/firefighters/{ff_selection[0]}').convert_alpha()),(300,300)) 
player_present_rect = player_present.get_rect(center = (725, 300))

def player_selection(): #carousel display
    global ff_index, player_present #declare as global
    if not game_active and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: #left click
            if left_player_rect.collidepoint(event.pos):
                ff_index = (ff_index - 1) % len(ff_selection)
                player_present = pygame.transform.scale((pygame.image.load(f'graphics/firefighters/{ff_selection[ff_index]}').convert_alpha()),(300,300)) 
    if not game_active and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: #left click
            if right_player_rect.collidepoint(event.pos):
                ff_index = (ff_index + 1) % len(ff_selection)
                player_present = pygame.transform.scale((pygame.image.load(f'graphics/firefighters/{ff_selection[ff_index]}').convert_alpha()),(300,300)) 

house_img = pygame.transform.scale(pygame.image.load('graphics/house.png').convert_alpha(), (50, 50))
fire_img = pygame.transform.scale(pygame.image.load('graphics/fire.jpg').convert(), (50, 50))
RLagent_img = pygame.transform.scale(pygame.image.load('graphics/firefighters/default.png').convert_alpha(), (50, 50))

def draw_Qtable():
    table_offset_x = 1200
    Qtable_surface = pygame.Surface((300,600))
    Qtable_surface.fill((0, 0, 0))
    screen.blit(Qtable_surface, (table_offset_x, 0))

    Qtable_title = table_font.render(f'Q Table', False, (255, 220,0))
    Qtable_title_rect = Qtable_title.get_rect(center = (1325,25))
    screen.blit(Qtable_title, Qtable_title_rect)

    Qtable_headers = table_font.render(f'    x , y  |       U      D      L      R', False, (180, 180, 180))
    Qtable_headers_rect = Qtable_headers.get_rect(center = (1325,50))
    screen.blit(Qtable_headers, Qtable_headers_rect)
    #everything contained in state
    current_visited = tuple(sorted(visited_houses))
    current_state = (agent_pos[0], agent_pos[1], tuple(sorted(visited_houses)))
    visible_states = fixed_states[scroll_offset : scroll_offset + visible_rows]

    tablerow_offset_y = 85
    for x, y in visible_states:
        state = (x, y, current_visited)
        #show 0.0 as default
        q_values = Qtable.get(state, [0.0, 0.0, 0.0, 0.0])

        if state == current_state:
            color = (0, 255, 120)
        else:
            color = (230, 230, 230)

        row_text = f"({round(x/50):3},{round(y/50):3}) | {q_values[0]:6.1f} {q_values[1]:6.1f} {q_values[2]:6.1f} {q_values[3]:6.1f}"
        #reserves character width of 3
        row_surface = table_font.render(row_text, False, color)
        screen.blit(row_surface, (table_offset_x + 20, tablerow_offset_y))
        tablerow_offset_y += 26

optimal_path = []

def run_optimal_path():
    global optimal_path
    optimal_path = [(50, 500)]
    optimum_x, optimum_y = 50, 500
    optimum_visited = set()
    max_steps = 100

    for i in range(max_steps):
        state = (optimum_x, optimum_y, tuple(sorted(optimum_visited)))
        if state not in Qtable: 
            break

        q_values = Qtable[state] #greedy --> pick the highest q value (no epsilon randomness)
        best_action = q_values.index(max(q_values))
        dx, dy = RL_actions[best_action]

        next_x, next_y = optimum_x + dx, optimum_y + dy

        if not (50 <= next_x <= 500 and 50 <= next_y <= 500):
            break
        if (next_x, next_y) in fire_coords:
            break

        optimum_x, optimum_y = next_x, next_y
        optimal_path.append((optimum_x, optimum_y))

        if (optimum_x, optimum_y) in house_coords:
            optimum_visited.add((optimum_x, optimum_y))
        if len(optimum_visited) == len(house_coords):
            break
    if len(optimum_visited) < len(house_coords):
        optimal_path = best_path



def draw_RL_screen():
    offset_x = 600
    screen.blit(base_surface, (offset_x,0))
    current_visited = tuple(sorted(visited_houses))

    #visualise the Q values
    for x in range(50, 550, 50):
        for y in range(50, 550, 50):
            s = (x, y, current_visited)
            if s in Qtable:
                bestValue = max(Qtable[s])
                if bestValue > 1:
                    glow = pygame.Surface((50, 50), pygame.SRCALPHA)
                    alpha_val = min(140, int(bestValue * 1.5))
                    glow.fill((0, 255, 100, alpha_val))  # Green glow = learned good path
                    screen.blit(glow, (x + offset_x, y))   
            
    for hx, hy in house_coords:
        screen.blit(house_img, (hx + offset_x, hy)) #places
        if (hx, hy) in visited_houses:
            done_tint = pygame.Surface((50, 50), pygame.SRCALPHA)
            done_tint.fill((0, 200, 0, 120))  # Green check tint on collected houses
            screen.blit(done_tint, (hx + offset_x, hy))

    for fx, fy in fire_coords:
        screen.blit(fire_img, (fx + offset_x, fy))

    screen.blit(RLagent_img, (agent_pos[0] + offset_x, agent_pos[1]))

    pygame.draw.line(screen, (255, 255, 255), (600, 0), (600, 600), 4)

    if RL_finished:
        status = "ALL HOUSES SAVED!" 
    else:
        status = f"Episode: {RLepisodes} | Houses: {len(visited_houses)}/{len(house_coords)}"
    rl_label = sub_font.render(status, False, (0, 0, 0))
    screen.blit(rl_label, rl_label.get_rect(center=(900, 575)))
    
    if RL_finished and len(optimal_path) > 1:
        path_highlight = pygame.Surface((50, 50), pygame.SRCALPHA)
        path_highlight.fill((255, 215, 0, 110))
        for x, y in optimal_path:
            screen.blit(path_highlight, (x + offset_x, y))

    


left_player = pygame.transform.scale((pygame.image.load(f'graphics/buttons/left_arrow.png').convert_alpha()),(100,100))
left_player_rect = left_player.get_rect(center = (525, 300))

right_player = pygame.transform.scale((pygame.image.load(f'graphics/buttons/right_arrow.png').convert_alpha()),(100,100))
right_player_rect = right_player.get_rect(center = (925, 300))

game_name = main_font.render('Firefighting game', False, (255,0,0))
game_name_rect = game_name.get_rect(center = (725, 50))

choose_player = sub_font.render('Choose your player', False, (200,0,0))
choose_player_rect = choose_player.get_rect(center=(725, 100))

game_message = main_font.render('Press space to start', False, (255,0,0))
game_message_rect = game_message.get_rect(center = (725,500))

obstacle_group = pygame.sprite.Group() #empty container for sprites

#RUN BEFORE GAME STARTS
generate_obstacle()

scroll_offset = 0
visible_rows = 19
fixed_states = []
for y in range(50, 550, 50):
    for x in range (50, 550, 50):
        fixed_states.append((x, y))

while True:
    for event in pygame.event.get(): 
        #existing function that records everything a user does, places actions into event queue
        #then interates through each event one by one to react to each action
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()

        if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE and timescore == 0:
            player.sprite.set_image(ff_selection[ff_index])
            player.sprite.rect.topleft = (50,500)
            game_active = True
            start_time = (pygame.time.get_ticks() / 1000)

        if event.type == pygame.KEYDOWN and game_active:
            if  event.key == pygame.K_RIGHT:
                player.sprite.move(50, 0)
            elif event.key == pygame.K_LEFT:
                player.sprite.move(-50, 0)
            elif event.key == pygame.K_UP: 
                player.sprite.move(0, -50)
            elif event.key == pygame.K_DOWN:
                player.sprite.move(0, 50)
        player_selection()

        if event.type == pygame.MOUSEWHEEL: #rolls mouse up or down
            if pygame.mouse.get_pos()[0] >= 1200:
                scroll_offset -= event.y #scrolling down
                max_scroll = max(0, len(fixed_states) - visible_rows) #scroll stops after showing excess
                scroll_offset = max(0, min(scroll_offset, max_scroll))
    
    if game_active: #things that happen continuously
        screen.blit(base_surface,(0,0)) #we place one surface on top of another
        box = pygame.Surface((600, 600))
        box.fill(('Yellow'))
        screen.blit(box, (600, 0))

        #OBSTACLE
        obstacle_group.draw(screen)
        obstacle_group.update()

        #PLAYER
        player.update()
        player.draw(screen)

        for vx, vy in house_coords: #iterates through all coords
            if (vx, vy) in player.sprite.player_visited_houses:
                done_tint = pygame.Surface((50, 50), pygame.SRCALPHA)
                done_tint.fill((0, 200, 0, 120))  # Green check tint on collected houses
                screen.blit(done_tint, (vx , vy))
       
        low_visibility(screen, player.sprite.rect)

        timescore = display_timescore(start_time, 300, "Player") #surfaces appear based on order
        if timescore >= timeLimit:
            game_active = False

        if len(player.sprite.player_visited_houses) == len(house_coords):
            game_active = False
            successful_game = True
        preRL_message = main_font.render(f'RL Agent is playing...', False, (255,0,0))
        preRL_message_rect = preRL_message.get_rect(center = (1050,300))
        screen.blit(preRL_message, preRL_message_rect)
    else:
        
        timescore_message = main_font.render(f'Your time: {timescore} seconds', False, (255,0,0))
        timescore_message_rect = timescore_message.get_rect(center = (300,400))
        success_message = main_font.render(f'Success!', False, (255,0,0))
        success_message_rect = success_message.get_rect(center = (300, 300))
        failed_message = main_font.render(f'Failed!', False, (255,0,0))
        failed_message_rect = failed_message.get_rect(center = (300, 300))
        housescore_message = main_font.render(f'{len(player.sprite.player_visited_houses)}/{houseCount} houses saved', False, (255,0,0))
        housescore_message_rect = housescore_message.get_rect(center = (300, 200))

        time_limit = main_font.render(f'You ran out of time!', False, (255,0,0))
        time_limit_rect = time_limit.get_rect(center = (300, 300))
        
        if timescore == 0:
            screen.fill('Yellow')
            screen.blit(game_name, game_name_rect)
            screen.blit(choose_player, choose_player_rect)
            screen.blit(player_present, player_present_rect)
            screen.blit(game_message, game_message_rect)
            screen.blit(left_player, left_player_rect)
            screen.blit(right_player, right_player_rect)

        else: 
            screen.fill('Yellow')
            if successful_game:
                screen.fill('Green')
                screen.blit(timescore_message, timescore_message_rect)
                screen.blit(housescore_message, housescore_message_rect)
                screen.blit(success_message, success_message_rect)
            if not successful_game:
                screen.fill('Yellow')
                screen.blit(failed_message, failed_message_rect)
                screen.blit(housescore_message, housescore_message_rect)
                screen.blit(timescore_message, timescore_message_rect)
                if timescore >= timeLimit:
                    screen.blit(time_limit, time_limit_rect)
            
            draw_RL_screen()
            draw_Qtable()
            #AGENT
            if not RL_finished:
                for i in range(20): #run 50 RL steps per frame
                    stepRLagent()
            if RL_start_time is None:
                RL_start_time = int(pygame.time.get_ticks() / 1000)

            if not RL_finished:
                RL_timescore = display_timescore(RL_start_time, 900, "Agent")
            else:
                RL_timescore_message = main_font.render(f'Agent time: {RL_timescore} seconds', False, (255,0,0))
                RL_timescore_message_rect = RL_timescore_message.get_rect(center = (900,400))
                screen.blit(RL_timescore_message,RL_timescore_message_rect)
    pygame.display.update()
    clock.tick(100) 
    
#NOTES
#using classes and there are specific controls within that specific class
#--> pygame.mouse and pygame.keys

