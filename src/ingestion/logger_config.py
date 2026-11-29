import logging
from pathlib import Path 

#craete a directory for log files 
LOG_DIR = Path("logs")
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = LOG_DIR / "etl_pipeline.log"

def get_logger(name="etl_pipeline"):

    logger = logging.getLogger(name)

    #set the minimum logging level 
    logger.setLevel(logging.INFO)

    #PREVENT DUPLLICATE HANDLERS 
    if not logger.handlers:

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        ) 

        #save logs to file 
        file_handler = logging.FileHandler(
            LOG_FILE, 
            encoding="utf-8",
        )

        #displalu logs in the terminal 
        console_handler = logging.StreamHandler()

        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    logger.propagate = False

    return logger

if __name__ == "__main__":

    logger = get_logger()

    logger.info("Logging system initialized successfully.")
    logger.warning("This is a sample warning.")
    logger.error("This is a sample error.")