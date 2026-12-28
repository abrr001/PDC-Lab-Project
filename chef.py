"""A chef: an MPI process (rank 1 and above) that cooks one order at a time."""

import time

from mpi4py import MPI

TAG_ORDER = 1   # manager -> chef: cook this
TAG_DONE = 2    # chef -> manager: finished


def chef_loop(comm):
    rank = comm.Get_rank()
    print(f"Chef {rank} is ready")

    while True:
        # Wait without keeping the CPU busy
        while not comm.iprobe(source=0, tag=TAG_ORDER):
            time.sleep(0.05)

        order = comm.recv(source=0, tag=TAG_ORDER)
        print(f"Chef {rank} cooking order #{order['id']}: "
              f"{order['quantity']} x {order['dish']}")
        time.sleep(order["cook_time"])      # cooking is simulated by a delay
        comm.send(order["id"], dest=0, tag=TAG_DONE)
