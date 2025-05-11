import flwr as fl
from flwr.server import ServerConfig

from FedAvg.ClientManager import FedAvgClientManager
from FedAvg.Strategy import FedAvgStrategy

from FedAvg.SimulationAnalyser import Analyser

from FedAvg.utils.logger import Logger
from FedAvg.utils.tools import set_seed

from config.hyperparameters import SEED, NUM_ROUNDS, LEARNING_RATE, EPOCHS, FRACTION_FIT
from config.config import SERVER_CONFIG, LOGGING_DIR, RESULTS_DIR
import config.hyperparameters as hyperparams

# Extract uppercase variables as a dictionary
simulation_configuration = {k: v for k, v in vars(hyperparams).items() if k.isupper() and not k.startswith("__")}


# Initialize logger
logger = Logger(LOGGING_DIR,"Server")

# Fix randomness
set_seed(SEED)

fit_config = {'learning_rate': LEARNING_RATE,
              'epochs': EPOCHS,}
evaluate_config = {}

# Initialize components
client_manager = FedAvgClientManager()
strategy = FedAvgStrategy(fraction_fit=FRACTION_FIT,
                          fit_config=fit_config,
                          evaluate_config=evaluate_config)
config = ServerConfig(num_rounds=NUM_ROUNDS,
                      round_timeout=None)


logger('INFO', "Starting Federated Learning Server...")

# Run Federated Learning Server
history = fl.server.start_server(server_address="0.0.0.0:"+str(SERVER_CONFIG["port"]),
                                 # server=
                                 config=config,
                                 client_manager=client_manager,
                                 strategy=strategy)

# Store results in the analyser
analyser = Analyser("Result Analyser")
analyser.set_simulation_data(history=history,
                             simulation_configuration=simulation_configuration)
analyser.save_simulation_data(file_name=RESULTS_DIR)

analyser.plot_results('./simulation_results')

logger('INFO', "Federated Learning Server finished.")
