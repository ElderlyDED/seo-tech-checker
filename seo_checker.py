import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from typing import Optional, Dict, Any, Set
import argparse
import json
import csv
from colorama import init, Fore, Style

# Initialize colorama for cross-platform color support
init(autoreset=True)

class SEOScanner:
    """Base class for SEO scanning a website."""

    def __init__(self, start_url: str, timeout: int = 10, max_pages: int = 50):
        # Normalize start URL by stripping trailing slash
        self.start_url = start_url.rstrip('/')
        self.timeout = timeout
        self.max_pages = max_pages
        self.session = requests.Session()
        # Pretend to be a regular browser
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
        })
        self.visited_urls: Set[str] = set()
        self.urls_to_visit: Set[str] = {self.start_url}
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

    def normalize_url(self, url: str) -> str:
        """Removes fragments and trailing slashes for consistent URL comparison."""
        # Remove fragments
        url = url.split('#')[0]
        # Remove trailing slash unless it's the root domain (e.g., http://example.com/)
        parsed = urlparse(url)
        if parsed.path == '/' and not parsed.query:
            return url # Keep root slash to avoid malformed urls in some edge cases
        return url.rstrip('/')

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
            if href.startswith(('#', 'mailto:', 'javascript:', 'tel:')):
                continue
            
            absolute_url = urljoin(base_url, href)
            absolute_url = self.normalize_url(absolute_url)
            
            # Keep only internal links
            if urlparse(absolute_url).netloc == base_domain:
                links.add(absolute_url)
                
        return links

    def check_seo_elements(self, html: str, current_url: str) -> Dict[str, Any]:
        """
        Extracts title, meta description, H1, and validates canonical tag.
        """
        soup = BeautifulSoup(html, 'html.parser')
        
        # Canonical Tag
        canonical_tag = soup.find('link', rel='canonical')
        canonical_info = {'present': False, 'url': None, 'matches_current': False}
        if canonical_tag and canonical_tag.get('href'):
            canonical_url = canonical_tag['href']
            absolute_canonical = self.normalize_url(urljoin(current_url, canonical_url))
            canonical_info = {
                'present': True,
                'url': absolute_canonical,
                'matches_current': absolute_canonical == self.normalize_url(current_url)
            }

        # Title Tag
        title_tag = soup.find('title')
        title = title_tag.text.strip() if title_tag else None

        # Meta Description
        meta_desc_tag = soup.find('meta', attrs={'name': 'description'})
        meta_desc = meta_desc_tag.get('content', '').strip() if meta_desc_tag else None

        # Main H1
        h1_tag = soup.find('h1')
        h1 = h1_tag.text.strip() if h1_tag else None

        return {
            'canonical': canonical_info,
            'title': title,
            'meta_description': meta_desc,
            'h1': h1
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
                    'canonical_present': False,
                    'canonical_matches': False,
                    'title': None,
                    'meta_description': None,
                    'h1': None
                })
                print(f"[{Fore.RED}FAILED{Style.RESET_ALL}]")
                continue

            status_code = response.status_code
            status_color = Fore.GREEN if status_code == 200 else Fore.RED if status_code >= 400 else Fore.YELLOW
            print(f"[{status_color}{status_code}{Style.RESET_ALL}]", end=" ")

            page_data = {
                'url': current_url,
                'status': status_code,
                'canonical_present': False,
                'canonical_matches': False,
                'title': None,
                'meta_description': None,
                'h1': None
            }

            content_type = response.headers.get('Content-Type', '').lower()
            if 'text/html' in content_type:
                html_content = response.text
                
                # Check SEO elements
                seo_data = self.check_seo_elements(html_content, current_url)
                
                # Update page data
                page_data['canonical_present'] = seo_data['canonical']['present']
                page_data['canonical_matches'] = seo_data['canonical']['matches_current']
                page_data['title'] = seo_data['title']
                page_data['meta_description'] = seo_data['meta_description']
                page_data['h1'] = seo_data['h1']
                
                # Print Canoncial info
                if seo_data['canonical']['present'] and not seo_data['canonical']['matches_current']:
                     print(f"[{Fore.YELLOW}Canonical Mismatch{Style.RESET_ALL}]", end=" ")
                elif not seo_data['canonical']['present']:
                     print(f"[{Fore.YELLOW}Missing Canonical{Style.RESET_ALL}]", end=" ")
                else:
                     print(f"[{Fore.GREEN}Canonical OK{Style.RESET_ALL}]", end=" ")

                # Print missing Title/H1 warnings
                if not seo_data['title']:
                    print(f"[{Fore.RED}Missing Title{Style.RESET_ALL}]", end=" ")
                if not seo_data['h1']:
                    print(f"[{Fore.YELLOW}Missing H1{Style.RESET_ALL}]", end=" ")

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

    def export_results(self, filename: str):
        """Exports the scan results to a JSON or CSV file."""
        if not self.results:
            print(f"{Fore.YELLOW}No results to export.{Style.RESET_ALL}")
            return
            
        if filename.endswith('.json'):
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.results, f, indent=4, ensure_ascii=False)
            print(f"{Fore.GREEN}Results exported to {filename}{Style.RESET_ALL}")
        elif filename.endswith('.csv'):
            keys = self.results[0].keys()
            with open(filename, 'w', newline='', encoding='utf-8') as f:
                dict_writer = csv.DictWriter(f, fieldnames=keys)
                dict_writer.writeheader()
                dict_writer.writerows(self.results)
            print(f"{Fore.GREEN}Results exported to {filename}{Style.RESET_ALL}")
        else:
            print(f"{Fore.RED}Unsupported file format. Please use .json or .csv{Style.RESET_ALL}")

def main():
    parser = argparse.ArgumentParser(description="SEO Tech Checker - A CLI tool for technical SEO audits.")
    parser.add_argument("url", help="The starting URL to scan (e.g., https://example.com)")
    parser.add_argument("-m", "--max-pages", type=int, default=50, help="Maximum number of pages to crawl (default: 50)")
    parser.add_argument("-t", "--timeout", type=int, default=10, help="Request timeout in seconds (default: 10)")
    parser.add_argument("-e", "--export", type=str, help="Export results to a file (e.g., results.json or results.csv)")

    args = parser.parse_args()

    # Basic URL validation
    if not args.url.startswith(('http://', 'https://')):
        print(f"{Fore.RED}Error: URL must start with http:// or https://{Style.RESET_ALL}")
        return

    scanner = SEOScanner(start_url=args.url, timeout=args.timeout, max_pages=args.max_pages)
    try:
        scanner.crawl()
        if args.export:
            scanner.export_results(args.export)
    except KeyboardInterrupt:
         print(f"\n{Fore.YELLOW}Scan interrupted by user.{Style.RESET_ALL}")
         if args.export:
             print(f"{Fore.CYAN}Exporting partial results...{Style.RESET_ALL}")
             scanner.export_results(args.export)

if __name__ == '__main__':
    main()
