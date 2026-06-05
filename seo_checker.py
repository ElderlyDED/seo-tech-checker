import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from typing import Optional, Dict, Any, Set
import argparse
from colorama import init, Fore, Style

# Initialize colorama for cross-platform color support
init(autoreset=True)

class SEOScanner:
    """Base class for SEO scanning a website."""

    def __init__(self, start_url: str, timeout: int = 10, max_pages: int = 50):
        self.start_url = start_url
        self.timeout = timeout
        self.max_pages = max_pages
        self.session = requests.Session()
        # Pretend to be a regular browser
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
        })
        self.visited_urls: Set[str] = set()
        self.urls_to_visit: Set[str] = {start_url}
        self.results: list[Dict[str, Any]] = []

    def fetch_page(self, url: str) -> Optional[requests.Response]:
        """
        Fetches a page and returns the Response object.
        Handles timeouts and common network errors.
        """
        try:
            response = self.session.get(url, timeout=self.timeout)
            return response
        except requests.exceptions.Timeout:
            print(f"{Fore.RED}[Error] Timeout while trying to fetch {url} (>{self.timeout}s){Style.RESET_ALL}")
            return None
        except requests.exceptions.ConnectionError:
            print(f"{Fore.RED}[Error] Connection error while trying to fetch {url}{Style.RESET_ALL}")
            return None
        except requests.exceptions.RequestException as e:
            print(f"{Fore.RED}[Error] An error occurred while fetching {url}: {e}{Style.RESET_ALL}")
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

    def crawl(self):
        """
        Main crawling loop that processes URLs up to max_pages.
        """
        print(f"\n{Style.BRIGHT}{Fore.CYAN}Starting SEO scan for: {self.start_url}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}Max pages to crawl: {self.max_pages}{Style.RESET_ALL}\n")

        while self.urls_to_visit and len(self.visited_urls) < self.max_pages:
            current_url = self.urls_to_visit.pop()
            
            if current_url in self.visited_urls:
                continue

            self.visited_urls.add(current_url)
            
            print(f"Scanning: {Fore.BLUE}{current_url}{Style.RESET_ALL}...", end=" ")
            
            response = self.fetch_page(current_url)
            
            if not response:
                self.results.append({
                    'url': current_url,
                    'status': 'Failed',
                    'canonical': None
                })
                print(f"[{Fore.RED}FAILED{Style.RESET_ALL}]")
                continue

            status_code = response.status_code
            status_color = Fore.GREEN if status_code == 200 else Fore.RED if status_code >= 400 else Fore.YELLOW
            print(f"[{status_color}{status_code}{Style.RESET_ALL}]", end=" ")

            page_data = {
                'url': current_url,
                'status': status_code,
                'canonical': None
            }

            if 'text/html' in response.headers.get('Content-Type', ''):
                html_content = response.text
                
                # Check canonical
                canonical_info = self.check_canonical(html_content, current_url)
                page_data['canonical'] = canonical_info
                
                if canonical_info['present'] and not canonical_info['matches_current']:
                     print(f"[{Fore.YELLOW}Canonical Mismatch{Style.RESET_ALL}]", end=" ")
                elif not canonical_info['present']:
                     print(f"[{Fore.YELLOW}Missing Canonical{Style.RESET_ALL}]", end=" ")
                else:
                     print(f"[{Fore.GREEN}Canonical OK{Style.RESET_ALL}]", end=" ")

                # Extract new links
                new_links = self.extract_links(html_content, current_url)
                for link in new_links:
                    if link not in self.visited_urls:
                        self.urls_to_visit.add(link)
            else:
                print(f"[{Fore.MAGENTA}Non-HTML{Style.RESET_ALL}]", end=" ")

            print() # New line after processing URL
            self.results.append(page_data)

        print(f"\n{Style.BRIGHT}{Fore.CYAN}Scan completed!{Style.RESET_ALL}")
        print(f"Total pages scanned: {len(self.visited_urls)}")

def main():
    parser = argparse.ArgumentParser(description="SEO Tech Checker - A CLI tool for technical SEO audits.")
    parser.add_argument("url", help="The starting URL to scan (e.g., https://example.com)")
    parser.add_argument("-m", "--max-pages", type=int, default=50, help="Maximum number of pages to crawl (default: 50)")
    parser.add_argument("-t", "--timeout", type=int, default=10, help="Request timeout in seconds (default: 10)")

    args = parser.parse_args()

    # Basic URL validation
    if not args.url.startswith(('http://', 'https://')):
        print(f"{Fore.RED}Error: URL must start with http:// or https://{Style.RESET_ALL}")
        return

    scanner = SEOScanner(start_url=args.url, timeout=args.timeout, max_pages=args.max_pages)
    try:
        scanner.crawl()
    except KeyboardInterrupt:
         print(f"\n{Fore.YELLOW}Scan interrupted by user.{Style.RESET_ALL}")

if __name__ == '__main__':
    main()
