import sys

import flwr as fl
import torch
import logging

from FedAvg.Client import FedAvgClient
from FedAvg.Models import FedAvgModel
from FedAvg.FederatedData import load_client_dataset
from FedAvg.utils.tools import set_seed

from config.hyperparameters import SEED, BATCH_SIZE
from config.hyperparameters import DATASET_NAME
from config.config import SERVER_CONFIG, DATASET_DIR, LOGGING_DIR

from pathlib import Path

# Fix randomness
set_seed(SEED)

cid = int(sys.argv[1])
server_ip = sys.argv[2]
logging.info(f"Starting client {cid}")

# Get data and model
training_loader, validation_loader = load_client_dataset(cid=cid,
                                                         dataset_name=DATASET_NAME,
                                                         directory=str(Path(__file__).parent / DATASET_DIR),
                                                         batch_size=BATCH_SIZE)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

model = FedAvgModel()

# Create client instance
client = FedAvgClient(client_id=cid,
                      device=device,
                      model=model,
                      train_loader=training_loader,
                      val_loader=validation_loader,
                      log_dir=LOGGING_DIR)

# Start the client
logging.info(f"Client {cid} connecting to {server_ip}")

try:
    fl.client.start_client(server_address=server_ip, client=client)
except Exception as e:
    logging.error(f"Client {cid} failed to connect: {e}")
