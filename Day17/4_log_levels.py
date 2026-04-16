#!/usr/bin/env python3
"""Show all logging levels"""
import logging

def main():
    logging.basicConfig(level=logging.DEBUG)
    logging.debug("Debug: detailed info")
    logging.info("Info: general info")
    logging.warning("Warning: something odd")
    logging.error("Error: something failed")
    logging.critical("Critical: program may crash")

if __name__ == "__main__":
    main()