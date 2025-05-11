import os
import numpy as np
import torch
from torch.utils.data import DataLoader, Subset, random_split
from torchvision import datasets, transforms


def _load_dataset(dataset_name, root='./data'):
    """Load a specific dataset: MNIST, Fashion-MNIST, CIFAR-10, or CIFAR-100."""
    dataset_name = dataset_name.upper()

    if dataset_name == 'MNIST':
        return datasets.MNIST(root=root, train=True, download=True)
    elif dataset_name == 'FASHION':
        return datasets.FashionMNIST(root=root, train=True, download=True)
    elif dataset_name == 'CIFAR10':
        return datasets.CIFAR10(root=root, train=True, download=True)
    elif dataset_name == 'CIFAR100':
        return datasets.CIFAR100(root=root, train=True, download=True)
    else:
        raise ValueError(f"Dataset {dataset_name} not found. Available options: ['MNIST', 'Fashion', 'CIFAR10', 'CIFAR100']")

def _partition_data(dataset, num_clients=10, alpha=1):
    labels = np.array(dataset.targets)
    num_classes = len(set(labels))

    # Extract and shuffle indices per class
    class_indices = [np.where(labels == i)[0] for i in range(num_classes)]
    for c in class_indices:
        np.random.shuffle(c)

    class_sizes = [len(c) - num_clients for c in class_indices]
    client_indices = [[] for _ in range(num_clients)]

    # Generate Dirichlet proportions
    proportions_matrix = np.random.dirichlet([alpha] * num_clients, num_classes)

    # Compute the sample count per client per class
    count_matrix = (proportions_matrix * np.array(class_sizes)[:, None]).astype(int)
    min_samples = np.ones((num_classes, num_clients), dtype=int)
    count_matrix = np.maximum(count_matrix, min_samples)

    for c in range(num_classes):
        class_count = count_matrix[c]

        split_indices = np.split(class_indices[c], np.cumsum(class_count)[:-1])  # Correct splitting
        for i in range(num_clients):
            client_indices[i].extend(split_indices[i])

    # Create dataset subsets for each client
    clients_datasets = [Subset(dataset, indices) for indices in client_indices]

    return clients_datasets

def _save_datasets(client_datasets, directory="./partitioned_datasets"):
    os.makedirs(directory, exist_ok=True)
    for idx, dataset in enumerate(client_datasets):
        file_path = os.path.join(directory, f"client_{idx}.pt")
        torch.save(dataset, file_path)

def generate_distributed_data(dataset_name, num_clients=10, alpha=1, save_dir=None):
    dataset = _load_dataset(dataset_name)
    clients_datasets = _partition_data(dataset, num_clients=num_clients, alpha=alpha)
    if save_dir is not None:
        _save_datasets(clients_datasets, directory=save_dir)
    return clients_datasets

def load_client_dataset(cid, dataset_name, directory="./clients_datasets", batch_size=64):
    file_path = os.path.join(directory, f"client_{cid}.pt")
    print(file_path)
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Dataset with index {cid} not found in {directory}")

    dataset = torch.load(file_path, weights_only=False)
    train_size = int(0.9 * len(dataset))
    val_size = len(dataset) - train_size
    train_dataset, val_dataset = random_split(dataset, [train_size, val_size])

    if dataset_name.upper() in ['MNIST', 'FASHION']:
        transform = transforms.Compose([transforms.ToTensor(), transforms.Normalize((0.5,), (0.5,))])
    elif dataset_name.upper()  in ['CIFAR10', 'CIFAR100']:
        transform = transforms.Compose([transforms.ToTensor(), transforms.Normalize((0.5, 0.5, 0.5), (0.5, 0.5, 0.5))])
    else:
        raise ValueError("Unsupported dataset for transformation")

    # Define custom collate function to apply transformation
    def collate_fn(batch):
        images, labels = zip(*batch)
        images = torch.stack([transform(img) for img in images])
        labels = torch.tensor(labels)
        return images, labels

    # Create DataLoaders with the transformation applied in collate_fn
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, collate_fn=collate_fn)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, collate_fn=collate_fn)

    return train_loader, val_loader

