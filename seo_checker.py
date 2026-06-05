import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from typing import Optional, Dict, Any, Set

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

    def extract_links(self, html: str, base_url: str) -> Set[str]:
        """
        Extracts all internal links from the HTML page.
        Returns a set of absolute URLs.
        """
        soup = BeautifulSoup(html, 'html.parser')
        links = set()
        base_domain = urlparse(self.start_url).netloc

        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']
            # Ignore anchor links and mailto/javascript
            if href.startswith(('#', 'mailto:', 'javascript:')):
                continue
            
            absolute_url = urljoin(base_url, href)
            
            # Keep only internal links
            if urlparse(absolute_url).netloc == base_domain:
                # Remove fragments from the final URL
                absolute_url = absolute_url.split('#')[0]
                links.add(absolute_url)
                
        return links

    def check_canonical(self, html: str, current_url: str) -> Dict[str, Any]:
        """
        Validates the <link rel="canonical"> tag on the page.
        Returns a dictionary with the presence status, canonical URL and a match boolean.
        """
        soup = BeautifulSoup(html, 'html.parser')
        canonical_tag = soup.find('link', rel='canonical')
        
        if not canonical_tag or not canonical_tag.get('href'):
            return {'present': False, 'url': None, 'matches_current': False}
            
        canonical_url = canonical_tag['href']
        
        # Sometimes canonicals are relative, ensure absolute for comparison
        absolute_canonical = urljoin(current_url, canonical_url)
        
        matches = absolute_canonical == current_url
        
        return {
            'present': True,
            'url': absolute_canonical,
            'matches_current': matches
        }

if __name__ == '__main__':
    # Basic test
    scanner = SEOScanner("http://example.com")
    resp = scanner.fetch_page("http://example.com")
    if resp:
        print(f"Successfully fetched http://example.com, status code: {resp.status_code}")
        
        links = scanner.extract_links(resp.text, "http://example.com")
        print(f"Extracted {len(links)} internal links.")
        
        canonical_info = scanner.check_canonical(resp.text, "http://example.com")
        print(f"Canonical info: {canonical_info}")
