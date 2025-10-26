from dataclasses import dataclass
from environment.util import create_graph, get_new_route, compute_reward, get_max_neighbors, get_new_route_multi_destination
from helper.graph import get_neighbors
from gym.spaces import MultiDiscrete, Discrete
from networkx import Graph
import gym
import pandas as pd
from typing import Tuple
from copy import deepcopy


class Env(gym.Env):
    # Constructor, create graphs, set some variables for gym, house keeping stuff
    def __init__(self, save_file: str, graph: Graph = None) -> None:

        # Create our graphs, each with a unique set of edge weights
        if graph is None:
            self.graph: Graph = create_graph()
        else:
            self.graph = deepcopy(graph)

        # Declare the spaces for the Env
        self.max_neighbors = get_max_neighbors(self.graph)

        self.observation_space: MultiDiscrete = MultiDiscrete(
            [self.num_nodes(), self.num_nodes()])
        self.action_space: Discrete = Discrete(self.max_neighbors)
        self.valid_actions = [1]*self.max_neighbors

        # Counters
        self.steps: int = 0
        self.hops: list[int] = []

        # Log dir
        self.save_file: str = save_file
        self.test_file: str = save_file[:save_file.index(".csv")]+"_test.csv"
        print(self.test_file)

        # Path information
        # self.source: int = -1
        # self.target: int = -1
        # self.current_node: int = -1
        # self.path: list = []
        # self.neighbors: list[int] = []
        self.source: int = -1
        self.targets: list[int] = [-1]
        self.current_nodes: list[int] = []
        self.paths : list[list[int]] = []
        self.neighbors: list[list[int]] = []
        self.eps = 0

        self.episode_reward = 0
        self.latency_reward = 0
        self.bandwidth_reward = 0

        f = open(self.save_file, "w+")
        f.write("steps,reward,latency,bandwidth\n")
        f.close()

        f = open("training_data/step_data.csv", "w+")
        f.write("steps,reward\n")
        f.close()

        f = open(self.test_file, 'w+')
        f.write("steps,reward,latency,bandwidth\n")
        f.close()

        self.df = pd.DataFrame(
            columns=['steps', 'reward'])
        self.dict_list = []
        # self.writer = SummaryWriter()

    # Preform the action and compute reward
    def step(self, actions: list[int], train_mode=True):
        rewards = []
        try:
            next_nodes = [self.neighbors[i][actions[i]] for i in range(len(self.neighbors))]
        except:
            # print("error")
            self.neighbors = [self.graph.neighbors(current_node) + [current_node] for current_node in self.current_nodes]
            for i in range(len(self.valid_actions)):
                if i < len(self.neighbors):
                    self.valid_actions[i] = 1
                else:
                    self.valid_actions[i] = 0
            return [self.current_nodes, self.targets], -1, False, {'valid_actions': self.valid_actions}
        
        self.paths = [self.paths[i] + [next_nodes[i]] for i in range(len(next_nodes))]
        self.current_nodes = next_nodes
        self.steps += 1
        _rwds = self._get_reward()
        rewards = [[rwd[0][0], rwd[0][1], rwd[0][2]] for rwd in _rwds]
        dones = [rwd[1] for rwd in _rwds]
        aggregated_reward = sum([reward[0] for reward in rewards]) / len(rewards)
        self.episode_reward += round(aggregated_reward, ndigits=3)
        aggregated_latency = sum([reward[1] for reward in rewards]) / len(rewards)
        aggregated_bandwidth = sum([reward[2] for reward in rewards]) / len(rewards)
        done = all(dones)
        self.record_data([aggregated_reward, aggregated_latency, aggregated_bandwidth], done, train_mode)

        self.neighbors = [list(self.graph.neighbors(node)) + [node] for node in self.current_nodes]
        self.update_valid_actions()

        return [self.current_nodes, self.targets], aggregated_reward, dones, {'valid_actions': self.valid_actions}

    def update_valid_actions(self):
        for i in range(len(self.valid_actions)):
            if i < len(self.neighbors[0]):
                self.valid_actions[i] = 1
            else:
                self.valid_actions[i] = 0

    def record_data(self, rewards, done, train_mode):
        if done:
            self.eps += 1
            f_name = self.save_file if train_mode else self.test_file

            with open(f_name, 'a') as fd:
                fd.write(str(self.steps))
                fd.write(',' + str(round(self.episode_reward, ndigits=3)))
                fd.write(',' + str(round(rewards[1], ndigits=3)))
                fd.write(',' + str(round(rewards[2], ndigits=8)))
                fd.write('\n')
                fd.close()

    # Called when an environment is finished, creates a new "environment"
    def reset(self) -> Tuple[int, int]:
        return self._reset()

    # Reset counters to zero, get an observation store it and return it
    def _reset(self) -> Tuple[int, list[int], dict]:
        self.source, self.targets = get_new_route_multi_destination(self.graph)
        self.current_nodes = [self.source] * len(self.targets)
        self.paths = [[self.source] for _ in self.targets]
        self.hops = [0] * len(self.targets)
        self.episode_reward = 0
        self.neighbors = [list(self.graph.neighbors(node)) + [node] for node in self.current_nodes]
        for i in range(len(self.valid_actions)):
            if i < len(self.neighbors[0]):
                self.valid_actions[i] = 1
            else:
                self.valid_actions[i] = 0

        return [self.source] * len(self.targets), self.targets, {'valid_actions': self.valid_actions}

    # not used / doesn't make sense to use given the problem
    def _render(self, mode: str = 'human', close: bool = False) -> None:
        pass

    # compute the reward
    def _get_reward(self) -> Tuple[list, bool]:
        return [compute_reward(self.graph, target, tuple(path)) for target, path in zip(self.targets, self.paths)]

    def num_nodes(self) -> int:
        return len(self.graph.nodes)
