LOGGING_DIR = "/home/adabaja/DELIGHT/eflwr/FedAvg/logs"
RESULTS_DIR = "/home/adabaja/DELIGHT/eflwr/FedAvg/results"
HISTORY_FILE = "/home/adabaja/DELIGHT/eflwr/FedAvg/history.json"
DATASET_DIR = "/home/adabaja/DELIGHT/eflwr/FedAvg/datasets"

# Server Configuration
SERVER_CONFIG = {
    "cpus": "4.0",
    "memory": "8g",
    "gpu": False,
    "port": 8080,
    "num_rounds": 5
}

# Define hardware resources for each client dynamically
DEVICES_HARDWARE = {
    1: {"cpus": "2.0", "memory": "4g", "gpu": 0},
    2: {"cpus": "1.5", "memory": "3g", "gpu": 1},
    3: {"cpus": "1.0", "memory": "2g", "gpu": None},  # No GPU
    4: {"cpus": "2.5", "memory": "5g", "gpu": 2},
}
