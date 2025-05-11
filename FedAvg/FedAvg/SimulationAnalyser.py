import json
import os
import matplotlib.pyplot as plt
from .utils.logger import Logger
from prettytable import PrettyTable
from flwr.server import History  # Assuming History is from Flower


class Analyser:
    """Extended History class that supports logging, saving, loading, and plotting distributed loss and metrics."""

    def __init__(self, log_dir='./logs', log_name=None) -> None:
        self.evaluation_loss = {}
        self.fit_metrics = {}
        self.evaluation_metrics = {}
        self.simulation_configuration = {}
        self.logger = Logger(log_dir, log_name) if log_name else None

    def set_simulation_data(self, history:History, simulation_configuration:dict) -> None:
        self.evaluation_loss = history.losses_distributed
        self.fit_metrics = history.metrics_distributed_fit
        self.evaluation_metrics = history.metrics_distributed
        self.simulation_configuration = simulation_configuration

    def save_simulation_data(self, file_name:str) -> None:
        """Save distributed losses and metrics to a file. Mode can be 'w' to overwrite or 'a' to append."""
        data = {'Simulation Configuration': self.simulation_configuration,
                'History': {"evaluation_loss": self.evaluation_loss,
                            "fit_metrics": self.fit_metrics,
                            "evaluation_metrics": self.evaluation_metrics,
                            }
                }

        with open(file_name, "w") as file:
            json.dump(data, file, indent=4)
        if self.logger:
            self.logger("INFO", f"Distributed metrics saved to {file_name}")

    def load_simulation_data(self, file_name:str) -> None:
        """Load distributed losses and metrics from a file."""
        try:
            with open(file_name, "r") as f:
                data = json.load(f)
                simulation_configuration = data["Simulation Configuration"]
                history = data["History"]
                self.evaluation_loss = history.get("losses_distributed", [])
                self.fit_metrics = history.get("metrics_distributed_fit", {})
                self.evaluation_metrics = history.get("metrics_distributed", {})
            if self.logger:
                self.logger("INFO", f"Distributed metrics loaded from {file_name}")
        except (FileNotFoundError, json.JSONDecodeError):
            if self.logger:
                self.logger("ERROR", f"Failed to load metrics from {file_name}")

    def plot_results(self, fig_directory) -> None:
        """Plot each metric and loss separately in different figures, optionally saving them to a directory."""
        if fig_directory and not os.path.exists(fig_directory):
            os.makedirs(fig_directory)

        for metric, values in self.evaluation_metrics.items():
            plt.figure()
            rounds, scores = zip(*values)
            plt.plot(rounds, scores, linestyle="--", marker="o")
            plt.xlabel("Rounds")
            plt.ylabel(f"{metric}")
            plt.title(f"Evaluation {metric}")
            plt.legend()
            plt.grid()
            if fig_directory:
                plt.savefig(os.path.join(fig_directory, f"Evaluation {metric}.png"))
            else:
                plt.show()
            if self.logger:
                self.logger("INFO", f"Evaluation {metric} was plotted")

        for metric, values in self.fit_metrics.items():
            plt.figure()
            rounds, scores = zip(*values)
            plt.plot(rounds, scores, linestyle=":", marker="s")
            plt.xlabel("Rounds")
            plt.ylabel(f"{metric}")
            plt.title(f"Fit {metric}")
            plt.legend()
            plt.grid()
            if fig_directory:
                plt.savefig(os.path.join(fig_directory, f"Fit {metric}.png"))
            else:
                plt.show()
            if self.logger:
                self.logger("INFO", f"Fit {metric} was plotted")


    def print_results_table(self) -> None:
        """Print all metrics and losses in tabular format using PrettyTable."""
        table = PrettyTable()
        table.field_names = ["Round", "Loss Distributed"] + list(self.evaluation_metrics.keys()) + list(
            self.fit_metrics.keys())

        all_rounds = set(r for r, _ in self.evaluation_loss) | set(
            r for metric in self.evaluation_metrics.values() for r, _ in metric) | set(
            r for metric in self.fit_metrics.values() for r, _ in metric)
        for r in sorted(all_rounds):
            row = [r]
            row.append(next((l for round_, l in self.evaluation_loss if round_ == r), "-"))
            for metric in self.evaluation_metrics.keys():
                row.append(next((v for round_, v in self.evaluation_metrics[metric] if round_ == r), "-"))
            for metric in self.fit_metrics.keys():
                row.append(next((v for round_, v in self.fit_metrics[metric] if round_ == r), "-"))
            table.add_row(row)
        print(table)
