# python3 run_flwr_1.py -c config_instances.json -i 1 -x 1

import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime
import argparse

# structure def main to call in other python file
def main(config_path, instance, suffix):
    print(f"Running Flower instance with instance: {instance} and suffix: {suffix}")

    # read json
    try:
        with open(config_path, "r") as file:
            config_data = json.load(file)
    except FileNotFoundError:
        print(f"Error: Config file {config_path} not found!")
        sys.exit(1)
    except json.JSONDecodeError:
        print(f"Error: Config file {config_path} contains invalid JSON!")
        sys.exit(1)

    # get instance info
    instance_config = config_data.get("instances", {}).get(str(instance)) 
    if not instance_config:
        print(f"Error: Instance {instance} not found in config.json!")
        sys.exit(1)

    # get server/client info
    output_dir = instance_config["output_dir"]
    instance_name = instance_config.get("instance", f"default_instance_{instance}")
    server_ip = instance_config["server"]["ip"]
    server_port = instance_config["server"]["port"]
    server_command = [instance_config["server"]["command"], *instance_config["server"]["args"]]

    clients = instance_config["clients"]
    client_commands = [
        {
            "ip": client["ip"],
            "command": [client["command"], *client["args"], f'"{server_ip}:{server_port}"']
        } for client in clients
    ]

    # Create log for experiment Flower
    current_time = datetime.now().strftime("%Y%m%d_%H%M%S")
    flower_dir = os.path.join(output_dir, f"Flower_{suffix}")
    log_exp_dir = os.path.join(flower_dir, f"Flower_instance_{instance_name}", f"Flwr_{current_time}")
    os.makedirs(log_exp_dir, exist_ok=True)

    # Run server and clients
    try:
        print(f"========== Run Server on {server_ip} ==========")
        server_log_path = os.path.join(log_exp_dir, f"Server_{server_ip}")
        with open(server_log_path, "w") as log_file:
            server_process = subprocess.Popen(
                ["oarsh", server_ip, *server_command],
                stdout=log_file, stderr=subprocess.STDOUT
            )

        client_processes = []
        for client in client_commands:
            client_ip = client["ip"]
            client_command = client["command"]
            if client_ip:
                print(f"========== Run Client on {client_ip} ==========")
                client_log_path = os.path.join(log_exp_dir, f"Client_{client_ip}")
                with open(client_log_path, "w") as log_file:
                    client_process = subprocess.Popen(
                        ["oarsh", client_ip, *client_command],
                        stdout=log_file, stderr=subprocess.STDOUT
                    )
                    client_processes.append(client_process)

        print("========== Waiting for processes to complete ==========")
        server_process.wait()
        for client_process in client_processes:
            client_process.wait()
            
    except Exception as e:
        print(f"An error occurred: {e}")
        sys.exit(1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Flower server and clients with specified config file.")
    parser.add_argument("-c", "--config", type=str, required=True)
    parser.add_argument("-i", "--instance", type=str, required=True)
    parser.add_argument("-x", "--suffix", type=str, required=True)
    args = parser.parse_args()

    main(args.config, args.instance, args.suffix)
