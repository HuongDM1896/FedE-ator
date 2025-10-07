# python3 download_dataset.py <dataset>
# python3 download_dataset.py cifar10

import tensorflow as tf
import os
import sys
import numpy as np

def download_dataset(dataset_name, data_dir):
    os.makedirs(data_dir, exist_ok=True)
    
    if dataset_name == "cifar10":
        (x_train, y_train), (x_test, y_test) = tf.keras.datasets.cifar10.load_data()
        num_classes = 10
    elif dataset_name == "mnist":
        (x_train, y_train), (x_test, y_test) = tf.keras.datasets.mnist.load_data()
        x_train = x_train.reshape(-1,28,28,1)
        x_test = x_test.reshape(-1,28,28,1)
        num_classes = 10
    elif dataset_name == "cifar100":
        (x_train, y_train), (x_test, y_test) = tf.keras.datasets.cifar100.load_data()
        num_classes = 100
    else:
        raise ValueError("Dataset not supported. Use 'cifar10', 'mnist', or 'cifar100'.")

    # Normalize
    x_train = x_train.astype("float32") / 255.0
    x_test = x_test.astype("float32") / 255.0

    # Save as npy for later client loading
    np.save(os.path.join(data_dir, f"{dataset_name}_x_train.npy"), x_train)
    np.save(os.path.join(data_dir, f"{dataset_name}_y_train.npy"), y_train)
    np.save(os.path.join(data_dir, f"{dataset_name}_x_test.npy"), x_test)
    np.save(os.path.join(data_dir, f"{dataset_name}_y_test.npy"), y_test)

    print(f"{dataset_name} dataset downloaded and saved to {data_dir}")
    print(f"Train samples: {x_train.shape[0]}, Test samples: {x_test.shape[0]}, Num classes: {num_classes}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 download_dataset.py <dataset> [data_dir]")
        sys.exit(1)

    dataset_name = sys.argv[1]
    data_dir = sys.argv[2] if len(sys.argv) > 2 else "./dataset"
    download_dataset(dataset_name, data_dir)
