from typing import List, Tuple

from flwr.server import ServerApp, ServerConfig
from flwr.server.strategy import FedAvg, FedMedian
from flwr.common import Metrics
import argparse

# Create the argument parser
parser = argparse.ArgumentParser(description="Server setting for FLWR")

# Add the argument for num_rounds (-r or --rounds)
parser.add_argument("-r", "--rounds", type=int, default=10, help="Number of rounds")

# Add the argument for strategy (-s or --strategy)
parser.add_argument(
    "-s",
    "--strategy",
    type=str,
    default="fedAvg",
    choices=["fedAvg", "fedMedian"],  # Add options strategies
    help="Select strategy: fedAvg or fedMedian"
)

# Parse the arguments from the command line
args = parser.parse_args()

# Define metric aggregation function
def weighted_average(metrics: List[Tuple[int, Metrics]]) -> Metrics:
    # Multiply accuracy of each client by number of examples used
    accuracies = [num_examples * m["accuracy"] for num_examples, m in metrics]
    examples = [num_examples for num_examples, _ in metrics]

    # Aggregate and return custom metric (weighted average)
    return {"accuracy": sum(accuracies) / sum(examples)}

# Select the strategy based on the input argument
if args.strategy == "fedAvg":
    strategy = FedAvg(evaluate_metrics_aggregation_fn=weighted_average)
elif args.strategy == "fedMedian":
    strategy = FedMedian(evaluate_metrics_aggregation_fn=weighted_average)


# Define config
config = ServerConfig(num_rounds=args.rounds)


# # Flower ServerApp
# app = ServerApp(
#     config=config,
#     strategy=strategy,
# )


# Legacy mode
if __name__ == "__main__":
    from flwr.server import start_server

    start_server(
        server_address="0.0.0.0:8080",
        config=config,
        strategy=strategy,
    )