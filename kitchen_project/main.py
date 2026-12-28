"""Starts the whole project.

    python main.py             (4 chefs)
    python main.py --chefs 2   (2 chefs)
"""

import argparse
import os
import shutil
import socket
import subprocess
import sys
import time
import webbrowser

from menu import HOST, RPC_PORT, STATUS_PORT

WEB_PORT = 8501


def port_open(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, port)) == 0


def find_mpiexec():
    path = shutil.which("mpiexec")
    if path:
        return path
    # default MS-MPI location on Windows
    default = r"C:\Program Files\Microsoft MPI\Bin\mpiexec.exe"
    return default if os.path.exists(default) else None


def wait_for(port, process, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if process.poll() is not None:
            return False
        if port_open(port):
            return True
        time.sleep(0.3)
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--chefs", type=int, default=4, help="1 to 8")
    args = parser.parse_args()
    if not 1 <= args.chefs <= 8:
        sys.exit("Number of chefs must be from 1 to 8.")

    try:
        import mpi4py, streamlit  # noqa: F401
    except ImportError as error:
        sys.exit(f"{error}\nInstall packages: python -m pip install -r requirements.txt")

    mpiexec = find_mpiexec()
    if not mpiexec:
        sys.exit("mpiexec not found. Install MS-MPI (see README.md), "
                 "then open a NEW terminal.")

    for port in (RPC_PORT, STATUS_PORT, WEB_PORT):
        if port_open(port):
            sys.exit(f"Port {port} is already in use. Close the old project window first.")

    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    command = [mpiexec]
    version = subprocess.run([mpiexec, "--version"], capture_output=True, text=True)
    if "Open MPI" in version.stdout + version.stderr or "OpenRTE" in version.stdout:
        command.append("--oversubscribe")   # allow more processes than cores
    command += ["-n", str(args.chefs + 1), sys.executable, "-u", "kitchen_server.py"]

    processes = []
    try:
        print(f"Starting kitchen: 1 manager + {args.chefs} chef(s)")
        kitchen = subprocess.Popen(command)
        processes.append(kitchen)
        if not wait_for(RPC_PORT, kitchen, 40):
            sys.exit("The kitchen server did not start. Read the error above.")

        web = subprocess.Popen([
            sys.executable, "-m", "streamlit", "run", "app.py",
            "--server.port", str(WEB_PORT), "--server.address", HOST,
            "--server.headless", "true", "--browser.gatherUsageStats", "false"])
        processes.append(web)
        if not wait_for(WEB_PORT, web, 60):
            sys.exit("The web page did not start. Read the error above.")

        url = f"http://localhost:{WEB_PORT}"
        print(f"\nOpen {url}   (press Ctrl+C here to stop)\n")
        webbrowser.open(url)

        while all(p.poll() is None for p in processes):
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        for p in processes:
            if p.poll() is None:
                p.terminate()
        for p in processes:
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()


if __name__ == "__main__":
    main()
