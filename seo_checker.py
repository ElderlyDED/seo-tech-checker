import requests
from typing import Optional, Dict, Any

class SEOScanner:
    """Base class for SEO scanning a website."""

    def __init__(self, start_url: str, timeout: int = 10):
        self.start_url = start_url
        self.timeout = timeout
        self.session = requests.Session()
        # Pretend to be a regular browser
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
        })

    def fetch_page(self, url: str) -> Optional[requests.Response]:
        """
        Fetches a page and returns the Response object.
        Handles timeouts and common network errors.
        """
        try:
            response = self.session.get(url, timeout=self.timeout)
            return response
        except requests.exceptions.Timeout:
            print(f"[Error] Timeout while trying to fetch {url} (>{self.timeout}s)")
            return None
        except requests.exceptions.ConnectionError:
            print(f"[Error] Connection error while trying to fetch {url}")
            return None
        except requests.exceptions.RequestException as e:
            print(f"[Error] An error occurred while fetching {url}: {e}")
            return None

if __name__ == '__main__':
    # Basic test
    scanner = SEOScanner("http://example.com")
    resp = scanner.fetch_page("http://example.com")
    if resp:
        print(f"Successfully fetched http://example.com, status code: {resp.status_code}")
