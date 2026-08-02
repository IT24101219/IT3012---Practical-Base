import random
import tkinter as tk

DIRECTIONS = ['Up', 'Right', 'Down', 'Left']

DIRECTION_DELTAS = {
    'Up':    (0,  1),
    'Right': (1,  0),
    'Down':  (0, -1),
    'Left':  (-1, 0),
}

TURN_LEFT = {
    'Up': 'Left', 'Left': 'Down', 'Down': 'Right', 'Right': 'Up'
}
TURN_RIGHT = {
    'Up': 'Right', 'Right': 'Down', 'Down': 'Left', 'Left': 'Up'
}


class VisualGridHuntGame:

    def __init__(self, width=10, height=10, num_food=10, num_opponents=2, custom_walls=None, num_traps=4):
        self.width = width
        self.height = height
        self.agent_pos = [0, 0]
        self.facing = 'Up'

        if custom_walls is not None:
            self.walls = set(custom_walls)
        else:
            self.walls = {(2, 2), (2, 3), (5, 5), (6, 5), (3, 7)}

        self.food_positions = set()
        while len(self.food_positions) < num_food:
            fx = random.randint(0, self.width - 1)
            fy = random.randint(0, self.height - 1)
            pos_tuple = (fx, fy)
            if pos_tuple != (0, 0) and pos_tuple not in self.walls:
                self.food_positions.add(pos_tuple)

        self.opponents = []
        while len(self.opponents) < num_opponents:
            ox = random.randint(0, self.width - 1)
            oy = random.randint(0, self.height - 1)
            op_pos = [ox, oy]
            if tuple(op_pos) != (0, 0) and tuple(op_pos) not in self.walls and tuple(op_pos) not in self.food_positions:
                self.opponents.append(op_pos)

        self.toxic_traps = set()
        while len(self.toxic_traps) < num_traps:
            tx = random.randint(0, self.width - 1)
            ty = random.randint(0, self.height - 1)
            trap_tuple = (tx, ty)
            if trap_tuple != (0, 0) and trap_tuple not in self.walls and trap_tuple not in self.food_positions:
                self.toxic_traps.add(trap_tuple)

        self.score = 0
        self.steps = 0
        self.collision = False

    def _adjacent_cell(self):
        dx, dy = DIRECTION_DELTAS[self.facing]
        return (self.agent_pos[0] + dx, self.agent_pos[1] + dy)

    def get_percept(self) -> dict:
        ahead = self._adjacent_cell()
        wall_ahead = (
            ahead[0] < 0 or ahead[0] >= self.width or
            ahead[1] < 0 or ahead[1] >= self.height or
            ahead in self.walls
        )
        return {
            'wall_ahead': wall_ahead,
            'food_here': tuple(self.agent_pos) in self.food_positions,
            'smells_toxin': tuple(self.agent_pos) in self.toxic_traps,
            'collision': self.collision,
            'score': self.score,
            'remaining_food': len(self.food_positions),
        }

    def execute_action(self, action: str):
        self.steps += 1

        if action == 'turn_left':
            self.facing = TURN_LEFT[self.facing]
            return
        if action == 'turn_right':
            self.facing = TURN_RIGHT[self.facing]
            return

        if action == 'move_forward':
            dx, dy = DIRECTION_DELTAS[self.facing]
            new_pos = [self.agent_pos[0] + dx, self.agent_pos[1] + dy]
            if tuple(new_pos) in self.walls or not (0 <= new_pos[0] < self.width and 0 <= new_pos[1] < self.height):
                self.score -= 5
            else:
                self.agent_pos = new_pos

        if action == 'suck':
            tuple_pos = tuple(self.agent_pos)
            if tuple_pos in self.food_positions:
                self.food_positions.remove(tuple_pos)
                self.score += 20

        tuple_pos = tuple(self.agent_pos)
        if tuple_pos in self.toxic_traps:
            self.score -= 15

        for op in self.opponents:
            move = random.choice(['Up', 'Down', 'Left', 'Right', 'Stay'])
            if move == 'Up' and op[1] < self.height - 1:
                op[1] += 1
            elif move == 'Down' and op[1] > 0:
                op[1] -= 1
            elif move == 'Left' and op[0] > 0:
                op[0] -= 1
            elif move == 'Right' and op[0] < self.width - 1:
                op[0] += 1

            if op == self.agent_pos:
                self.score -= 50
                self.collision = True

    def is_done(self) -> bool:
        return len(self.food_positions) == 0 or self.steps >= 200 or self.collision


class SimpleReflexAgent:

    def sense_and_act(self, percept: dict) -> str:
        if percept['food_here']:
            return 'suck'
        if percept['wall_ahead']:
            return 'turn_left'
        return 'move_forward'


class ModelBasedAgent:

    def __init__(self):
        self.visited_positions = set()
        self.facing = 'Up'
        self.pos = [0, 0]
        self.last_action = None
        self.stuck_count = 0

    def _left_of(self, direction):
        return TURN_LEFT[direction]

    def _right_of(self, direction):
        return TURN_RIGHT[direction]

    def _cell_in_direction(self, direction):
        dx, dy = DIRECTION_DELTAS[direction]
        return (self.pos[0] + dx, self.pos[1] + dy)

    def sense_and_act(self, percept: dict) -> str:
        self.visited_positions.add(tuple(self.pos))

        if self.last_action == 'move_forward' and not percept['wall_ahead']:
            dx, dy = DIRECTION_DELTAS[self.facing]
            self.pos = [self.pos[0] + dx, self.pos[1] + dy]
            self.visited_positions.add(tuple(self.pos))
        elif self.last_action == 'turn_left':
            self.facing = TURN_LEFT[self.facing]
        elif self.last_action == 'turn_right':
            self.facing = TURN_RIGHT[self.facing]

        if percept['food_here']:
            action = 'suck'
            self.last_action = action
            return action

        if percept['wall_ahead']:
            left_dir = self._left_of(self.facing)
            right_dir = self._right_of(self.facing)
            left_cell = self._cell_in_direction(left_dir)
            right_cell = self._cell_in_direction(right_dir)

            left_visited = left_cell in self.visited_positions
            right_visited = right_cell in self.visited_positions

            if left_visited and not right_visited:
                action = 'turn_right'
            else:
                action = 'turn_left'

            self.stuck_count += 1
            self.last_action = action
            return action

        ahead_cell = self._cell_in_direction(self.facing)
        if ahead_cell in self.visited_positions:
            self.stuck_count += 1
            if self.stuck_count > 3:
                action = 'turn_right'
                self.stuck_count = 0
                self.last_action = action
                return action

        self.stuck_count = 0
        action = 'move_forward'
        self.last_action = action
        return action


