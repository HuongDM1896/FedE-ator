# python3 partition_dataset.py <dataset> <num_clients>
# Example: python3 partition_dataset.py cifar10 2

import numpy as np
import os, sys

def partition_dataset(dataset_name, num_clients, data_dir="./dataset", output_dir="./partitions"):
    os.makedirs(output_dir, exist_ok=True)

    # Load dataset
    x_train = np.load(os.path.join(data_dir, f"{dataset_name}_x_train.npy"))
    y_train = np.load(os.path.join(data_dir, f"{dataset_name}_y_train.npy"))

    # Shuffle deterministically (FedScale default uses fixed seed)
    np.random.seed(42)
    idx = np.arange(len(x_train))
    np.random.shuffle(idx)
    x_train, y_train = x_train[idx], y_train[idx]

    total_samples = x_train.shape[0]
    samples_per_client = total_samples // num_clients

    for cid in range(num_clients):
        start = cid * samples_per_client
        end = (cid + 1) * samples_per_client if cid < num_clients - 1 else total_samples
        x_part = x_train[start:end]
        y_part = y_train[start:end]

        # Save each client’s local data
        client_dir = os.path.join(output_dir, f"{dataset_name}_client_{cid}")
        os.makedirs(client_dir, exist_ok=True)

        np.save(os.path.join(client_dir, "x_train.npy"), x_part)
        np.save(os.path.join(client_dir, "y_train.npy"), y_part)

        # Split 90/10 for local train/val
        val_size = int(0.1 * len(x_part))
        np.save(os.path.join(client_dir, "x_val.npy"), x_part[:val_size])
        np.save(os.path.join(client_dir, "y_val.npy"), y_part[:val_size])

        print(f"Client {cid}: {len(x_part)} samples saved in {client_dir}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 partition_dataset.py <dataset> <num_clients>")
        sys.exit(1)

    dataset_name = sys.argv[1]
    num_clients = int(sys.argv[2])
    partition_dataset(dataset_name, num_clients)
