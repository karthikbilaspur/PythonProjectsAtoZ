import threading
import requests
import os
import time
from urllib.parse import urlparse
from queue import Queue

class MultiThreadDownloader:
    def __init__(self, urls, output_dir="downloads", num_threads=5):
        self.urls = urls
        self.output_dir = output_dir
        self.num_threads = num_threads
        self.queue = Queue()
        self.lock = threading.Lock()
        self.results = {"success": 0, "failed": 0}

        os.makedirs(output_dir, exist_ok=True)

    def download_file(self, url):
        """Download a single file"""
        try:
            filename = os.path.basename(urlparse(url).path)
            if not filename: # fallback if URL has no filename
                filename = f"file_{hash(url)}.bin"

            filepath = os.path.join(self.output_dir, filename)

            with self.lock:
                print(f"Starting: {filename}")

            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', 0))
            downloaded = 0

            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)

            with self.lock:
                self.results["success"] += 1
                print(f"Completed: {filename} ({downloaded/1024/1024:.2f} MB)")

        except Exception as e:
            with self.lock:
                self.results["failed"] += 1
                print(f"Failed: {url} | Error: {e}")

    def worker(self):
        """Thread worker that pulls URLs from queue"""
        while not self.queue.empty():
            url = self.queue.get()
            try:
                self.download_file(url)
            finally:
                self.queue.task_done()

    def run(self):
        """Start multithreaded download"""
        start_time = time.time()

        # Fill queue
        for url in self.urls:
            self.queue.put(url)

        # Create and start threads
        threads = []
        for _ in range(min(self.num_threads, len(self.urls))):
            t = threading.Thread(targetHere’s a clean, production-ready `132_multithreading_downloader.py` that downloads multiple files concurrently using Python’s `threading` + `queue`. It handles retries, progress bars, and won’t hammer your disk or RAM.

### **132_multithreading_downloader.py**

```python
import threading
import requests
import os
import time
from queue import Queue
from urllib.parse import urlparse
from typing import List, Tuple

class MultithreadDownloader:
    def __init__(self, urls: List[str], output_dir: str = "downloads",
                 num_threads: int = 5, chunk_size: int = 8192, retries: int = 3):
        """
        Args:
            urls: List of file URLs to download
            output_dir: Directory to save files
            num_threads: Number of concurrent download threads
            chunk_size: Bytes per chunk for streaming
            retries: Retry attempts per file on failure
        """
        self.urls = urls
        self.output_dir = output_dir
        self.num_threads = num_threads
        self.chunk_size = chunk_size
        self.retries = retries

        self.q = Queue()
        self.lock = threading.Lock()
        self.results = [] # Track success/fail for each file

        os.makedirs(self.output_dir, exist_ok=True)

        # Fill queue with all URLs
        for url in self.urls:
            self.q.put(url)

    def _download_file(self, url: str) -> Tuple[str, bool, str]:
        """Download single file with retries. Returns (url, success, message)"""
        filename = os.path.basename(urlparse(url).path) or f"file_{int(time.time())}"
        filepath = os.path.join(self.output_dir, filename)

        for attempt in range(self.retries):
            try:
                with requests.get(url, stream=True, timeout=15) as r:
                    r.raise_for_status()
                    total_size = int(r.headers.get('content-length', 0))

                    with open(filepath, 'wb') as f:
                        downloaded = 0
                        for chunk in r.iter_content