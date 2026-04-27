import string
import random
import time
import json
import os
from typing import Optional, Dict, Any
from urllib.parse import urlparse

class URLShortener:
    """
    In-memory URL shortener with dict storage.
    Features: custom aliases, expiration, click tracking, persistence.
    """

    def __init__(self, base_url: str = "https://short.ly/",
                 code_length: int = 6,
                 storage_file: str = "urls.json"):
        self.base_url = base_url.rstrip('/') + '/'
        self.code_length = code_length
        self.storage_file = storage_file
        self.chars = string.ascii_letters + string.digits

        # Core mappings
        self.code_to_data: Dict[str, Dict[str, Any]] = {}
        self.url_to_code: Dict[str, str] = {}

        # Stats
        self.total_clicks = 0
        self.total_urls = 0

        # Load existing data if available
        self._load_from_disk()

    def _generate_code(self) -> str:
        """Generate random code of specified length."""
        return ''.join(random.choice(self.chars) for _ in range(self.code_length))

    def _is_valid_url(self, url: str) -> bool:
        """Basic URL validation."""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False

    def _get_unique_code(self, custom_alias: Optional[str] = None) -> str:
        """Get unique code, using custom alias if provided and available."""
        if custom_alias:
            if custom_alias in self.code_to_data:
                raise ValueError(f"Alias '{custom_alias}' already exists")
            if not custom_alias.isalnum():
                raise ValueError("Alias must be alphanumeric")
            return custom_alias

        # Generate random code with collision check
        attempts = 0
        while attempts < 100: # Prevent infinite loop
            code = self._generate_code()
            if code not in self.code_to_data:
                return code
            attempts += 1
        raise RuntimeError("Failed to generate unique code after 100 attempts")

    def shorten(self, long_url: str,
                custom_alias: Optional[str] = None,
                expires_in_seconds: Optional[int] = None) -> str:
        """
        Shorten a URL. Returns existing short URL if already shortened
        and no custom alias requested.
        """
        if not self._is_valid_url(long_url):
            raise ValueError(f"Invalid URL: {long_url}")

        # Return existing if no custom alias and URL already exists
        if not custom_alias and long_url in self.url_to_code:
            code = self.url_to_code[long_url]
            # Check if not expired
            data = self.code_to_data[code]
            if self._is_expired(data):
                self._delete_code(code) # Clean up expired
            else:
                return self.base_url + code

        # Create new entry
        code = self._get_unique_code(custom_alias)
        created_at = time.time()
        expires_at = created_at + expires_in_seconds if expires_in_seconds else None

        self.code_to_data[code] = {
            "url": long_url,
            "created_at": created_at,
            "expires_at": expires_at,
            "clicks": 0,
            "last_accessed": None
        }
        self.url_to_code[long_url] = code
        self.total_urls += 1

        return self.base_url + code

    def expand(self, short_url_or_code: str) -> Optional[str]:
        """
        Expand short URL to long URL. Increments click counter.
        Returns None if not found or expired.
        """
        code = short_url_or_code.replace(self.base_url, "").strip('/')

        if code not in self.code_to_data:
            return None

        data = self.code_to_data[code]

        # Check expiration
        if self._is_expired(data):
            self._delete_code(code)
            return None

        # Update stats
        data["clicks"] += 1
        data["last_accessed"] = time.time()
        self.total_clicks += 1

        return data["url"]

    def _is_expired(self, data: Dict[str, Any]) -> bool:
        """Check if entry is expired."""
        expires_at = data.get("expires_at")
        return expires_at is not None and time.time() > expires_at

    def _delete_code(self, code: str) -> None:
        """Remove code from all mappings."""
        if code in self.code_to_data:
            long_url = self.code_to_data[code]["url"]
            del self.code_to_data[code]
            if long_url in self.url_to_code:
                del self.url_to_code[long_url]
            self.total_urls -= 1

    def get_stats(self, short_url_or_code: str) -> Optional[Dict[str, Any]]:
        """Get stats for a short URL."""
        code = short_url_or_code.replace(self.base_url, "").strip('/')

        if code not in self.code_to_data:
            return None

        data = self.code_to_data[code].copy()
        if self._is_expired(data):
            self._delete_code(code)
            return None

        data["short_url"] = self.base_url + code
        data["is_expired"] = False
        return data

    def delete(self, short_url_or_code: str) -> bool:
        """Manually delete a short URL. Returns True if deleted."""
        code = short_url_or_code.replace(self.base_url, "").strip('/')
        if code in self.code_to_data:
            self._delete_code(code)
            return True
        return False

    def cleanup_expired(self) -> int:
        """Remove all expired entries. Returns count removed."""
        expired_codes = [
            code for code, data in self.code_to_data.items()
            if self._is_expired(data)
        ]
        for code in expired_codes:
            self._delete_code(code)
        return len(expired_codes)

    def save_to_disk(self) -> None:
        """Persist current state to JSON file."""
        data = {
            "code_to_data": self.code_to_data,
            "url_to_code": self.url_to_code,
            "total_clicks": self.total_clicks,
            "total_urls": self.total_urls
        }
        with open(self.storage_file, 'w') as f:
            json.dump(data, f, indent=2)

    def _load_from_disk(self) -> None:
        """Load state from JSON file if it exists."""
        if not os.path.exists(self.storage_file):
            return
        try:
            with open(self.storage_file, 'r') as f:
                data = json.load(f)
            self.code_to_data = data.get("code_to_data", {})
            self.url_to_code = data.get("url_to_code", {})
            self.total_clicks = data.get("total_clicks", 0)
            self.total_urls = data.get("total_urls", self.total_urls)
        except (json.JSONDecodeError, IOError):
            pass # Start fresh if file corrupted

    def list_all(self, include_expired: bool = False) -> list:
        """Return list of all active short URLs with metadata."""
        results = []
        for code, data in self.code_to_data.items():
            if not include_expired and self._is_expired(data):
                continue
            results.append({
                "short_url": self.base_url + code,
                "long_url": data["url"],
                "clicks": data["clicks"],
                "created_at": data["created_at"],
                "expires_at": data.get("expires_at")
            })
        return results

    def get_global_stats(self) -> Dict[str, Any]:
        """Get overall service statistics."""
        active_count = len([c for c, d in self.code_to_data.items()
                           if not self._is_expired(d)])
        return {
            "total_urls_created": self.total_urls,
            "active_urls": active_count,
            "total_clicks": self.total_clicks,
            "max_capacity": 62 ** self.code_length,
            "collision_probability": f"{(active_count / (62 ** self.code_length)) * 100:.6f}%"
        }

if __name__ == "__main__":
    # Demo usage
    s = URLShortener()

    url1 = s.shorten("https://www.example.com/very/long/url/path")
    print(f"Shortened: {url1}")

    url2 = s.shorten("https://google.com", custom_alias="google")
    print(f"Custom: {url2}")

    print(f"Expanded: {s.expand(url1)}")
    print(f"Stats: {s.get_stats('google')}")
    s.save_to_disk()