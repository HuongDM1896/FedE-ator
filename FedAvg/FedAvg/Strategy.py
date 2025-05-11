from flwr.common import (Parameters, Scalar, FitRes, EvaluateRes, FitIns, EvaluateIns, parameters_to_ndarrays,
                         ndarrays_to_parameters)
from flwr.server import ClientManager
from flwr.server.client_proxy import ClientProxy
from flwr.server.strategy import Strategy
from typing import Optional, List, Dict, Tuple, Union
import numpy as np
from .utils.logger import Logger


class FedAvgStrategy(Strategy):
    """Federated Averaging (FedAvg) Strategy for Federated Learning."""

    def __init__(self, initial_parameters: Optional[Parameters] = None,
                 fraction_fit: float = 1.0, fit_config: Optional[dict[str, Scalar]] = None,
                 evaluate_config: Optional[dict[str, Scalar]] = None,
                 log_dir='./logs') -> None:

        self.initial_parameters = initial_parameters

        self.fraction_fit = fraction_fit
        self.fit_config = fit_config if fit_config is not None else {}

        self.evaluate_config = evaluate_config if evaluate_config is not None else {}

        self.logger = Logger(log_dir, 'Strategy')

    def initialize_parameters(self, client_manager) -> Optional[Parameters]:
        """Return the initial global model parameters."""

        initial_parameters = self.initial_parameters
        self.initial_parameters = None  # Don't keep initial parameters in memory
        return initial_parameters

    def configure_fit(self, server_round: int, parameters: Parameters, client_manager: ClientManager) -> list[tuple[ClientProxy, FitIns]]:
        """Configure the next round of training.

        Parameters
        ----------
        server_round : int
            The current round of federated learning.
        parameters : Parameters
            The current (global) model parameters.
        client_manager : ClientManager
            The client manager which holds all currently connected clients.

        Returns
        -------
        fit_configuration : List[Tuple[ClientProxy, FitIns]]
            A list of tuples. Each tuple in the list identifies a `ClientProxy` and the
            `FitIns` (i.e fit instructions) for this particular `ClientProxy`. If a particular `ClientProxy`
            is not included in this list, it means that this `ClientProxy`
            will not participate in the next round of federated learning.

        Remark
        ------
        `FitIns` follows the structure:

        class FitIns:
            parameters: Parameters
            config: Dict[str, Scaler]
        """
        sample_size = int(self.fraction_fit * client_manager.num_available())
        clients_proxies = client_manager.sample(num_clients=sample_size)

        self.logger('INFO', "Global parameters and clients' configuration were sent for fitting")

        # Create FitIns object for each client with the required parameters and configuration
        return [(client_proxy, FitIns(parameters=parameters, config=self.fit_config)) for client_proxy in clients_proxies]

    def aggregate_fit(
        self,
        server_round: int,
        results: list[tuple[ClientProxy, FitRes]],
        failures: list[Union[tuple[ClientProxy, FitRes], BaseException]],
    ) -> tuple[Optional[Parameters], dict[str, Scalar]]:
        """Aggregate training results.

        Parameters
        ----------
        server_round : int
            The current round of federated learning.
        results : List[Tuple[ClientProxy, FitRes]]
            Successful updates from the previously selected and configured
            clients. Each pair of `(ClientProxy, FitRes)` constitutes a
            successful update from one of the previously selected clients. Not
            that not all previously selected clients are necessarily included in
            this list: a client might drop out and not submit a result. For each
            client that did not submit an update, there should be an `Exception`
            in `failures`.
        failures : List[Union[Tuple[ClientProxy, FitRes], BaseException]]
            Exceptions that occurred while the server was waiting for client
            updates.

        Returns
        -------
        parameters : Tuple[Optional[Parameters], Dict[str, Scalar]]
            If parameters are returned, then the server will treat these as the
            new global model parameters (i.e., it will replace the previous
            parameters with the ones returned from this method). If `None` is
            returned (e.g., because there were only failures and no viable
            results) then the server will no update the previous model
            parameters, the updates received in this round are discarded, and
            the global model parameters remain the same. The aggregated metrics are also returned.

        Remark
        ------
        `FitRes` (i.e. fit results) follows the structure:

        class FitRes:
            status: Status
            parameters: Parameters
            num_examples: int
            metrics: Dict[str, Scaler]
        """
        if not results:
            self.logger('INFO', "No updates received from the previous round")
            return None, {}

        total_clients = len(results) + len(failures)
        num_client_failures = sum(1 for f in failures if isinstance(f, tuple))
        num_exceptions = sum(1 for f in failures if isinstance(f, BaseException))
        failure_rate = len(failures) / total_clients if total_clients > 0 else 0.0

        self.logger('WARNING', f"Round {server_round}: {failure_rate * 100:.2f}% of clients failed returning results")
        self.logger('WARNING', f"Round {server_round}: {num_client_failures} client failures, {num_exceptions} exceptions.")
        for client_proxy, failure in failures:
            if isinstance(failure, BaseException):
                self.logger('WARNING', f"Client {client_proxy.cid} Exception: {failure}")

        total_samples = sum(fit_res.num_examples for _, fit_res in results)

        # ✅ Convert received bytes to NumPy arrays before aggregation
        weighted_updates = []

        for _, fit_res in results:
            client_weights = parameters_to_ndarrays(fit_res.parameters)
            weighted_client_weights = [w * (fit_res.num_examples / total_samples) for w in client_weights]
            weighted_updates.append(weighted_client_weights)

        # ✅ Aggregate Updates (Element-wise Summation)
        aggregated_updates = [np.sum([weighted_update[k] for weighted_update in weighted_updates], axis=0) for k in
                              range(len(weighted_updates[0]))]

        aggregated_parameters = ndarrays_to_parameters(aggregated_updates)

        # Aggregate metrics
        aggregated_metrics: Dict[str, Scalar] = {}
        for _, fit_res in results:
            for key, value in fit_res.metrics.items():
                if key not in aggregated_metrics:
                    aggregated_metrics[key] = 0.0
                aggregated_metrics[key] += value * fit_res.num_examples / total_samples

        self.logger('INFO', f"Round {server_round}: Results were aggregated from {len(results)} clients.")
        return aggregated_parameters, aggregated_metrics


    def configure_evaluate(
        self, server_round: int, parameters: Parameters, client_manager: ClientManager
    ) -> list[tuple[ClientProxy, EvaluateIns]]:
        """Configure the next round of evaluation.

        Parameters
        ----------
        server_round : int
            The current round of federated learning.
        parameters : Parameters
            The current (global) model parameters.
        client_manager : ClientManager
            The client manager which holds all currently connected clients.

        Returns
        -------
        evaluate_configuration : List[Tuple[ClientProxy, EvaluateIns]]
            A list of tuples. Each tuple in the list identifies a `ClientProxy` and the
            `EvaluateIns` for this particular `ClientProxy`. If a particular
            `ClientProxy` is not included in this list, it means that this
            `ClientProxy` will not participate in the next round of federated
            evaluation.

        Remark
        ------
        `EvaluateIns` (i.e. evaluation instructions) follows the structure:

        class EvaluateIns:
            parameters: Parameters
            config: Dict[str, Scaler]
        """
        clients = client_manager.all()
        self.logger('INFO', "clients' configuration were sent for fitting")
        return [(client_proxy, EvaluateIns(parameters=parameters, config=self.evaluate_config))  for cid, client_proxy in clients.items()]

    def aggregate_evaluate(
        self,
        server_round: int,
        results: list[tuple[ClientProxy, EvaluateRes]],
        failures: list[Union[tuple[ClientProxy, EvaluateRes], BaseException]],
    ) -> tuple[Optional[float], dict[str, Scalar]]:
        """Aggregate evaluation results.

        Parameters
        ----------
        server_round : int
            The current round of federated learning.
        results : List[Tuple[ClientProxy, FitRes]]
            Successful updates from the
            previously selected and configured clients. Each pair of
            `(ClientProxy, FitRes` constitutes a successful update from one of the
            previously selected clients. Not that not all previously selected
            clients are necessarily included in this list: a client might drop out
            and not submit a result. For each client that did not submit an update,
            there should be an `Exception` in `failures`.
        failures : List[Union[Tuple[ClientProxy, EvaluateRes], BaseException]]
            Exceptions that occurred while the server was waiting for client updates.

        Returns
        -------
        aggregation_result : Tuple[Optional[float], Dict[str, Scalar]]
            The aggregated evaluation result. Aggregation typically uses some variant
            of a weighted average.

        Remark
        ------
        `EvaluateRes` (i.e. evaluation results) follows the structure:

        class EvaluateRes:
            status: Status
            loss: float
            num_examples: int
            metrics: Dict[str, Scaler]
        """
        if not results:
            self.logger('WARNING', f"Round {server_round}: No successful evaluation results. Skipping aggregation.")
            return None, {}

        total_clients = len(results) + len(failures)
        num_client_failures = sum(1 for f in failures if isinstance(f, tuple))
        num_exceptions = sum(1 for f in failures if isinstance(f, BaseException))
        failure_rate = len(failures) / total_clients if total_clients > 0 else 0.0

        self.logger('WARNING', f"Round {server_round}: {failure_rate * 100:.2f}% of clients failed returning results")
        self.logger('WARNING', f"Round {server_round}: {num_client_failures} client failures, {num_exceptions} exceptions.")
        for client_proxy, failure in failures:
            if isinstance(failure, BaseException):
                self.logger('WARNING', f"Client {client_proxy.cid} Exception: {failure}")

        total_samples = sum(evaluate_res.num_examples for _, evaluate_res in results)

        # Aggregate loss
        weighted_loss = sum(
            evaluate_res.loss * evaluate_res.num_examples / total_samples
            for _, evaluate_res in results
        )

        # Aggregate metrics
        aggregated_metrics: Dict[str, Scalar] = {}
        for _, evaluate_res in results:
            for key, value in evaluate_res.metrics.items():
                if key not in aggregated_metrics:
                    aggregated_metrics[key] = 0.0
                aggregated_metrics[key] += value * evaluate_res.num_examples / total_samples

        self.logger('INFO', f"Round {server_round}: Results were aggregated from {len(results)} clients.")

        return weighted_loss, aggregated_metrics

    def evaluate(self, server_round: int, parameters: Parameters) -> Optional[tuple[float, dict[str, Scalar]]]:
        pass
