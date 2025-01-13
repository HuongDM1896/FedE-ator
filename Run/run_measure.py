#python3 run_measure.py -x experiment1

import os
import glob
import subprocess
import argparse

def main():
    # Set up argument parser
    parser = argparse.ArgumentParser(description="Run measure.py for all configuration files.")
    parser.add_argument(
        "-x", "--suffix", type=str, required=True,
        help="Experiment suffix to pass to measure.py (e.g., experiment1)"
    )
    parser.add_argument(
        "-r", "--repeat", type=int, default=1, required=True,
        help="Number of repeatation (e.g., 2, the exp will be repeated in 2 times)"
    )
    args = parser.parse_args()

    # Find all configuration files matching the pattern
    config_files = glob.glob("config_instance*.json")
    
    if not config_files:
        print("No configuration files found matching 'config_instance*.json'.")
        return

    # Iterate over each config file and run measure.py
    for config_file in config_files:
        print(f"Running measure.py with config: {config_file}")
        try:
            subprocess.run(
                ["python3", "measure.py", "-c", config_file, "-x", args.suffix, "-r", str(args.repeat)],
                check=True
            )
        except subprocess.CalledProcessError as e:
            print(f"Error: measure.py failed for config {config_file}.")
            print(f"Details: {e}")
        except Exception as e:
            print(f"Unexpected error occurred: {e}")

if __name__ == "__main__":
    main()
