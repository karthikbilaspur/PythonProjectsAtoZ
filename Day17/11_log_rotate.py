#!/usr/bin/env python3
"""Rotating file handler for logs"""
import logging
from logging.handlers import RotatingFileHandler

def main():
    logger = logging.getLogger("rotating")
    logger.setLevel(logging.INFO)
    handler = RotatingFileHandler('rotate.log', maxBytes=1024, backupCount=3)
    handler.setFormatter(logging.Formatter('%(asctime)s %(message)s'))
    logger.addHandler(handler)

    for i in range(50):
        logger.info(f"Log entry {i}")
    print("Check rotate.log, rotate.log.1, etc")

if __name__ == "__main__":
    main()