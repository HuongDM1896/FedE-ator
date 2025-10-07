#python3 client_1.py <dataset> <partition> <client_num> <IP:PORT>
#python3 client_1.py cifar10 1 3 172.16.66.55:8080

import flwr as fl
import tensorflow as tf
import sys
import os
import numpy as np

# -------------------------------
# Load and partition dataset (FedScale style)
# -------------------------------
# def load_partitioned_data(dataset_name, num_clients, client_id):
#     if dataset_name == "cifar10":
#         (x_train, y_train), (x_test, y_test) = tf.keras.datasets.cifar10.load_data()
#         num_classes = 10
#         input_shape = (32, 32, 3)
#     elif dataset_name == "mnist":
#         (x_train, y_train), (x_test, y_test) = tf.keras.datasets.mnist.load_data()
#         x_train = x_train.reshape(-1, 28, 28, 1)
#         x_test = x_test.reshape(-1, 28, 28, 1)
#         num_classes = 10
#         input_shape = (28, 28, 1)
#     elif dataset_name == "cifar100":
#         (x_train, y_train), (x_test, y_test) = tf.keras.datasets.cifar100.load_data()
#         num_classes = 100
#         input_shape = (32, 32, 3)
#     else:
#         raise ValueError("Dataset not supported. Use 'cifar10', 'mnist', or 'cifar100'.")

#     # Normalize
#     x_train = x_train.astype("float32") / 255.0
#     x_test = x_test.astype("float32") / 255.0

#     # Partition data for each client deterministically (FedScale style)
#     total_samples = x_train.shape[0]
#     samples_per_client = total_samples // num_clients
#     start = client_id * samples_per_client
#     end = start + samples_per_client if client_id != num_clients - 1 else total_samples

#     x_client = x_train[start:end]
#     y_client = y_train[start:end]

#     # Split local client data into train/val 90/10 (deterministic, slice)
#     train_size = int(0.9 * len(x_client))
#     x_train_client = x_client[:train_size]
#     y_train_client = y_client[:train_size]
#     x_val_client = x_client[train_size:]
#     y_val_client = y_client[train_size:]

#     # Return train/val for client, full test set
#     return (x_train_client, y_train_client), (x_val_client, y_val_client), (x_test, y_test), num_classes, input_shape

def load_partitioned_data(dataset_name, client_id, partitions_dir="./partitions"):
    client_path = os.path.join(partitions_dir, f"{dataset_name}_client_{client_id}")
    if not os.path.exists(client_path):
        raise FileNotFoundError(f"Partition not found for client {client_id} in {client_path}")

    # Load data
    x_train = np.load(os.path.join(client_path, "x_train.npy"))
    y_train = np.load(os.path.join(client_path, "y_train.npy"))
    x_val = np.load(os.path.join(client_path, "x_val.npy"))
    y_val = np.load(os.path.join(client_path, "y_val.npy"))

    # Load global test set
    x_test = np.load(f"./dataset/{dataset_name}_x_test.npy")
    y_test = np.load(f"./dataset/{dataset_name}_y_test.npy")

    # Infer shape and num_classes
    input_shape = x_train.shape[1:]
    num_classes = len(np.unique(y_train))

    return (x_train, y_train), (x_val, y_val), (x_test, y_test), num_classes, input_shape

# Get command-line arguments: dataset, client_id, num_clients, and server address
if len(sys.argv) != 5:
    print("Usage: python3 client_1.py <dataset> <partition> <client_num> <IP:PORT>")
    sys.exit(1)

dataset_name = sys.argv[1]
client_id = int(sys.argv[2])
num_clients = int(sys.argv[3])
server_address = sys.argv[4]

# Load partitioned data for the client
# (x_train, y_train), (x_val, y_val), (x_test, y_test), num_classes, input_shape = load_partitioned_data(dataset_name, num_clients, client_id)
(x_train, y_train), (x_val, y_val), (x_test, y_test), num_classes, input_shape = load_partitioned_data(dataset_name, client_id)

# Define the model (MobileNetV2)
# model = tf.keras.applications.MobileNetV2(input_shape=input_shape, classes=num_classes, weights=None)
model = tf.keras.applications.ResNet50(input_shape=input_shape, classes=num_classes, weights=None)
# Use Adam optimizer with custom learning rate
optimizer = tf.keras.optimizers.Adam(learning_rate=0.001)
model.compile(optimizer=optimizer, loss="sparse_categorical_crossentropy", metrics=["accuracy"])
# model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])

# Define Flower client
class FederatedClient(fl.client.NumPyClient):
    def get_parameters(self, config):
        return model.get_weights()

    def fit(self, parameters, config):
        model.set_weights(parameters)
        model.fit(x_train, y_train, epochs=1, batch_size=32, validation_data=(x_val, y_val))
        return model.get_weights(), len(x_train), {}

    def evaluate(self, parameters, config):
        model.set_weights(parameters)
        loss, accuracy = model.evaluate(x_test, y_test, verbose=0)
        return loss, len(x_test), {"accuracy": float(accuracy)}

# Start Flower client
if __name__ == "__main__":
    fl.client.start_client(server_address=server_address, 
                           client=FederatedClient(),
                           max_retries=3, # retry connection to server 3 times
                           max_wait_time=5) # wait 5 seconds before retrying
