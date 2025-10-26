import random
import time
import threading
from queue import Queue
from collections import deque

# Constants
MAX_QUEUE_SIZE = 5  # Max number of packets a node can hold in the queue
PROPAGATION_DELAY = 0.1  # seconds per unit distance
PACKET_SIZE = 1000  # bytes
TRANSMISSION_SPEED = 1000000  # bytes per second (1 Mbps)
PACKET_LOSS_RATE = 0.1  # 10% packet loss rate

class Packet:
    def __init__(self, packet_id, source, destination):
        self.packet_id = packet_id
        self.source = source
        self.destination = destination
        self.timestamp = time.time()

class Node:
    def __init__(self, node_id, processing_delay=0.05):
        self.node_id = node_id
        self.processing_delay = processing_delay
        self.queue = Queue(maxsize=MAX_QUEUE_SIZE)

    def receive_packet(self, packet):
        """Simulate packet arrival and processing at the node."""
        if self.queue.full():
            print(f"Node {self.node_id}: Queue full, packet {packet.packet_id} dropped")
            return False
        else:
            self.queue.put(packet)
            print(f"Node {self.node_id}: Received packet {packet.packet_id}")
            return True

    def process_packet(self):
        """Simulate packet processing and forwarding after delay."""
        if not self.queue.empty():
            packet = self.queue.get()
            print(f"Node {self.node_id}: Processing packet {packet.packet_id}")
            time.sleep(self.processing_delay)
            return packet
        return None

    def send_packet(self, packet, next_node):
        """Simulate packet transmission to next node."""
        transmission_delay = len(str(packet.packet_id)) * 8 / TRANSMISSION_SPEED
        print(f"Node {self.node_id}: Sending packet {packet.packet_id} to Node {next_node.node_id}")
        time.sleep(transmission_delay + PROPAGATION_DELAY)
        if random.random() < PACKET_LOSS_RATE:
            print(f"Node {self.node_id}: Packet {packet.packet_id} lost during transmission")
            return False  # Simulating packet loss
        next_node.receive_packet(packet)
        return True

class Sender:
    def __init__(self, sender_id, destination_node, network):
        self.sender_id = sender_id
        self.destination_node = destination_node
        self.network = network
        self.packet_id = 0

    def send_packet(self):
        """Simulate packet creation and sending."""
        packet = Packet(self.packet_id, self.sender_id, self.destination_node.node_id)
        print(f"Sender {self.sender_id}: Sending packet {packet.packet_id}")
        while not self.network.send_packet(packet):
            print(f"Sender {self.sender_id}: Retransmitting packet {packet.packet_id}")
        self.packet_id += 1

class Receiver:
    def __init__(self, receiver_id):
        self.receiver_id = receiver_id

    def receive_packet(self, packet):
        """Simulate receiving a packet."""
        print(f"Receiver {self.receiver_id}: Received packet {packet.packet_id}")

class NetworkSimulator:
    def __init__(self, nodes, senders, receivers):
        self.nodes = nodes
        self.senders = senders
        self.receivers = receivers

        for sender in senders:
            sender.network = self

        for receiver in receivers:
            receiver.network = self

        self.lock = threading.Lock()

    def send_packet(self, packet):
        """Route the packet through the network. This is a simple routing example."""
        # Here we assume a simple 2-node network (from sender to receiver)
        for node in self.nodes:
            if not node.process_packet():
                continue
            next_node = self.nodes[(self.nodes.index(node) + 1) % len(self.nodes)]
            if not node.send_packet(packet, next_node):
                return False
        return True

    def start_simulation(self, num_packets=10):
        """Start the simulation for all senders and receivers."""
        threads = []

        # Start senders in separate threads
        for sender in self.senders:
            t = threading.Thread(target=sender.send_packet)
            threads.append(t)
            t.start()

        # Wait for all threads to finish
        for t in threads:
            t.join()

# Create network nodes (routers)
node1 = Node(node_id=1)
node2 = Node(node_id=2)

# Create senders and receivers
sender1 = Sender(sender_id=1, destination_node=node2, network=None)
sender2 = Sender(sender_id=2, destination_node=node2, network=None)
receiver1 = Receiver(receiver_id=1)

# Setup the network simulator
network = NetworkSimulator(
    nodes=[node1, node2],
    senders=[sender1, sender2],
    receivers=[receiver1]
)

# Start the simulation
network.start_simulation(num_packets=5)
