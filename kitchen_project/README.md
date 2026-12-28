# Distributed Restaurant Kitchen Simulator

Abu Bakar Rizwan (B23F0001CS060) - PDC Lab Project

## 1. Setup on Windows (do this once, needs internet)

1. Install **Python 3.10 or newer** from python.org. Tick **Add Python to PATH**.
2. Install **Microsoft MPI**: search "Microsoft MPI download", open the Microsoft
   page, and run **msmpisetup.exe**.
3. Unzip the project. Open the `kitchen_project` folder, click the address bar,
   type `cmd` and press Enter.
4. Run:

       python -m pip install -r requirements.txt

Linux: `sudo apt install openmpi-bin libopenmpi-dev`, then the same pip command.

## 2. Run

    python main.py

The browser opens at http://localhost:8501. Press **Ctrl+C** in the terminal to stop.
If Windows Firewall asks, click Allow. Another number of chefs: `python main.py --chefs 2`

## 3. Demo script (about 3 minutes)

Use the **Live demo** tab for the presentation.

1. Run `python main.py`. Show the manager and chef process messages in the terminal.
2. Enter a customer name and place one order. Point to the chef card that receives it.
3. Click **Add 6 sample orders**. Show the status change: Waiting -> Cooking -> Ready.
4. Explain that only the number of available chef processes can cook at one time.
5. Click **Run performance test**. The same eight orders are repeated with 1, 2, 4 and 8 chefs.
6. Explain the table and chart. More chefs reduce total time; efficiency is not always equal to speedup.
7. Open **How to explain** for the system flow and short presentation scripts.

## 4. How it works

    Browser -> Streamlit (app.py) --XML-RPC, port 8765--> Manager (rank 0)
    Streamlit <--TCP socket, port 8766-- Manager
    Manager <--MPI send / recv--> Chefs (ranks 1 to 4)

| File | Job |
|---|---|
| main.py | Starts the MPI processes and the web page |
| kitchen_server.py | Manager: RPC server, socket server, gives out orders |
| chef.py | Chef process: receives an order, cooks (delay), reports back |
| app.py | Web interface |
| menu.py | Dishes, cooking times, ports |

## 5. Questions you may be asked

**Where is MPI used?** `comm.send` in kitchen_server.py sends an order to a chef.
`comm.recv` in chef.py receives it, and the chef sends back a "done" message.

**What are rank and size?** Rank is a process's number. Size is the total number of
processes: 5 here (1 manager and 4 chefs).

**Is this MPI scatter?** No. It is the master-worker model with point-to-point
messages. A free chef gets the next waiting order, so no chef sits idle.

**Why iprobe?** It checks whether a message has arrived without blocking, so the
manager can keep handing out orders while chefs are cooking.

**Where is RPC used?** The web app calls `place_order`, `start_benchmark` and
`clear_orders` as if they were local functions, but they run in the server.

**Where are sockets used?** The server pushes the kitchen status as one JSON line
over TCP. app.py reads it in a background thread.

**Why threads and a lock?** RPC, socket and MPI work happen at the same time and
share the order list. The lock stops two threads changing it together.

**What is speedup?** Time with 1 chef / time with N chefs. In a test run:
31.6 s, 16.8 s and 9.3 s for 1, 2 and 4 chefs, so speedup was 3.4 with 4 chefs.

**Why not exactly 4?** Dishes take different times, so some chefs finish early and
wait, and messages add a little overhead.

**Is it on several computers?** No. It runs as separate processes on one computer
that communicate only by messages (MPI, RPC, sockets).

**Is the cooking real work?** No. It is a time delay that simulates work.

## 6. If something goes wrong

| Message | Fix |
|---|---|
| mpiexec not found | Install msmpisetup.exe, then open a new terminal |
| DLL load failed / cannot load MPI library | MS-MPI is missing: install it |
| No module named ... | Run the pip command again |
| Port already in use | Close the old terminal window, or restart the computer |
| python is not recognized | Reinstall Python with "Add to PATH", or use `py` |
