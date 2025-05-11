import flwr as fl
import torch.optim as optim
from flwr.common import (GetPropertiesIns, GetPropertiesRes, GetParametersRes, Parameters, FitRes, FitIns,
                         GetParametersIns, EvaluateIns, EvaluateRes, Code, Status, ndarrays_to_parameters,
                         parameters_to_ndarrays)
from torch import nn

from .utils.tools import StopWatch
from .utils.logger import Logger


class FedAvgClient(fl.client.Client):
    def __init__(self, client_id, device, model, train_loader, val_loader, log_dir='./logs'):
        self.client_id = client_id
        self.local_model = model
        self.train_loader = train_loader
        self.val_loader = val_loader
        self.device = device

        self.logger = Logger(log_dir, f'client_{self.client_id}')

    def get_properties(self, ins: GetPropertiesIns) -> GetPropertiesRes:
        """Return a client's set of properties.

        Parameters
        ----------
        ins : GetPropertiesIns
            The get properties instructions received from the server containing
            a dictionary of configuration values.
            This can be used to tell the client which properties
            are needed along with some Scalar attributes.

        `GetPropertiesIns` follows the structure:

        class GetPropertiesIns:
            config: Dict[str, Scaler]

        Returns
        -------
        GetPropertiesRes
            It can be used to communicate arbitrary property values back to the server.

        `GetPropertiesRes` follows the structure:

        class GetPropertiesRes:
            status: Status
            properties: Dict[str, Scaler]

        """

        _ = ins

        properties = {}

        return GetPropertiesRes(status=Status(code=Code.OK, message="Get properties successful"),
                                properties=properties)

    def get_parameters(self, ins: GetParametersIns) -> GetParametersRes:
        """Return the current local model parameters.

        Parameters
        ----------
        ins : GetParametersIns
            The get parameters instructions received from the server containing
            a dictionary of configuration values. This can be used to tell the client which parameters
            are needed along with some Scalar attributes.

        `GetParametersIns` follows the structure:

        class GetParametersIns:
            config: Dict[str, Scaler]

        Returns
        -------
        GetParametersRes
            The current local model parameters.

        `GetParametersRes` follows the structure:

        class GetParametersRes:
            status: Status
            parameters: Parameters

        Remark
        ------
        `Parameters` follows the structure:

        class Parameters:
            tensors: List[bytes]
            tensor_type: str
        """

        local_parameters = self.local_model.get_model_parameters()
        parameters = ndarrays_to_parameters(local_parameters)

        return GetParametersRes(Status(code=Code.OK, message="Get parameter successful"),
                                parameters=parameters)


    def fit(self, ins: FitIns) -> FitRes:
        """Train the provided parameters using the locally held dataset.

        Parameters
        ----------
        ins : FitIns
            The training instructions containing (global) model parameters
            received from the server and a dictionary of configuration values
            used to customize the local training process. It can be used to
            communicate arbitrary values from the server to the client, for
            example, to set the number of (local) training epochs.

        `FitIns` follows the structure:

        class FitIns:
            parameters: Parameters
            config: Dict[str, Scaler]

        Returns
        -------
        FitRes
            The training result containing updated parameters,
            number of local training examples used for training
            and other details such as the metrics .

        `FitRes` follows the structure:

        class FitRes:
            status: Status
            parameters: Parameters
            num_examples: int
            metrics: Dict[str, Scalar]

        Remark
        ------
        `Parameters` follows the structure:

        class Parameters:
            tensors: List[bytes]
            tensor_type: str
        """

        learning_rate = ins.config['learning_rate']
        epochs = ins.config['epochs']


        stop_watch = StopWatch()  # starting a counting timer
        # Unpack received parameters
        received_parameters = parameters_to_ndarrays(ins.parameters)
        self.local_model.set_model_parameters(received_parameters)

        # setting the training optimiser
        criterion =  nn.CrossEntropyLoss()
        optimizer = optim.SGD(self.local_model.parameters(), lr=learning_rate)

        # Training loop
        for epoch in range(epochs):
            self.logger('debug', 'train {}'.format(epoch))
            train_loss, train_accuracy = self.local_model.train_epoch(self.train_loader,
                                                                      criterion,
                                                                      optimizer,
                                                                      self.device)
            self.logger('debug', 'test {}'.format(epoch))
            val_loss, val_accuracy = self.local_model.test_epoch(self.val_loader,
                                                                 criterion,
                                                                 self.device)

        trained_parameters = self.local_model.get_model_parameters()
        parameters = ndarrays_to_parameters(trained_parameters)

        train_data_count = len(self.train_loader.dataset)

        # registering the training duration
        training_duration = stop_watch.stop()

        metrics = {'training losses': train_loss,
                   'training accuracies': train_accuracy,
                   'validation losses': val_loss,
                   'validation accuracies': val_accuracy,
                   'training duration': training_duration}

        return FitRes(Status(code=Code.OK, message="Fitting successful"),
                      parameters=parameters,
                      num_examples=train_data_count,
                      metrics=metrics)


    def evaluate(self, ins: EvaluateIns) -> EvaluateRes:
        """Evaluate the provided parameters using the locally held dataset.

        Parameters
        ----------
        ins : EvaluateIns
            The evaluation instructions containing (global) model parameters
            received from the server and a dictionary of configuration values
            used to customize the local evaluation process. It allows the server
            to influence evaluation on the client. It can be used to communicate
            arbitrary values from the server to the client, for example,
            to influence the number of examples used for evaluation.

        `EvaluateIns` follows the structure:

        class EvaluateIns:
            parameters: Parameters
            config: Dict[str, Scaler]


        Returns
        -------
        EvaluateRes
            The evaluation result containing the loss on the local dataset,
            the number of local data examples used for evaluation, and
            other details such as metrics.

        `EvaluateRes` follows the structure:

        class EvaluateRes:
            status: Status
            loss: float
            num_examples: int
            metrics: Dict[str, Scalar]

        Remark
        ------
        `Parameters` follows the structure:

        class Parameters:
            tensors: List[bytes]
            tensor_type: str
        """

        criterion =  nn.CrossEntropyLoss()

        stop_watch = StopWatch()  # starting a counting timer

        received_parameters = parameters_to_ndarrays(ins.parameters)
        self.local_model.set_model_parameters(received_parameters)

        # Test the model
        validation_loss, validation_accuracy = self.local_model.test_epoch(self.val_loader, criterion, self.device)

        val_data_count = len(self.val_loader.dataset)

        # registering the training duration
        validation_duration = stop_watch.stop()

        metrics = {'validation losses': validation_loss,
                   'validation accuracies': validation_accuracy,
                   'validation duration': validation_duration}

        return EvaluateRes(status=Status(code=Code.OK, message="Evaluation successful"),
                           loss=validation_loss,
                           num_examples=val_data_count,
                           metrics=metrics)
