# Evolving Snake AI

A Python-based Snake AI that learns to play through a hand-built neural network and genetic algorithm. A population of 100 snakes plays simultaneously on individual game boards, evolving their behavior over successive generations.

<img width="2869" height="1536" alt="Evolving Snake AI Training Simulation" src="https://github.com/user-attachments/assets/9248f8bc-b175-4cde-ab24-9cbd01ffa0de" />

*Trained population after approximately 1,100 generations, alongside real-time performance graphs and statistics.*

## Features

- Custom neural network with a hidden layer
- Genetic algorithm with selection, mutation, and elitism
- Simultaneous training of multiple Snake agents that can be customized by the user
- Real-time performance visualization (graphs and statistics)
- Adjustable simulation speed and option to hide snakes
- Saving and loading trained neural networks using JSON files
- Fitness-based evolutionary training
- Comes with a pretrained JSON file containing 20 neural networks that can be imported using the blue "Load" button

## Technologies

- Python
- Pygame
- Neural networks
- Genetic algorithms

## Installation

Clone the repository:

```bash
git clone https://github.com/declannice1/evolving-snake-ai.git
cd evolving-snake-ai
```

Install the required dependency:

```bash
pip3 install pygame
```

Run the simulation:

```bash
python3 snake_ai_v3.py
```

To skip the initial training process, click the blue **Load** button to import the included pretrained neural networks and continue training.

## How It Works

Each snake uses environmental inputs to make movement decisions through a neural network. Agents are evaluated using a fitness function, and the highest-performing agents are selected to produce the next generation. Mutation introduces variation, allowing the population to discover improved strategies over time.

To prevent the snakes from looping infinitely, snakes will automatically be terminated if they don't collect an apple within a certain number of steps, using the equation:

`100 + 10 * number of apples eaten`

The snakes are given 9 input neurons:

- X apple coordinate relative to the head
- Y apple coordinate relative to the head
- Snake X velocity
- Snake Y velocity
- Distance from danger to the North
- Distance from danger to the South
- Distance from danger to the West
- Distance from danger to the East
- Number of steps left until death

Most inputs are normalized to the range [-1, 1] to keep their magnitudes comparable. Relative apple coordinates are scaled to [-3, 3] to emphasize the apple's location in the network's decision-making process.

These 9 inputs are then sent to 6 hidden layer neurons, which use a scaled arctangent activation function. The resulting values are then sent to 4 output neurons. Each output is associated with a direction: Up, Down, Left, or Right. The neuron with the highest output value determines which direction the snake decides to move in. The snake isn't allowed to turn 180 degrees, so if that is the highest output, the snake simply chooses the next highest output.

## Genetic Algorithm

At the end of each generation, the snakes are ranked based on their fitness scores, which reward collecting apples, collecting them efficiently, and moving closer to apples.

- **Selection:** The top 20% of snakes are selected as potential parents for the next generation.
- **Elitism:** The two highest-performing neural networks are carried over unchanged by default.
- **Mutation:** Each weight and bias has a 10% chance of being modified by a random value between -0.15 and 0.15.
- **Crossover:** Optional crossover between parent networks is included in the code but disabled by default.

Each neural network contains 88 trainable parameters, consisting of 78 weights and 10 biases.

The neural network, forward propagation, and genetic algorithm are implemented entirely from scratch without external machine learning libraries.

## Purpose

I developed this project to explore artificial intelligence, evolutionary computation, and neural networks through hands-on experimentation, while also having fun using Pygame to make a game that I was familiar with.

## Training Results

After approximately one hour of evolutionary training, the population reached generation 1,100 and achieved an average of approximately 16 apples per snake.

The agents developed increasingly effective movement and survival strategies without being explicitly programmed with a strategy for playing Snake.
