#!/usr/bin/env python3
"""Custom log format with line numbers"""
import logging

def main():
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s [%(levelname)s] %(filename)s:%(lineno)d - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    logging.debug("Debugging details")
    logging.info("User logged in")

if __name__ == "__main__":
    main()