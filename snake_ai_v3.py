import pygame
from sys import exit
import random
import math
import json
import os
import time

#Changed inputs from telling if danger in directions to distance to danger in directions, takes inputs down from 13 to 9

# TO-DO
#DONE   add lines between text
#DONE   text for hidemode
#       more stats
#DONE   graph of progress per generation (maybe every 10?)
#DONE   tweak values
#DONE   add json file for top snake/top 20 that can be loaded or saved with button
#DONE   make it so tail is given value of 3 so ai can collide with tail
#DONE   add elitism


MUTATION_RATE = 0.15 # plus or minus a flat range of values to bias and weight
PERCENT_PARAMS = 0.1 #0 < num < 1, proportion of parameters that are being mutated

generations= 1
numBoards = 10 #this is num board in x, y, real num is this squared 10 is optimal, anything else too laggy
numWidthSquares = 25 #make odd
numHeightSquares = 15 #make odd
currStep = 0
baseStepsBeforeDeath = 100 #this will be added to 10*ApplesEaten for each snake

graphPoints = []
addPointEvery = 1 #adds a point every x generations
numPointsX = 7


MAX_GAME_WIDTH = 1250
MAX_GAME_HEIGHT = 750
SIDEBAR_WIDTH = 200

square_size = min(MAX_GAME_WIDTH // (numWidthSquares * numBoards),MAX_GAME_HEIGHT // (numHeightSquares * numBoards))

BOARD_WIDTH = square_size*numWidthSquares
BOARD_HEIGHT = square_size*numHeightSquares

GAME_WIDTH = BOARD_WIDTH*numBoards
GAME_HEIGHT = BOARD_HEIGHT*numBoards

move_speed = 150
str_move_speed = str(move_speed)

speed_box = pygame.Rect(GAME_WIDTH + 20, 160, 100, 30)
clickedOnSpeed = False

showBoard = True
show_Box = pygame.Rect(GAME_WIDTH + 20, speed_box.y + 90, 50, 30)
hide_Box = pygame.Rect(GAME_WIDTH + 20 + show_Box.width, show_Box.y, show_Box.width, show_Box.height)

save_load = False
save_Box = pygame.Rect(GAME_WIDTH + 20, show_Box.y + 65, 50, 30)
load_Box = pygame.Rect(GAME_WIDTH + 20 + save_Box.width, save_Box.y, save_Box.width, save_Box.height)

ableToMove = True

snakes = []
topSnakes = []
eliteSnakes = []
numElites = min(2, numBoards**2) #if it's a 1x1 board it will try to create 2 elites.

setApple_X = random.randint(0, numWidthSquares - 1)
setApple_Y = random.randint(0, numHeightSquares - 1)
while setApple_X == min(numWidthSquares - 2, 2) and setApple_Y == int(numHeightSquares/2):
    setApple_X = random.randint(0, numWidthSquares - 1)
    setApple_Y = random.randint(0, numHeightSquares - 1)

class Snake():
    def __init__(self, copy, w1, b1, w2, b2):
        self.x = min(numWidthSquares - 2, 2)
        self.y = int(numHeightSquares/2)
        self.x_velo = 1
        self.y_velo = 0
        self.s = False #stop var
        self.list = [[self.x, self.y]]
        self.applesEaten = 0
        self.board = []
        self.stepsSinceLastApple = 0
        self.stepsAlive = 0

        self.apple_x = 0
        self.apple_y = 0

        self.score = 0 #total score, what algorithm is rewarding off of
        self.appleScore = 0 #this is the score from eating apples minus steps to eat apple
        self.distanceScore = 0 #change in distance from apple
        
        #these are the weights passing from 12 input neurons to 6 hidden neurons, so it is a 2d array
        #each row is 1 hidden neuron's 12 input weights

        #13th input will be #steps until death, hopes to avoid looping

        #in this version, i have combined collsion on movement and distance to wall from 8 to 4, so only 9 inputs

        if copy:
            self.weights1 = w1
            self.weights2 = w2
            self.bias1 = b1
            self.bias2 = b2
        else:
            self.weights1 = []
            for i in range(6):
                temp = []
                for j in range(9):
                    temp.append(random.random()*2 - 1) #random value -1 < x < 1
                self.weights1.append(temp)
            
            #each hidden neuron has a bias, size 6 for each hidden
            self.bias1 = []
            for j in range(6):
                self.bias1.append(random.random()*2 - 1)
            
            #4 output neurons, these are weights passing on connection from hidden to output
            self.weights2 = []
            for i in range(4):
                temp = []
                for j in range(6):
                    temp.append(random.random()*2 - 1) #random value -1 < x < 1
                self.weights2.append(temp)
            
            self.bias2 = []
            for j in range(4):
                self.bias2.append(random.random()*2 - 1)


pygame.init()
window = pygame.display.set_mode((GAME_WIDTH + SIDEBAR_WIDTH, GAME_HEIGHT))
pygame.display.set_caption("Snake")
#screen setup

clock = pygame.time.Clock()

def loadTop():
    global topSnakes, save_load
    #kill all snakes, and set top to however many saved snakes we have
    savedSnakes = []

    file_path = os.path.expanduser("~/Downloads/best_snake_v3.json")

    if os.path.exists(file_path):
        for snake in snakes:
            snake.s = True
        with open(file_path) as f:
            savedSnakes = json.load(f)
    else:
        print("No saved snakes to Load")
        return

    topSnakes = []

    for data in savedSnakes:
        snake = Snake(True, data["w1"], data["b1"], data["w2"], data["b2"])
        topSnakes.append(snake)
    
    nextGeneration()
    save_load = True

def saveTop():
    data = []
    for snake in topSnakes:
        best_snake_data = {"w1": snake.weights1, "b1": snake.bias1, "w2": snake.weights2, "b2": snake.bias2}
        data.append(best_snake_data)

    file_path = os.path.expanduser("~/Downloads/best_snake_v3.json")

    with open(file_path, "w") as f:
        json.dump(data, f, indent=2)

def getinputs(snake):
    #inputs are apple coords relative to head, snake velocities, danger all dirs, distance to wall all dirs
    #this gives 12 inputs which will be returned as list
    #we also want all of these to be between -1 and 1 so they will be normalized

    apple_x = 3*(snake.apple_x - snake.x)/(numWidthSquares - 1)
    apple_y = 3*(snake.apple_y - snake.y)/(numHeightSquares - 1)
    #normalized

    #velos stored already

    distance_wall_up = (snake.y / (numHeightSquares - 1)) * 2 - 1
    distance_wall_down = ((numHeightSquares - 1 - snake.y) / (numHeightSquares - 1)) * 2 - 1
    distance_wall_left = (snake.x / (numWidthSquares - 1)) * 2 - 1
    distance_wall_right = ((numWidthSquares - 1 - snake.x) / (numWidthSquares - 1)) * 2 - 1

    #distanced normalized, done first to help with next part

    row = snake.x - 1
    dist_player_left = 0 #means would cause colision
    while row >= 0:
        if (snake.board[snake.y][row] == 2):
            break
        row -= 1
        dist_player_left += 1
    dist_player_left = (dist_player_left / (numWidthSquares - 1)) * 2 - 1
    dist_player_left = min(distance_wall_left, dist_player_left)

    row = snake.x + 1
    dist_player_right = 0 #means would cause colision
    while row < numWidthSquares:
        if (snake.board[snake.y][row] == 2):
            break
        row += 1
        dist_player_right += 1
    dist_player_right = ((dist_player_right) / (numWidthSquares - 1)) * 2 - 1
    dist_player_right = min(distance_wall_right, dist_player_right)


    col = snake.y - 1
    dist_player_up = 0 #means would cause colision
    while col >= 0:
        if (snake.board[col][snake.x] == 2):
            break
        col -= 1
        dist_player_up += 1
    dist_player_up = (dist_player_up / (numHeightSquares - 1)) * 2 - 1
    dist_player_up = min(distance_wall_up, dist_player_up)


    col = snake.y + 1
    dist_player_down = 0 #means would cause colision
    while col < numHeightSquares:
        if (snake.board[col][snake.x] == 2):
            break
        col += 1
        dist_player_down += 1
    dist_player_down = ((dist_player_down) / (numHeightSquares - 1)) * 2 - 1
    dist_player_down = min(distance_wall_down, dist_player_down)


    steps_until_death = (baseStepsBeforeDeath + 10*snake.applesEaten) - snake.stepsSinceLastApple
    steps_until_death = 2*(steps_until_death)/(baseStepsBeforeDeath + 10*snake.applesEaten) - 1
    #normalized
    
    return [apple_x, apple_y, snake.x_velo, snake.y_velo, dist_player_up, dist_player_down, dist_player_left, dist_player_right, steps_until_death]




def draweyes(snake):
    eyeball_size = int(square_size/6)
    if snake.x_velo == -1 or snake.y_velo == -1:
        pygame.draw.rect(window, (0, 0, 0), (snake.x*square_size + eyeball_size + offset_x, snake.y*square_size + eyeball_size + offset_y, eyeball_size, eyeball_size))
    if snake.x_velo == 1 or snake.y_velo == -1:
        pygame.draw.rect(window, (0, 0, 0), ((snake.x + 1)*square_size - 2*eyeball_size + offset_x, snake.y*square_size + eyeball_size + offset_y, eyeball_size, eyeball_size))
    if snake.x_velo == 1 or snake.y_velo == 1:
        pygame.draw.rect(window, (0, 0, 0), ((snake.x + 1)*square_size - 2*eyeball_size + offset_x, (snake.y + 1)*square_size - 2*eyeball_size + offset_y, eyeball_size, eyeball_size))
    if snake.x_velo == -1 or snake.y_velo == 1:
        pygame.draw.rect(window, (0, 0, 0), (snake.x*square_size + eyeball_size + offset_x, (snake.y + 1)*square_size - 2*eyeball_size + offset_y, eyeball_size, eyeball_size))
            
    minieyeball_size = int(eyeball_size/2)
    if snake.x_velo == -1 or snake.y_velo == -1:
        pygame.draw.rect(window, (255, 255, 255), (snake.x*square_size + eyeball_size + offset_x, snake.y*square_size + eyeball_size + offset_y, minieyeball_size, minieyeball_size))
    if snake.x_velo == 1 or snake.y_velo == -1:
        pygame.draw.rect(window, (255, 255, 255), ((snake.x + 1)*square_size - 2*eyeball_size + offset_x, snake.y*square_size + eyeball_size + offset_y, minieyeball_size, minieyeball_size))
    if snake.x_velo == 1 or snake.y_velo == 1:
        pygame.draw.rect(window, (255, 255, 255), ((snake.x + 1)*square_size - 2*eyeball_size + offset_x, (snake.y + 1)*square_size - 2*eyeball_size + offset_y, minieyeball_size, minieyeball_size))
    if snake.x_velo == -1 or snake.y_velo == 1:
        pygame.draw.rect(window, (255, 255, 255), (snake.x*square_size + eyeball_size + offset_x, (snake.y + 1)*square_size - 2*eyeball_size + offset_y, minieyeball_size, minieyeball_size))

def boardArraySetup(snake):
    for i in range (0, numHeightSquares):
        temp = []
        for i in range (0, numWidthSquares):
            temp.append(0)
        snake.board.append(temp)
    
    snake.board[snake.y][snake.x] = 2

def randomApple(snake):
     #before, each snake would get their own random apple, now each snake gets a set first apple, then random apple after
    
    if snake.applesEaten == 0:
        snake.apple_x = setApple_X
        snake.apple_y = setApple_Y
    else:
        snake.apple_x = random.randint(0, numWidthSquares - 1)
        snake.apple_y = random.randint(0, numHeightSquares - 1)

        while (snake.board[snake.apple_y][snake.apple_x] != 0):
            snake.apple_x = random.randint(0, numWidthSquares - 1)
            snake.apple_y = random.randint(0, numHeightSquares - 1)

    snake.board[snake.apple_y][snake.apple_x] = 1
    

def move():
    global ableToMove, currStep
    ableToMove = True
    currStep += 1
    for snake in snakes:

        if not snake.s:

            #finds dist from apple, will be used to compare after to see if moved closer or further, helps score the snake
            oldDistFromApple = abs(snake.apple_x - snake.x) + abs(snake.apple_y - snake.y)

            for col in range (0, len(snake.board)):
                for row in range (0, len(snake.board[0])):
                    if snake.board[col][row] == 3:
                        snake.board[col][row] = 2
            #this clears board of all 3's before setting the new one, setting to player
            #there was a bug with ghost 3s after eating an apple
            
            snake.board[snake.list[0][1]][snake.list[0][0]] = 3 #sets tail to 3, allows snake to calculate moving to current tail pos
            #need to compensate for this in draw fn


            appleEaten = False
            inputs = getinputs(snake)

            #send inputs to hidden layer
            b = 0
            hidden_vals = []
            for neuron in snake.weights1:
                i = 0
                sum = 0
                for weight in neuron:
                    sum +=weight*inputs[i]
                    i += 1
                sum += snake.bias1[b]
                b += 1
                hidden_vals.append(2*math.atan(sum)/math.pi) #normalized hidden layer
            
            #send those vals to output neurons
            b = 0
            output_vals = []
            for neuron in snake.weights2:
                i = 0
                sum = 0
                for weight in neuron:
                    sum += weight*hidden_vals[i]
                    i += 1
                sum += snake.bias2[b]
                b += 1
                output_vals.append(sum)

            #no need for activation function, we take the direction with highest value and pick it

            #if given an illegal direction (going opposite direction of current), the bot will pick
            #the second highest direction

            max_i = 0
            max = output_vals[0]
            for i in range(0, 4):
                val = output_vals[i]
                if (val > max):
                    max = val
                    max_i = i
            output_vals[max_i] = min(min(output_vals[0], output_vals[1]), min(output_vals[2], output_vals[3])) - 1

            second_max_i = 0
            second_max = output_vals[0]
            for i in range(0, 4):
                val = output_vals[i]
                if (val > second_max):
                    second_max = val
                    second_max_i = i

            #this calls setting the velocities. however if illegal, it sets max to second_max, and then recalls it once
            while (second_max_i != -1):
                if (max_i == 0):
                    if snake.x_velo == 1:
                        max_i = second_max_i
                    else:
                        snake.x_velo = -1
                        snake.y_velo = 0
                        second_max_i = -1
                
                elif (max_i == 1):
                    if snake.x_velo == -1:
                        max_i = second_max_i
                    else:
                        snake.x_velo = 1
                        snake.y_velo = 0
                        second_max_i = -1
                elif (max_i == 2):
                    if snake.y_velo == 1:
                        max_i = second_max_i
                    else:
                        snake.y_velo = -1
                        snake.x_velo = 0
                        second_max_i = -1
                elif (max_i == 3):
                    if snake.y_velo == -1:
                        max_i = second_max_i
                    else:
                        snake.y_velo = 1
                        snake.x_velo = 0
                        second_max_i = -1

            snake.x += snake.x_velo
            snake.y += snake.y_velo


            if (snake.x < 0 or snake.x > numWidthSquares - 1 or snake.y < 0 or snake.y > numHeightSquares - 1):
                snake.s = True #sets stop for snake true, make it end later
                continue
            if snake.board[snake.y][snake.x] == 2:
                snake.s = True
                continue
                #this iterates one more time to check if colided with tail before moving tail
            elif snake.board[snake.y][snake.x] == 1:
                snake.appleScore += 200 - 0.5*snake.stepsSinceLastApple
                snake.applesEaten += 1
                appleEaten = True
                snake.stepsSinceLastApple = 0
                snake.stepsAlive += 1
            else:
                snake.board[snake.list[0][1]][snake.list[0][0]] = 0
                snake.list.pop(0)
                snake.stepsSinceLastApple += 1
                snake.stepsAlive += 1
            snake.board[snake.y][snake.x] = 2
            temp = [snake.x, snake.y]
            snake.list.append(temp)

            
            newDistFromApple = 0
            if not appleEaten:
                newDistFromApple = abs(snake.apple_x - snake.x) + abs(snake.apple_y - snake.y)
            #if apple eaten, sets distance to 0, otherwise there would be no current apple on board.

            #snake score is also increased by 150 - steps to eat apple when eating apples
            snake.distanceScore += 2*(oldDistFromApple - newDistFromApple)
            snake.score = snake.appleScore + snake.distanceScore#update score

            if (snake.stepsSinceLastApple >= baseStepsBeforeDeath + 10*snake.applesEaten): #kill itself if in loop, gives longer snakes more moves
                snake.s = True

            if appleEaten:
                randomApple(snake)


def draw():
    global offset_x, offset_y

    window.fill((0, 0, 0)) #fill board black/clear

    if showBoard:
        overlay = pygame.Surface((BOARD_WIDTH, BOARD_HEIGHT), pygame.SRCALPHA)
        text_font = pygame.font.SysFont("Arial", min(int(GAME_WIDTH/numBoards/10), int(GAME_HEIGHT/numBoards/10)), bold=True)
        text_render = text_font.render("GAME OVER", True, "white")

        for c in range(1, numBoards):
            pygame.draw.line(window, (40, 40, 40), (c*BOARD_WIDTH, 0), (c*BOARD_WIDTH, GAME_HEIGHT), width=1)
        for r in range(1, numBoards):
            pygame.draw.line(window, (40, 40, 40), (0, r*BOARD_HEIGHT), (GAME_WIDTH, r*BOARD_HEIGHT), width=1)

        for c in range(0, numBoards):
            for r in range(0, numBoards):
                curr = snakes[c*numBoards + r]
                offset_x = BOARD_WIDTH*r
                offset_y = BOARD_HEIGHT*c

                for row in range(len(curr.board)):
                    for item in range(len(curr.board[0])):
                        if curr.board[row][item] == 1:
                            pygame.draw.rect(window, (255, 0, 0), (item*square_size + 1 + offset_x, row*square_size + 1 + offset_y, square_size - 2, square_size - 2))
                        if curr.board[row][item] == 2 or curr.board[row][item] == 3:
                            pygame.draw.rect(window, (0, 255, 0), (item*square_size + 1 + offset_x, row*square_size + 1 + offset_y, square_size - 2, square_size - 2))
                if curr.s:
                    overlay.fill((255, 0, 0, 65))  # Red with low opacity
                    window.blit(overlay, (offset_x, offset_y))
                    #makes screen go red
                    text_rect = text_render.get_rect(center=(BOARD_WIDTH//2 + offset_x, BOARD_HEIGHT//2 + offset_y))
                    window.blit(text_render, text_rect)
                else:
                    pass
                    #draweyes(curr) optional, but cant see it on most board sizes. was used when only 1 instance of snake running

    numSnakesRem = 0
    avgNumApp = 0
    maxLen = -1
    for snake in snakes:
        if not snake.s:
            numSnakesRem += 1
        avgNumApp += snake.applesEaten
        if snake.applesEaten > maxLen:
            maxLen = snake.applesEaten
    avgNumApp /= len(snakes)
    avgNumApp = int(avgNumApp*100)/100
    maxLen += 1 #len is 1 + num apples eaten

    text_font = pygame.font.SysFont("Arial", 20, bold=True)
    text_render = text_font.render("Generation #" + str(generations), True, "white")
    text_rect = text_render.get_rect(topleft=(GAME_WIDTH + 20, 10))
    window.blit(text_render, text_rect)

    text_font = pygame.font.SysFont("Arial", 15, bold=False)
    text_render = text_font.render("# Snakes Left: " + str(numSnakesRem), True, "white")
    text_rect = text_render.get_rect(topleft=(GAME_WIDTH + 20, 40))
    window.blit(text_render, text_rect)

    text_render = text_font.render("Avg # Apples Eaten: " + str(avgNumApp), True, "white")
    text_rect = text_render.get_rect(topleft=(GAME_WIDTH + 20, 60))
    window.blit(text_render, text_rect)

    text_render = text_font.render("# of Steps: " + str(currStep), True, "white")
    text_rect = text_render.get_rect(topleft=(GAME_WIDTH + 20, 80))
    window.blit(text_render, text_rect)

    text_render = text_font.render("Longest Snake: " + str(maxLen), True, "white")
    text_rect = text_render.get_rect(topleft=(GAME_WIDTH + 20, 100))
    window.blit(text_render, text_rect)

    pygame.draw.line(window, (100, 100, 100), (GAME_WIDTH + 20, speed_box.y - 30), (GAME_WIDTH + SIDEBAR_WIDTH - 20, speed_box.y - 30), width=1)

    #draw speed input box and text
    label = text_font.render("Move Speed (ms):", True, "white")
    window.blit(label, (GAME_WIDTH + 20, speed_box.y - 20))

    if (clickedOnSpeed):
        pygame.draw.rect(window, (100, 200, 255), speed_box, 2)
    else:
        pygame.draw.rect(window, (100, 100, 100), speed_box, 2)
    text = text_font.render(str_move_speed, True, "white")
    window.blit(text, (speed_box.x + 5, speed_box.y + 5))

    text_font = pygame.font.SysFont("Arial", 12, bold=False)
    label = text_font.render("(Press Enter to Set)", True, "white")
    window.blit(label, (GAME_WIDTH + 20, speed_box.y + 35))


    text_font = pygame.font.SysFont("Arial", 15, bold=False)
    label = text_font.render("Show/Hide Boards", True, "white")
    window.blit(label, (GAME_WIDTH + 20, show_Box.y - 22))

    label = text_font.render("Save/Load JSON", True, "white")
    window.blit(label, (GAME_WIDTH + 20, show_Box.y + 45))

    #draw show board
    if (showBoard):
        pygame.draw.rect(window, (100, 200, 255), show_Box, 2)
        pygame.draw.rect(window, (100, 100, 100), hide_Box, 2)
    else:
        pygame.draw.rect(window, (100, 200, 255), hide_Box, 2)
        pygame.draw.rect(window, (100, 100, 100), show_Box, 2)

    text_font = pygame.font.SysFont("Arial", 13, bold=True)
    text_render = text_font.render("Show", True, "white")
    text_rect = text_render.get_rect(center=(show_Box.x + show_Box.width/2, show_Box.y + show_Box.height/2))
    window.blit(text_render, text_rect)

    text_render = text_font.render("Hide", True, "white")
    text_rect = text_render.get_rect(center=(hide_Box.x + hide_Box.width/2, hide_Box.y + hide_Box.height/2))
    window.blit(text_render, text_rect)

    #draw save/load

    pygame.draw.rect(window, (46, 158, 30), save_Box, 2)
    pygame.draw.rect(window, (66, 66, 224), load_Box, 2)

    text_render = text_font.render("Save", True, "white")
    text_rect = text_render.get_rect(center=(save_Box.x + save_Box.width/2, save_Box.y + save_Box.height/2))
    window.blit(text_render, text_rect)

    text_render = text_font.render("Load", True, "white")
    text_rect = text_render.get_rect(center=(load_Box.x + load_Box.width/2, load_Box.y + load_Box.height/2))
    window.blit(text_render, text_rect)

    #this is set to true when clicked, and false when new gen made. Confirmation that you clicked
    if save_load:
        text_render = text_font.render("Success!", True, "green")
        text_rect = text_render.get_rect(center=((load_Box.x + load_Box.width + GAME_WIDTH + SIDEBAR_WIDTH)/2 - 5, (load_Box.y + load_Box.y + load_Box.height)/2))
        window.blit(text_render, text_rect)

    pygame.draw.line(window, (100, 100, 100), (GAME_WIDTH + 20, save_Box.y + save_Box.height + 15), (GAME_WIDTH + SIDEBAR_WIDTH - 20, save_Box.y + save_Box.height + 15), width=1)

    #GRAPH

    text_render = text_font.render("Avg # Apples vs. Gen #", True, "white")
    text_rect = text_render.get_rect(center=((GAME_WIDTH + GAME_WIDTH + SIDEBAR_WIDTH)/2, save_Box.y + save_Box.height + 15 + 20))
    window.blit(text_render, text_rect)

    width_graph = SIDEBAR_WIDTH - 55
    #top left cords
    graph_x = GAME_WIDTH + 35
    graph_y = save_Box.y + save_Box.height + 50
    pygame.draw.line(window, (100, 100, 100), (graph_x, graph_y), (graph_x, graph_y + width_graph), width=1)
    pygame.draw.line(window, (100, 100, 100), (graph_x, graph_y + width_graph), (graph_x + width_graph, graph_y + width_graph), width=1)

    text_font = pygame.font.SysFont("Arial", 11, bold=True)
    text_render = text_font.render("# App", True, "white")
    text_rect = text_render.get_rect(center=((GAME_WIDTH + graph_x)/2, (2*graph_y + width_graph)/2))
    window.blit(text_render, text_rect)

    text_render = text_font.render("# Gens", True, "white")
    text_rect = text_render.get_rect(center=((2*graph_x + width_graph)/2, graph_y + width_graph + 23))
    window.blit(text_render, text_rect)

    #every x generations, add a point

    #can only fit y points on graph, so take generation of recent point/(y points - 1) to determine what we count by on x
    #then for y axis, take max avg # as top point, 0 as bottom and then divide by y points and count down by max avg/num points rounded to 2 decim

    realPoints = []

    #x-axis expands every 100 generations
    maxGen = 100
    if graphPoints != []:
        maxGen = max(100, math.ceil(graphPoints[-1][0] / 100) * 100)
    #max gen begins at 100, and every 100 gens it increases, using rounding of the max gen in graphpoints

    #y-axis expands when a new highest average is reached, starts at 1
    maxAvg = 1
    for point in graphPoints:
        if point[1] > maxAvg:
            maxAvg = math.ceil(point[1])

    #x-axis labels
    for i in range(numPointsX):
        gen = round(i * maxGen / (numPointsX - 1))
        x = graph_x + i * width_graph / (numPointsX - 1)

        text_render = text_font.render(str(gen), True, "white")
        text_rect = text_render.get_rect(center=(x, graph_y + width_graph + 10))
        window.blit(text_render, text_rect)


    #y-axis labels
    #pick an even number so that the title # apps is visible between 2 numbers. 
    for i in range(4):
        value = maxAvg * i / (4 - 1)
        y = graph_y + width_graph - i * width_graph / (4 -1)

        text_render = text_font.render(str(round(value, 2)), True, "white")
        text_rect = text_render.get_rect(center=(graph_x - 13, y))
        window.blit(text_render, text_rect)

    #plot all points with line between
    previous = None

    for point in graphPoints:
        gen = point[0]
        avg = point[1]

        x = graph_x + (gen / maxGen) * width_graph
        y = graph_y + width_graph - (avg / maxAvg) * width_graph

        pos = (int(x), int(y))

        pygame.draw.circle(window, (0, 100, 255), pos, 2)

        if previous is not None:
            pygame.draw.line(window, (0, 100, 255), previous, pos, 1)

        previous = pos
        




def checkAllDead():
    global topSnakes
    for snake in snakes:
        if not snake.s:
            return
    #if a snake is alive, return

    topSnakes = sorted(snakes, key=lambda snake: snake.score, reverse=True)[:max(1, int(numBoards*numBoards/5))]
    nextGeneration()

def nextGeneration():
    global snakes, topSnakes, generations, currStep, eliteSnakes, setApple_X, setApple_Y, save_load, graphPoints
    draw()
    pygame.display.update()
    pygame.time.set_timer(move_timer, 0)
    save_load = False

    setApple_X = random.randint(0, numWidthSquares - 1)
    setApple_Y = random.randint(0, numHeightSquares - 1)
    while setApple_X == min(numWidthSquares - 2, 2) and setApple_Y == int(numHeightSquares/2):
        setApple_X = random.randint(0, numWidthSquares - 1)
        setApple_Y = random.randint(0, numHeightSquares - 1)

    #adds graph point
    if (generations%addPointEvery == 0):
        avgNumApp = 0
        for snake in snakes:
            avgNumApp += snake.applesEaten
        avgNumApp /= len(snakes)
        avgNumApp = int(avgNumApp*100)/100

        graphPoints.append([generations, avgNumApp])
    

    generations += 1
    currStep = 0

    #time.sleep(1) wait a second before respawn, optional but gives time to observe final stats
    pygame.time.set_timer(move_timer, move_speed)

    snakes = []
    eliteSnakes = topSnakes[:numElites]
    #respawn snakes based on top snake

    for eSnake in eliteSnakes:
        snakes.append(Snake(True, eSnake.weights1, eSnake.bias1, eSnake.weights2, eSnake.bias2,))

    for _ in range(numBoards*numBoards - len(eliteSnakes)):
        randSnake1 = topSnakes[random.randint(0, len(topSnakes) - 1)]
        randSnake2 = randSnake1
        randSnake3 = randSnake1
        randSnake4 = randSnake1

        #optional crossbreeding below, suboptimal for early generations

        #randSnake2 = topSnakes[random.randint(0, len(topSnakes) - 1)]
        #randSnake3 = topSnakes[random.randint(0, len(topSnakes) - 1)]
        #randSnake4 = topSnakes[random.randint(0, len(topSnakes) - 1)]
        #picks random snakes, and sets weights and biases to +- 20%

        randw1 = []
        randw2 = []
        randb1 = []
        randb2 = []

        for i in range (len(randSnake1.weights1)):
            temp = []
            for j in range (len(randSnake1.weights1[0])):
                temp.append(0)
            randw1.append(temp)
        for i in range (len(randSnake2.weights2)):
            temp = []
            for j in range (len(randSnake2.weights2[0])):
                temp.append(0)
            randw2.append(temp)

        for col in range(0, len(randSnake1.weights1)):
            for row in range(0, len(randSnake1.weights1[0])):
                randw1[col][row] = randSnake1.weights1[col][row]
                if (random.random() < PERCENT_PARAMS):
                    randw1[col][row] += random.uniform(-1*MUTATION_RATE, MUTATION_RATE)
        
        for col in range(0, len(randSnake2.weights2)):
            for row in range(0, len(randSnake2.weights2[0])):
                randw2[col][row] = randSnake2.weights2[col][row]
                if (random.random() < PERCENT_PARAMS):
                    randw2[col][row] += random.uniform(-1*MUTATION_RATE, MUTATION_RATE)

        for b in range(0, len(randSnake3.bias1)):
            if (random.random() < PERCENT_PARAMS):
                randb1.append(randSnake3.bias1[b] + random.uniform(-1*MUTATION_RATE, MUTATION_RATE))
            else:
                randb1.append(randSnake3.bias1[b])

        for b in range(0, len(randSnake4.bias2)):
            if (random.random() < PERCENT_PARAMS):
                randb2.append(randSnake4.bias2[b] + random.uniform(-1*MUTATION_RATE, MUTATION_RATE))
            else:
                randb2.append(randSnake4.bias2[b])

        snakes.append(Snake(True, randw1, randb1, randw2, randb2))

    for snake in snakes:
        boardArraySetup(snake)
        randomApple(snake)
    
    

for _ in range(numBoards*numBoards):
    snakes.append(Snake(False, None, None, None, None))

for snake in snakes:
    boardArraySetup(snake)
    randomApple(snake)

move_timer = pygame.USEREVENT + 0
pygame.time.set_timer(move_timer, move_speed)


while True:
    for event in pygame.event.get():
         #allows us to quit program
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()
        if event.type == move_timer:
            move()
            checkAllDead()

        if event.type == pygame.MOUSEBUTTONDOWN:
            clickedOnSpeed = speed_box.collidepoint(event.pos)
            if clickedOnSpeed:
                pygame.time.set_timer(move_timer, max(3, move_speed))
            else:
                str_move_speed = str(move_speed) #if exit while typing, the str goes back to normal
            if show_Box.collidepoint(event.pos):
                showBoard = True
            elif hide_Box.collidepoint(event.pos):
                showBoard = False
            elif save_Box.collidepoint(event.pos):
                saveTop()
                save_load = True
            elif load_Box.collidepoint(event.pos):
                loadTop()

        if event.type == pygame.KEYDOWN and clickedOnSpeed:
            if event.key == pygame.K_RETURN:
                if str_move_speed.isdigit() and int(str_move_speed) > 0:
                    move_speed = int(str_move_speed)
                    pygame.time.set_timer(move_timer, move_speed)
                    clickedOnSpeed = False

            elif event.key == pygame.K_BACKSPACE:
                str_move_speed = str_move_speed[:-1]

            elif event.unicode.isdigit():
                str_move_speed += event.unicode
    draw()       
    pygame.display.update()
    clock.tick(60)