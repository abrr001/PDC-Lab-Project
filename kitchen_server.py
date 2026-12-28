"""The kitchen server.

Run with MPI:  mpiexec -n 5 python kitchen_server.py   (1 manager + 4 chefs)

Rank 0 is the manager. It does three jobs:
  1. RPC server    : receives new orders from the web page
  2. MPI manager   : gives waiting orders to free chefs
  3. Socket server : pushes the kitchen status to the web page
All other ranks are chefs (see chef.py).
"""

import json
import os
import socket
import sys
import threading
import time
from xmlrpc.server import SimpleXMLRPCServer

from mpi4py import MPI

from chef import TAG_DONE, TAG_ORDER, chef_loop
from menu import BENCHMARK_ORDERS, HOST, MAX_QUANTITY, MENU, RPC_PORT, STATUS_PORT


class Kitchen:
    """All information about orders and chefs. A lock protects it because
    the RPC, socket and MPI parts run in different threads."""

    def __init__(self, number_of_chefs):
        self.lock = threading.Lock()
        self.number_of_chefs = number_of_chefs
        self.next_id = 1
        self.orders = []                 # orders placed by customers
        self.busy = {}                   # chef rank -> order being cooked
        self.batch_start = None
        self.last_batch_time = None
        # performance test
        self.bench_queue = []            # chef counts still to be tested
        self.bench_chefs = 0             # chef count being tested now (0 = none)
        self.bench_orders = []
        self.bench_start = 0.0
        self.bench_results = []

    # ---------- RPC functions (called by the web page) ----------

    def place_order(self, customer, dish, quantity):
        customer = str(customer).strip()
        if not customer:
            return [False, "Please enter the customer name."]
        if len(customer) > 30:
            return [False, "Customer name is too long (30 letters at most)."]
        if dish not in MENU:
            return [False, "This dish is not on the menu."]
        if not isinstance(quantity, int) or not 1 <= quantity <= MAX_QUANTITY:
            return [False, f"Quantity must be from 1 to {MAX_QUANTITY}."]

        with self.lock:
            if self.bench_chefs or self.bench_queue:
                return [False, "Performance test is running. Please wait."]
            if all(o["status"] == "Ready" for o in self.orders):
                self.batch_start = time.time()   # kitchen was idle
                self.last_batch_time = None
            order = self._new_order(self.next_id, customer, dish, quantity)
            self.orders.append(order)
            self.next_id += 1
        return [True, f"Order #{order['id']} placed for {customer}."]

    def start_benchmark(self):
        with self.lock:
            if self.bench_chefs or self.bench_queue:
                return [False, "The test is already running."]
            if any(o["status"] != "Ready" for o in self.orders):
                return [False, "Wait until all current orders are ready."]
            counts = [n for n in (1, 2, 4, 8) if n <= self.number_of_chefs]
            if self.number_of_chefs not in counts:
                counts.append(self.number_of_chefs)
            self.bench_queue = counts
            self.bench_results = []
        return [True, "Performance test started."]

    def clear_orders(self):
        with self.lock:
            if self.busy or any(o["status"] != "Ready" for o in self.orders):
                return [False, "Some orders are still being prepared."]
            self.orders = []
            self.next_id = 1
            self.last_batch_time = None
        return [True, "Order list cleared."]

    # ---------- used by the manager ----------

    def _new_order(self, order_id, customer, dish, quantity):
        return {"id": order_id, "customer": customer, "dish": dish,
                "quantity": quantity, "cook_time": MENU[dish] * quantity,
                "status": "Waiting", "chef": 0}

    def next_assignments(self):
        """Match waiting orders (first come, first served) with free chefs."""
        with self.lock:
            if not self.bench_chefs and self.bench_queue:
                self.bench_chefs = self.bench_queue.pop(0)
                self.bench_orders = [
                    self._new_order(i, "Test", dish, qty)
                    for i, (dish, qty) in enumerate(BENCHMARK_ORDERS, 1)]
                self.bench_start = time.time()

            testing = self.bench_chefs > 0
            orders = self.bench_orders if testing else self.orders
            limit = self.bench_chefs if testing else self.number_of_chefs
            free = [r for r in range(1, limit + 1) if r not in self.busy]
            waiting = [o for o in orders if o["status"] == "Waiting"]

            pairs = []
            for rank, order in zip(free, waiting):
                order["status"] = "Cooking"
                order["chef"] = rank
                self.busy[rank] = order
                pairs.append((rank, dict(order)))
            return pairs

    def finish(self, rank):
        with self.lock:
            self.busy.pop(rank)["status"] = "Ready"

            if self.bench_chefs:
                if all(o["status"] == "Ready" for o in self.bench_orders):
                    seconds = time.time() - self.bench_start
                    self.bench_results.append(
                        {"chefs": self.bench_chefs, "seconds": round(seconds, 1)})
                    print(f"Test with {self.bench_chefs} chef(s): {seconds:.1f} s")
                    self.bench_chefs = 0
            elif all(o["status"] == "Ready" for o in self.orders):
                self.last_batch_time = round(time.time() - self.batch_start, 1)

    def snapshot(self):
        """The complete status, as one line of JSON."""
        with self.lock:
            chefs = []
            for rank in range(1, self.number_of_chefs + 1):
                o = self.busy.get(rank)
                text = f"#{o['id']} {o['quantity']} x {o['dish']}" if o else ""
                chefs.append({"chef": rank, "order": text})
            return json.dumps({
                "orders": self.orders,
                "chefs": chefs,
                "batch_time": self.last_batch_time,
                "testing": bool(self.bench_chefs or self.bench_queue),
                "testing_chefs": self.bench_chefs,
                "results": self.bench_results,
            }) + "\n"


