from typing import List

import numpy as np
import torch
import torch.nn as nn
from prettytable import PrettyTable
from tqdm import tqdm


class DenseFashionModel(nn.Module):
    def __init__(self):
        super(DenseFashionModel, self).__init__()

        self.flatten = nn.Flatten()
        self.fc1 = nn.Linear(28 * 28, 512)
        self.fc2 = nn.Linear(512, 256)
        self.fc3 = nn.Linear(256, 128)
        self.fc4 = nn.Linear(128, 10)

    def forward(self, x):
        x = self.flatten(x)

        x = self.fc1(x)
        x = nn.ReLU()(x)

        x = self.fc2(x)
        x = nn.ReLU()(x)

        x = self.fc3(x)
        x = nn.ReLU()(x)

        x = self.fc4(x)
        return x

    def display_layers(self):
        # Create a table
        table = PrettyTable()
        table.field_names = ["Name", "Description", "Number of Parameters"]

        # Print all layers with their parameters and additional properties for Conv layers
        for name, layer in self.named_children():
            # filtering trainable layers
            number_of_parameters = sum(parameter.numel() for parameter in layer.parameters())
            if number_of_parameters != 0:
                # Add layer to the table
                table.add_row([name, layer, number_of_parameters])

        # Print the table
        print(table)
        print('total number of parameters: {}'.format(sum(parameter.numel() for parameter in self.parameters())))

        # Training function

    def train_epoch(self, train_loader, criterion, optimizer, device):
        self.train()

        running_loss = 0.0
        running_corrects = 0

        for inputs, labels in tqdm(train_loader, desc="Training", unit="step"):
            inputs, labels = inputs.to(device), labels.to(device)

            optimizer.zero_grad()

            outputs = self(inputs)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item()

            _, predicted = outputs.max(1)
            running_corrects += torch.sum(predicted == labels.data)

        epoch_accuracy = running_corrects.item() / len(train_loader.dataset)
        epoch_loss = running_loss / len(train_loader)

        return epoch_loss, epoch_accuracy

    # Testing function
    def test_epoch(self, test_loader, criterion, device):
        self.eval()

        running_loss = 0.0
        running_corrects = 0

        with torch.no_grad():
            for inputs, labels in tqdm(test_loader, desc="Testing", unit="batch"):
                inputs, labels = inputs.to(device), labels.to(device)

                outputs = self(inputs)
                loss = criterion(outputs, labels)

                running_loss += loss.item()

                _, predicted = outputs.max(1)
                running_corrects += torch.sum(predicted == labels.data)

        epoch_accuracy = running_corrects.item() / len(test_loader.dataset)
        epoch_loss = running_loss / len(test_loader)

        return epoch_loss, epoch_accuracy


class FedAvgModel(DenseFashionModel):
    def __init__(self, use_bn=False):
        super(FedAvgModel, self).__init__()
        pass

    def get_model_parameters(self) -> List[np.ndarray]:
        # Create and return copies of the parameters as numpy arrays.
        model_parameters = [param.detach().cpu().numpy().copy() for param in self.parameters()]
        return model_parameters

    def set_model_parameters(self, parameters: List[np.ndarray]):
        # For each parameter, copy the input numpy array before converting it to a tensor.
        for param, array in zip(self.parameters(), parameters):
            param.data = torch.from_numpy(array.copy()).to(param.device)
