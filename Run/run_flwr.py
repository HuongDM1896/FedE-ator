#python3 run_flwr.py -c config_instance1.json -x test

import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime
import argparse

# Determine script directory
current_dir = Path(__file__).resolve().parent
parent_dir = current_dir.parent

# Set up argument parser
parser = argparse.ArgumentParser(description="Run Flower server and clients with specified config file.")
parser.add_argument(
    "-c", "--config", type=str, required=True,
    help="Path to the config file (e.g., config_instance1.json)"
)
parser.add_argument(
    "-x", "--suffix", type=str, required=True,
    help="Suffix for the experiment log directory (e.g., experiment name or timestamp)"
)
args = parser.parse_args()

# Dynamically set the path to the config.json file
config_path = os.path.join(current_dir, args.config)

# Read the configuration
try:
    with open(config_path, "r") as file:
        config = json.load(file)
except FileNotFoundError:
    print(f"Error: Config file {config_path} not found!")
    sys.exit(1)
except json.JSONDecodeError:
    print(f"Error: Config file {config_path} contains invalid JSON!")
    sys.exit(1)

# Get the relevant details from config.json
output_dir = config["output_dir"]
instance_name = config.get("instance", "default_instance")
server_ip = config["server"]["ip"]
server_port = config["server"]["port"]  # Ensure server port is defined in config
server_command = [config["server"]["command"], *config["server"]["args"]]

# Gather client details (IP and commands)
clients = config["clients"]
client_commands = [
    {
        "ip": client["ip"],
        "command": [client["command"], *client["args"], f'"{server_ip}:{server_port}"']
    } for client in clients
]

# Parse the experiment suffix from arguments
experiment_suffix = args.suffix

# Set up log directory for the experiment
current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
flower_dir = os.path.join(output_dir, f"Flower_{experiment_suffix}")
log_exp_dir = os.path.join(flower_dir, f"Flower_instance_{instance_name}", f"Flwr_{current_time}")
os.makedirs(log_exp_dir, exist_ok=True)

# Run the server and clients
try:
    # Start server process and store it
    print(f"========== Run Server on {server_ip} ==========")
    server_log_path = os.path.join(log_exp_dir, f"Server_{server_ip}")
    with open(server_log_path, "w") as log_file:
        server_process = subprocess.Popen(
            ["oarsh", server_ip, *server_command],
            stdout=log_file, stderr=subprocess.STDOUT
        )

    # Start client processes and store them in a list
    client_processes = []
    client_log_paths = []
    for client in client_commands:
        client_ip = client["ip"]
        client_command = client["command"]
        if client_ip:
            print(f"========== Run Client on {client_ip} ==========")
            client_log_path = os.path.join(log_exp_dir, f"Client_{client_ip}")
            client_log_paths.append(client_log_path)
            with open(client_log_path, "w") as log_file:
                client_process = subprocess.Popen(
                    ["oarsh", client_ip, *client_command],
                    stdout=log_file, stderr=subprocess.STDOUT
                )
                client_processes.append(client_process)

    # Wait for all processes to complete
    print("========== Waiting for processes to complete ==========")
    server_process.wait()
    for client_process in client_processes:
        client_process.wait()

except Exception as e:
    print(f"An error occurred: {e}")
    sys.exit(1)

