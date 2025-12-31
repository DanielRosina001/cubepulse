"""
Scramble generation module for CubePulse. 
"""

import random

def generate_scramble(len_range=(20, 25)):
    """
    Generate a random scramble for a Rubik's Cube.
    """
    l = random.randint(len_range[0], len_range[1])
    moves = ['R', 'L', 'U', 'D', 'F', 'B']
    modifiers = ['', "'", '2']

    scramble = []
    last_axis = None

    axis_map = {
        'R': 'RL', 'L': 'RL',
        'U': 'UD', 'D': 'UD',
        'F': 'FB', 'B': 'FB'
    }

    for _ in range(l):
        while True:
            move = random.choice(moves)
            modifier = random.choice(modifiers)

            current_axis = axis_map[move]
            if last_axis == current_axis:
                continue

            scramble.append(f"{move}{modifier}")
            last_axis = current_axis
            break

    return ' '.join(scramble)

if __name__ == "__main__":
    print("Sample scrambles:")
    for i in range(5):
        print(f"{i+1}. {generate_scramble()}")
