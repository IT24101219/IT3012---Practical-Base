import random
from collections import deque
import heapq


class GreedyGridAgent:

    def __init__(self):
        self.actions_pool = ['Up', 'Down', 'Left', 'Right']

    def sense_and_act(self, percept: dict) -> str:
        return random.choice(self.actions_pool)


class SearchAgent:

    def __init__(self, active_algo='BFS'):
        self.plan = []
        self.active_algo = active_algo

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

        if not self.plan:
            return None

        return self.plan.pop(0)