#!/usr/bin/env python3
"""Log to file instead of console"""
import logging

def main():
    logging.basicConfig(
        filename='app.log',
        level=logging.INFO,
        format='%(asctime)s %(levelname)s: %(message)s'
    )
    logging.info("App started")
    logging.warning("Low disk space")
    logging.error("Failed to save file")
    print("Check app.log")

if __name__ == "__main__":
    main()