import random
from collections import deque
import heapq
import math
from logic_engine import KnowledgeBase

class GreedyGridAgent:
    def __init__(self):
        self.actions_pool = ['Up', 'Down', 'Left', 'Right']

    def sense_and_act(self, percept: dict) -> str:
        return random.choice(self.actions_pool)

class SearchAgent:
    def __init__(self, active_algo='BFS'):
        self.plan = []
        self.active_algo = active_algo

        self.kb = KnowledgeBase()

        self.kb.tell_rule(
            ['TargetVisible', 'HasDust'],
            'SafeToEngage'
        )

        self.kb.tell_rule(
            ['SafeToEngage', 'BloodseekerMissing'],
            'Retreat'
        )

    def _neighbors(self, pos, width, height, walls):
        x, y = pos
        candidates = [
            ('Up',    (x,     y + 1)),
            ('Down',  (x,     y - 1)),
            ('Left',  (x - 1, y    )),
            ('Right', (x + 1, y    )),
        ]
        result = []
        for action, (nx, ny) in candidates:
            if 0 <= nx < width and 0 <= ny < height and (nx, ny) not in walls:
                result.append((action, (nx, ny)))
        return result

    def bfs_search(self, start, goal, width, height, walls):
        frontier = deque()
        frontier.append((start, []))
        reached = {start}
        while frontier:
            pos, path = frontier.popleft()
            if pos == goal:
                return path
            for action, nxt in self._neighbors(pos, width, height, walls):
                if nxt not in reached:
                    reached.add(nxt)
                    frontier.append((nxt, path + [action]))
        return []

    def dfs_search(self, start, goal, width, height, walls):
        frontier = [(start, [])]
        reached = {start}
        while frontier:
            pos, path = frontier.pop()
            if pos == goal:
                return path
            for action, nxt in self._neighbors(pos, width, height, walls):
                if nxt not in reached:
                    reached.add(nxt)
                    frontier.append((nxt, path + [action]))
        return []

    def ucs_search(self, start, goal, width, height, walls):
        frontier = []
        heapq.heappush(frontier, (0, start, []))
        reached = {start: 0}
        while frontier:
            cost, pos, path = heapq.heappop(frontier)
            if pos == goal:
                return path
            for action, nxt in self._neighbors(pos, width, height, walls):
                new_cost = cost + 1
                if nxt not in reached or new_cost < reached[nxt]:
                    reached[nxt] = new_cost
                    heapq.heappush(frontier, (new_cost, nxt, path + [action]))
        return []

    def manhattan_distance(self, pos, goal):
        """Calculates the Manhattan distance between two 2D points."""
        return int(abs(pos[0] - goal[0]) + abs(pos[1] - goal[1]))

    def euclidean_distance(self, pos, goal):
        """Calculates the Euclidean distance between two 2D points."""
        return math.sqrt((pos[0] - goal[0]) ** 2 + (pos[1] - goal[1]) ** 2)

    def astar_search(self, start_pos, goal_pos, walls, grid_size, target_positions, dust_positions, bloodseeker_positions, heuristic_type="manhattan"):
        if heuristic_type == "euclidean":
            heuristic_fn = self.euclidean_distance
        else:
            heuristic_fn = self.manhattan_distance

        width, height = grid_size
        priority_queue = []
        reached_states = {start_pos: 0}

        g_start = 0
        h_start = heuristic_fn(start_pos, goal_pos)
        f_start = g_start + h_start

        heapq.heappush(
            priority_queue,
            (f_start, g_start, start_pos, [])
        )

        while priority_queue:
            f_cost, g_cost, current_pos, path_taken = heapq.heappop(
                priority_queue
            )

            if current_pos == goal_pos:
                return path_taken

            for action, next_pos in self._neighbors(
                    current_pos,
                    width,
                    height,
                    walls):

                self.kb.clear_facts()

                if next_pos in target_positions:
                    self.kb.tell_fact('TargetVisible')

                if next_pos in dust_positions:
                    self.kb.tell_fact('HasDust')

                if next_pos not in bloodseeker_positions:
                    self.kb.tell_fact('BloodseekerMissing')

                self.kb.forward_chain()

                if 'Retreat' in self.kb.facts:
                    continue

                new_g = g_cost + 1

                if next_pos not in reached_states or new_g < reached_states[next_pos]:
                    reached_states[next_pos] = new_g

                    h_new = heuristic_fn(next_pos, goal_pos)
                    f_new = new_g + h_new
                    new_path = path_taken + [action]

                    heapq.heappush(
                        priority_queue,
                        (f_new, new_g, next_pos, new_path)
                    )

        return []
    
    def _closest_food(self, start, food_list):
        if not food_list:
            return None
        return min(food_list, key=lambda f: abs(f[0] - start[0]) + abs(f[1] - start[1]))

    def sense_and_act(self, percept: dict) -> str:
        if not self.plan:
            start = percept['agent_pos']
            food_list = [tuple(f) for f in percept['all_food']]
            goal = self._closest_food(start, food_list)
            
            if goal is None:
                return None

            width, height = percept['grid_size']
            walls = set(tuple(w) for w in percept['walls'])

            if self.active_algo == 'BFS':
                self.plan = self.bfs_search(start, goal, width, height, walls)
            elif self.active_algo == 'DFS':
                self.plan = self.dfs_search(start, goal, width, height, walls)
            elif self.active_algo == 'UCS':
                self.plan = self.ucs_search(start, goal, width, height, walls)
            elif self.active_algo == 'AStar':
                target_positions = set(tuple(p) for p in percept.get('target_positions', []))
                dust_positions = set(tuple(p) for p in percept.get('dust_positions', []))
                bloodseeker_positions = set(tuple(p) for p in percept.get('bloodseeker_positions', []))
                
                self.plan = self.astar_search(
                    start_pos=start,
                    goal_pos=goal,
                    walls=walls,
                    grid_size=(width, height),
                    target_positions=target_positions,
                    dust_positions=dust_positions,
                    bloodseeker_positions=bloodseeker_positions,
                    heuristic_type='manhattan'
                )

        if not self.plan:
            return None

        return self.plan.pop(0)

MockSearchAgent1 = SearchAgent()
print("Manhattan Distance:", MockSearchAgent1.manhattan_distance((0,0), (3,4)))
print("Euclidean Distance:", MockSearchAgent1.euclidean_distance((0,0), (3,4)))