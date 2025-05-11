import logging
import os
from threading import Lock


class Logger:
    stdout_lock = Lock()

    def __init__(self, logging_dir, name):
        os.makedirs(logging_dir, exist_ok=True)

        self.logger = logging.getLogger(name)

        file_handler = logging.FileHandler(os.path.join(logging_dir, name + '.log'), 'w')
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)

        self.logger.addHandler(file_handler)

    def __call__(self, status: str, message: str):
        status = status.upper()
        with self.stdout_lock:
            logging.basicConfig(level=logging.DEBUG)
            self.logger.setLevel(status)
            if status == 'INFO':
                self.logger.info(message)
                # print(Fore.GREEN + message + Fore.WHITE)
            elif status == 'WARNING':
                self.logger.warning(message)
                # print(Fore.YELLOW + message + Fore.WHITE)
            elif status == 'ERROR':
                self.logger.error(message)
                # print(Fore.RED + message + Fore.WHITE)
            elif status == 'CRITICAL':
                self.logger.critical(message)
                # print(Fore.BLACK + message + Fore.WHITE)
            elif status == 'DEBUG':
                self.logger.debug(message)
                # print(Fore.BLUE + message + Fore.WHITE)
            else:
                self.logger.error('ERROR: Invalid Status')

