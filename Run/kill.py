import os
import subprocess
import json
from pathlib import Path

# Determine script directory
current_dir = Path(__file__).resolve().parent
parent_dir = current_dir.parent

# Path to the config.json file
config_path = os.path.join(current_dir, "config.json")

# Read the configuration
with open(config_path, "r") as file:
    config = json.load(file)

# Get server and client details
server_ip = config["server"]["ip"]
server_args = " ".join(config["server"]["args"])
server_keyword = "server.py"

client_details = [
    {"ip": client["ip"], "keyword": f"{client['command']} {' '.join(client['args'])}"}
    for client in config["clients"]
]

def check_and_kill_process(host, keyword):
    """
    Check for processes matching the keyword on the host and kill them.
    """
    try:
        print(f"========== Checking processes on {host} ==========")
        
        # Command to grep processes
        grep_command = f"oarsh {host} pgrep -fa '{keyword}'"
        
        # Get process details
        result = subprocess.run(grep_command, shell=True, text=True, capture_output=True)
        
        if result.returncode == 0 and result.stdout.strip():
            # Extract process details (PID and process name)
            process_lines = result.stdout.strip().split("\n")
            for line in process_lines:
                pid, process_name = line.split(" ", 1)
                print(f"Found process on {host}: PID={pid}, Process={process_name}")
                
                # Kill the process
                kill_command = f"oarsh {host} kill -9 {pid}"
                subprocess.run(kill_command, shell=True)
                print(f"Killed process {pid} on {host}")
        else:
            print(f"No matching processes found on {host}.")
    except Exception as e:
        print(f"An error occurred on {host}: {e}")

# Check and kill processes on the server
check_and_kill_process(server_ip, server_keyword)

# Check and kill processes on each client
for client in client_details:
    client_ip = client["ip"]
    client_keyword = "client"
    if client_ip:
        check_and_kill_process(client_ip, client_keyword)

print("========== Process Management Completed ==========")
