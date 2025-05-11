import json
from FedAvg.config.config import *
from FedAvg.config.hyperparameters import *

def generate_federated_config():
    num_clients = NUM_CLIENTS
    server_port = SERVER_CONFIG["port"]

    config_structure = {
        "instances": {
            "1": {
                "instance": "FedAvg",
		"output_dir": "./meter_logs",
                "dvfs_cpu": {
                    "dummy": False,
                    "baseline": False,
                    "frequencies": None
                },
                "server": {
                    "command": "python3",
                    "args": ["./FedAvg/run_server.py"],
                    "modules": [],
                    "ip": "",
                    "port": server_port
                },
                "clients": []
            }
        }
    }

    for i in range(num_clients):
        client_entry = {
            "name": f"client{i}",
            "command": "python3",
            "args": ["./FedAvg/run_client.py", str(i)],
            "ip": ""  # IP can be assigned dynamically if needed
        }
        config_structure["instances"]["1"]["clients"].append(client_entry)

    return config_structure

# Generate the configuration
federated_config = generate_federated_config()

# Save to a JSON file
with open("Run/config_instances.json", "w") as json_file:
    json.dump(federated_config, json_file, indent=4)

print("Configuration file generated")

