#python3 measure.py -c config_instance1.json -x test -r repeat

from pathlib import Path
import os
import argparse
import json
import time
import expetator.experiment as experiment
#from expetator.monitors import Mojitos, kwollect
from expetator.monitors import Mojitos
from expetator.leverages import Dvfs

# Determine script directory
current_dir = Path(__file__).resolve().parent
parent_dir = current_dir.parent

# Set up argument parser
parser = argparse.ArgumentParser(description="Run a benchmark experiment using a specified config file.")
parser.add_argument(
    "-x", "--suffix", type=str, required=True,
    help="Suffix for the log directory (e.g., experiment name or timestamp)"
)
parser.add_argument(
    "-c", "--config", type=str, required=True,
    help="Path to the config file (e.g., config_instance1.json or a glob pattern like config_instance*.json)"
)
parser.add_argument(
    "-r", "--repeat", type=int, default=1, required=True,
    help="Number of repeatation (e.g., 2, the exp will be repeated in 2 times)"
)

# Parse arguments
args = parser.parse_args()

# Dynamically set the path to the config.json file
config_path = os.path.join(current_dir, args.config)

# Read the output directory from config.json
try:
    with open(config_path, "r") as file:
        config = json.load(file)
except FileNotFoundError:
    print(f"Error: Config file {config_path} not found!")
    exit(1)
except json.JSONDecodeError:
    print(f"Error: Config file {config_path} contains invalid JSON!")
    exit(1)

# Base log directory and instance name from config.json
log_dir = config["output_dir"]
instance_name = config.get("instance", "default_instance")

# Extract DVFS configuration from the config file
dvfs_config = config.get("dvfs", {})
dvfs_dummy = dvfs_config.get("dummy", False)
dvfs_baseline = dvfs_config.get("baseline", False)
dvfs_frequencies = dvfs_config.get("frequencies", None)

# Set the Flower log directory with the suffix and ensure it exists
flower_log_dir = os.path.join(log_dir, f"Flower_{args.suffix}", f"Flower_instance_{instance_name}", "Expetator")
os.makedirs(flower_log_dir, exist_ok=True)

# Path to the script that will be executed
script_dir = os.path.join(current_dir, 'run_flwr.py')

# SCP the config file to the destination

scp_command = f"scp {config_path} {flower_log_dir}"
print(f"Executing SCP command: {scp_command}")
os.system(scp_command)

class DemoBench:
    def __init__(self, params=[args.suffix]):
        self.names = {"flower"}
        self.params = params
  
    def build(self, executor):
        params = {"flower": self.params}
        return params
        
    def run(self, bench, param, executor):
        before = time.time()
        # Run the Flower script with the provided suffix argument
        executor.local(f"python3 {script_dir} -c {args.config} -x {args.suffix}")
        return time.time() - before, "flower"
  
if __name__ == "__main__":
# Ensure DVFS settings are retrieved from the config file
    dvfs = Dvfs(dummy=dvfs_dummy, baseline=dvfs_baseline, frequencies=dvfs_frequencies)
    experiment.run_experiment(
        flower_log_dir, 
        [DemoBench()],
        leverages=[dvfs],
        monitors=[
            Mojitos(sensor_set={'user', 'rxp', 'dram0'})
           # kwollect.Power(metric=kwollect.get_g5k_target_metric())
        ],
        times=args.repeat
    )