class GridGameGUI:

    def __init__(self, root, width=10, height=10, num_food=12, num_opponents=2, walls=None, agent_type='model'):
        self.root = root
        self.root.title("IT3012 - Lab 02: Agent Architectures")

        self.env = VisualGridHuntGame(width=width, height=height, num_food=num_food, num_opponents=num_opponents,
                                      custom_walls=walls)

        if agent_type == 'reflex':
            self.agent = SimpleReflexAgent()
        else:
            self.agent = ModelBasedAgent()

        max_canvas_dim = 600
        self.cell_size = max(20, min(max_canvas_dim // self.env.width, max_canvas_dim // self.env.height))

        canvas_w = self.env.width * self.cell_size
        canvas_h = self.env.height * self.cell_size

        self.canvas = tk.Canvas(root, width=canvas_w, height=canvas_h, bg="white")
        self.canvas.pack()

        self.label = tk.Label(root, text="Score: 0 | Steps: 0", font=("Arial", 14))
        self.label.pack(pady=10)

        self.btn = tk.Button(root, text="Start Simulation", command=self.run_loop, font=("Arial", 12), bg="#000066",
                             fg="white")
        self.btn.pack(pady=5)

        self.draw_grid()

    def draw_grid(self):
        self.canvas.delete("all")

        for x in range(self.env.width):
            for y in range(self.env.height):
                x1 = x * self.cell_size
                y1 = (self.env.height - 1 - y) * self.cell_size
                x2 = x1 + self.cell_size
                y2 = y1 + self.cell_size

                color = "#f1f5f9" if (x, y) not in self.env.walls else "#64748b"
                self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="#cbd5e1")

                if self.cell_size >= 40 and (x, y) in self.env.walls:
                    self.canvas.create_text(x1 + self.cell_size / 2, y1 + self.cell_size / 2, text="W",
                                            fill="white", font=("Arial", 8, "bold"))

        for fx, fy in self.env.food_positions:
            offset = self.cell_size * 0.25
            x1 = fx * self.cell_size + offset
            y1 = (self.env.height - 1 - fy) * self.cell_size + offset
            self.canvas.create_oval(x1, y1, x1 + self.cell_size * 0.5, y1 + self.cell_size * 0.5,
                                    fill="#f59e0b", outline="#d97706")

        for tx, ty in self.env.toxic_traps:
            offset = self.cell_size * 0.2
            x1 = tx * self.cell_size + offset
            y1 = (self.env.height - 1 - ty) * self.cell_size + offset
            self.canvas.create_rectangle(x1, y1, x1 + self.cell_size * 0.6, y1 + self.cell_size * 0.6,
                                         fill="#7e22ce", outline="#581c87")

        for ox, oy in self.env.opponents:
            offset = self.cell_size * 0.2
            x1 = ox * self.cell_size + offset
            y1 = (self.env.height - 1 - oy) * self.cell_size + offset
            self.canvas.create_rectangle(x1, y1, x1 + self.cell_size * 0.6, y1 + self.cell_size * 0.6,
                                         fill="#990000", outline="#7a0000")

        ax, ay = self.env.agent_pos
        offset = self.cell_size * 0.15
        x1 = ax * self.cell_size + offset
        y1 = (self.env.height - 1 - ay) * self.cell_size + offset
        self.canvas.create_oval(x1, y1, x1 + self.cell_size * 0.7, y1 + self.cell_size * 0.7,
                                fill="#000066", outline="#1e3a8a")

        dx, dy = DIRECTION_DELTAS[self.env.facing]
        cx = ax * self.cell_size + self.cell_size / 2
        cy = (self.env.height - 1 - ay) * self.cell_size + self.cell_size / 2
        tip_x = cx + dx * self.cell_size * 0.35
        tip_y = cy - dy * self.cell_size * 0.35
        self.canvas.create_line(cx, cy, tip_x, tip_y, fill="white", width=2, arrow=tk.LAST)

    def run_loop(self):
        self.btn.config(state="disabled")

        def step():
            if not self.env.is_done():
                percept = self.env.get_percept()
                action = self.agent.sense_and_act(percept)
                self.env.execute_action(action)

                self.draw_grid()
                agent_name = type(self.agent).__name__
                self.label.config(
                    text=f"[{agent_name}] Score: {self.env.score} | Steps: {self.env.steps} | Action: {action}"
                )
                self.root.after(200, step)
            else:
                if self.env.collision:
                    end_text = f"Collision! Game Over! Final Score: {self.env.score}"
                else:
                    end_text = f"Finished! Final Score: {self.env.score}"
                self.label.config(text=end_text)
                self.btn.config(state="normal")

        step()


if __name__ == "__main__":
    root = tk.Tk()
    app = GridGameGUI(root, width=10, height=10, num_food=12, num_opponents=0, agent_type='model')
    root.mainloop()