from FedAvg.FederatedData import generate_distributed_data
from config.config import DATASET_DIR
from config.hyperparameters import DATASET_NAME, NUM_CLIENTS, ALPHA_DIRICHLET

generate_distributed_data(dataset_name=DATASET_NAME,
                          num_clients=NUM_CLIENTS,
                          alpha=ALPHA_DIRICHLET,
                          save_dir=DATASET_DIR)