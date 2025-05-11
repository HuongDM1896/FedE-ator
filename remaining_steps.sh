# Step 5: Prepare run environment
cd Run || { echo "Directory 'Run' not found"; exit 1; }
uniq $OAR_NODEFILE > nodelist || { echo "Failed to create nodelist"; exit 1; }

# Step 6: Run simulation scripts
echo "Running simulation..."
python3 collect_ip.py -n nodelist -c config_instances.json || { echo "Failed to collect IPs"; exit 1; }
python3 measure_instance.py -x debug_test -c config_instances.json -i 1 -r 1 || { echo "Measurement script failed"; exit 1; }

echo "Simulation completed successfully!"
