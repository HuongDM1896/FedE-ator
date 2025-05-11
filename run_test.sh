#!/bin/bash

# Step 1: Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt || { echo "Failed to install requirements"; exit 1; }

# Step 2: Generate datasets
echo "Generating datasets..."
cd FedAvg || { echo "Directory 'FedAvg' not found"; exit 1; }
python3 generate_datasets.py || { echo "Dataset generation failed"; exit 1; }
cd ..

# Step 3: Generate config for MIA
echo "Generating MIA configuration..."
python3 generate_config_for_mia.py || { echo "MIA config generation failed"; exit 1; }

# Step 4: Submit job to OAR
echo "Submitting job to OAR..."
oarsub -I -l host=6,walltime=2 || { echo "OAR job submission failed"; exit 1; }
