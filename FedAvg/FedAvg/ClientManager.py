import random
import threading
import time
from typing import Optional

from flwr.server import ClientManager
from flwr.server.client_proxy import ClientProxy
from flwr.server.criterion import Criterion

from .utils.logger import Logger


class FedAvgClientManager(ClientManager):
    def __init__(self, log_dir='./logs'):
        super(FedAvgClientManager, self).__init__()
        self.clients: dict[str, ClientProxy] = {}  # Dictionary to store registered clients
        self._cv = threading.Condition()  # Condition variable for thread synchronization
        self.logger = Logger(log_dir, 'Client Manager')

    def num_available(self) -> int:
        """Return the number of available clients.

        Returns
        -------
        num_available : int
            The number of currently available clients.
        """
        with self._cv:
            return len(self.clients)

    def register(self, client: ClientProxy) -> bool:
        """Register Flower ClientProxy instance.

        Parameters
        ----------
        client : flwr.server.client_proxy.ClientProxy
            The ClientProxy of the Client to register.

        Returns
        -------
        success : bool
            Indicating if registration was successful. False if ClientProxy is
            already registered or can not be registered for any reason.
        """
        with self._cv:
            if client.cid in self.clients:
                self.logger('WARNING', f"Client {client.cid} is already registered.")
                return False  # Client already registered
            self.clients[client.cid] = client
            self.logger('INFO', f"Registered client {client.cid}.")
            self._cv.notify_all()  # Notify waiting threads
            return True

    def unregister(self, client: ClientProxy) -> None:
        """Unregister Flower ClientProxy instance.

        This method is idempotent.

        Parameters
        ----------
        client : flwr.server.client_proxy.ClientProxy
            The ClientProxy of the Client to unregister.
        """
        with self._cv:
            if client.cid in self.clients:
                self.logger('INFO', f"Unregistering client {client.cid}.")
                del self.clients[client.cid]
                self._cv.notify_all()  # Notify waiting threads

    def all(self) -> dict[str, ClientProxy]:
        """Return all available clients."""
        with self._cv:
            self.logger('INFO', f"Returning all clients: {list(self.clients.keys())}")
            return self.clients.copy()

    def wait_for(self, num_clients: int, timeout: int = 86400) -> bool:
        """Wait until at least `num_clients` are available."""
        start_time = time.time()
        self.logger('INFO', f"Waiting for at least {num_clients} clients (timeout: {timeout}s).")

        with self._cv:
            success = self._cv.wait_for(lambda: len(self.clients) >= num_clients, timeout=timeout)

        elapsed_time = time.time() - start_time

        if success:
            self.logger('INFO', f"Required {num_clients} clients available after {elapsed_time:.2f}s.")
        else:
            self.logger('WARNING',
                        f"Timeout reached. Only {len(self.clients)} clients available after {elapsed_time:.2f}s.")

        return success

    def sample(self,
               num_clients: int,
               min_num_clients: Optional[int] = None,
               criterion: Optional[Criterion] = None) -> list[ClientProxy]:
        """Sample a number of Flower ClientProxy instances."""
        if min_num_clients is None:
            min_num_clients = num_clients

        # Wait until enough clients are available
        if not self.wait_for(min_num_clients):
            self.logger('WARNING', f"Sampling failed: Not enough clients available.")
            return []

        with self._cv:
            available_clients = list(self.clients.values())
            if criterion:
                available_clients = [c for c in available_clients if criterion.select(c)]

            if num_clients > len(available_clients):
                self.logger('WARNING', "Not enough clients meet the criterion.")
                return []

            sampled_clients = random.sample(available_clients, num_clients)
            self.logger('INFO', f"Sampled {len(sampled_clients)} clients.")
            return sampled_clients
