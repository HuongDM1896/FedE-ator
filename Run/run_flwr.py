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

# Define the log-checking function
def check_flower_logs(client_logs, server_log, output_file):
    """
    Check Flower client and server logs for success indicators.

    Args:
        client_logs (list of str): Paths to the client log files.
        server_log (str): Path to the server log file.
        output_file (str): Path to the output log file to write the result.
    """
    client_success_keywords = ["Sent reply", "Received", "Disconnect and shut down"]
    server_success_keywords = ["[SUMMARY]", "Run finished", "History (metrics, distributed, evaluate)"]

    # Helper function to check if all keywords are in the log content
    def check_keywords_in_log(log_path, keywords):
        if not os.path.exists(log_path):
            return False, f"Log file not found: {log_path}"
        try:
            with open(log_path, "r") as file:
                lines = file.readlines()[-10:]  # Read the last 10 lines for efficiency
                log_content = "".join(lines)
                return all(keyword in log_content for keyword in keywords), log_content
        except Exception as e:
            return False, f"Error reading log file {log_path}: {e}"

    # Check client logs
    client_results = []
    for log_path in client_logs:
        success, log_content = check_keywords_in_log(log_path, client_success_keywords)
        client_results.append(success)
        if not success:
            print(f"Client log check failed: {log_path}\nLog Content:\n{log_content}")

    # Check server log
    server_success, server_log_content = check_keywords_in_log(server_log, server_success_keywords)
    if not server_success:
        print(f"Server log check failed: {server_log}\nLog Content:\n{server_log_content}")

    # Determine final success status
    if all(client_results) and server_success:
        result = "Success all"
    else:
        result = "Failure"

    # Write the result to the output file
    with open(output_file, "w") as out_file:
        out_file.write(f"Result: {result}\n")
        if server_success:
            out_file.write(f"Server log content:\n{server_log_content}\n")
        else:
            out_file.write("Server log check failed.\n")
        for idx, (success, log_path) in enumerate(zip(client_results, client_logs)):
            if success:
                out_file.write(f"Client {idx + 1} ({log_path}) log check passed.\n")
            else:
                out_file.write(f"Client {idx + 1} ({log_path}) log check failed.\n")

    print(f"Check completed. Result: {result}. Details written to {output_file}")
    return result

# Function to run kill.py on failure
def run_kill_script():
    """
    Run the kill.py script if the experiment fails.
    """
    kill_script_path = os.path.join(current_dir, "kill.py")
    if not os.path.exists(kill_script_path):
        print("kill.py script not found.")
        return
    try:
        print("Executing kill.py due to failure...")
        subprocess.run(["python3", kill_script_path], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error executing kill.py: {e}")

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

    print("========== Checking Logs ==========")
    output_file = os.path.join(log_exp_dir, "flower_log_summary.txt")
    result = check_flower_logs(client_log_paths, server_log_path, output_file)

    if result == "Failure":
        run_kill_script()

    print("========== Experiment Finished ==========")

except Exception as e:
    print(f"An error occurred: {e}")
    sys.exit(1)
