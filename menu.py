"""Dishes, cooking times (seconds per plate) and shared settings."""

MENU = {
    "Burger": 4,
    "Pizza": 6,
    "Biryani": 5,
    "Fries": 2,
    "Sandwich": 3,
    "Pasta": 4,
}

MAX_QUANTITY = 5

HOST = "127.0.0.1"    # everything runs on this computer
RPC_PORT = 8765       # web page -> server (XML-RPC)
STATUS_PORT = 8766    # server -> web page (TCP socket)

# The same orders are cooked with 1, 2, 4 ... chefs in the performance test
BENCHMARK_ORDERS = [
    ("Pizza", 1), ("Burger", 1), ("Biryani", 1), ("Pasta", 1),
    ("Sandwich", 1), ("Fries", 1), ("Burger", 1), ("Fries", 1),
]