# ---------- socket server: sends status to every connected client ----------

def send_status(connection, kitchen):
    last, last_sent = None, 0.0
    try:
        with connection:
            while True:
                message = kitchen.snapshot()
                # send on every change, and once a second as a heartbeat
                if message != last or time.time() - last_sent > 1:
                    connection.sendall(message.encode())
                    last, last_sent = message, time.time()
                time.sleep(0.2)
    except OSError:
        pass    # the client disconnected


def accept_clients(server_socket, kitchen):
    while True:
        connection, _ = server_socket.accept()
        threading.Thread(target=send_status, args=(connection, kitchen),
                         daemon=True).start()


# ---------- the manager (rank 0) ----------

class RPCServer(SimpleXMLRPCServer):
    # On Windows, address reuse would let two servers share one port
    allow_reuse_address = os.name != "nt"


def manager(comm):
    kitchen = Kitchen(comm.Get_size() - 1)

    status_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if os.name != "nt":
        status_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    status_socket.bind((HOST, STATUS_PORT))
    status_socket.listen()

    rpc = RPCServer((HOST, RPC_PORT), logRequests=False)
    rpc.register_function(kitchen.place_order)
    rpc.register_function(kitchen.start_benchmark)
    rpc.register_function(kitchen.clear_orders)

    threading.Thread(target=accept_clients, args=(status_socket, kitchen),
                     daemon=True).start()
    threading.Thread(target=rpc.serve_forever, daemon=True).start()
    print(f"Manager ready with {kitchen.number_of_chefs} chef(s)")

    # Only this thread uses MPI
    status = MPI.Status()
    while True:
        for rank, order in kitchen.next_assignments():
            comm.send(order, dest=rank, tag=TAG_ORDER)

        while comm.iprobe(source=MPI.ANY_SOURCE, tag=TAG_DONE, status=status):
            rank = status.Get_source()
            comm.recv(source=rank, tag=TAG_DONE)
            kitchen.finish(rank)

        time.sleep(0.05)


if __name__ == "__main__":
    comm = MPI.COMM_WORLD
    if comm.Get_size() < 2:
        sys.exit("Need at least 2 processes. Run:  python main.py")
    try:
        if comm.Get_rank() == 0:
            manager(comm)
        else:
            chef_loop(comm)
    except KeyboardInterrupt:
        pass
    except Exception as error:
        print(f"Error: {error}", flush=True)
        comm.Abort(1)
