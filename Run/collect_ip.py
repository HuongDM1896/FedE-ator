import subprocess
import json
import os
import glob

# File paths
node_file = "nodelist"  # Replace with the actual path to your node file

# Read the hostnames from the node file
with open(node_file, "r") as file:
    hostnames = [line.strip() for line in file.readlines()]

# Function to get IP address using 'host' command
def get_ip_from_host(hostname):
    try:
        # Run the host command and capture output
        result = subprocess.run(["host", hostname], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        # Parse the output to extract IP
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                if "has address" in line:
                    return line.split()[-1]  # Return the last word (IP address)
        else:
            print(f"Error resolving {hostname}: {result.stderr}")
    except Exception as e:
        print(f"Exception while resolving {hostname}: {e}")
    return None

# Get IP addresses for all hostnames
ip_addresses = [get_ip_from_host(hostname) for hostname in hostnames]

# Find all config_instance<number>.json files in the current directory
config_files = glob.glob("config_instance*.json")

# Loop through each config file and update it
for config_file in config_files:
    try:
        print(f"Processing {config_file}...")

        # Read the existing config JSON
        with open(config_file, "r") as file:
            config = json.load(file)

        # Assign IPs to roles in the JSON (server first, then clients)
        if ip_addresses:
            config["server"]["ip"] = ip_addresses[0] if len(ip_addresses) > 0 else ""
            for i, client in enumerate(config["clients"]):
                client["ip"] = ip_addresses[i + 1] if i + 1 < len(ip_addresses) else ""

        # Write updated JSON back to the file
        with open(config_file, "w") as file:
            json.dump(config, file, indent=4)

        print(f"Updated {config_file} successfully.")

    except Exception as e:
        print(f"Error processing {config_file}: {e}")

print("All config files processed.")
