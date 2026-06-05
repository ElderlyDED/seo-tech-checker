# SEO Tech Checker

SEO Tech Checker is a lightweight, command-line utility designed to perform technical SEO audits on websites. It crawls internal links starting from a given URL and reports on HTTP status codes and the correctness of `<link rel="canonical">` tags.

## Features

- **Automated Crawling:** Recursively discovers and crawls internal links on a website.
- **Status Code Checking:** Highlights HTTP response codes (e.g., 200 OK, 404 Not Found, 500 Internal Server Error).
- **Canonical Tag Validation:** Checks for the presence of canonical tags and verifies if they match the current page URL, helping to identify potential duplicate content issues.
- **Beautiful Terminal Output:** Uses colored terminal output for easy reading and quick identification of issues.
- **Configurable Limits:** Allows setting a maximum number of pages to crawl to prevent endless loops on large sites.

## Prerequisites

- Python 3.7+
- Git

## Installation

1. Clone the repository:
   ```bash
   git clone <your-repository-url>
   cd SEOp
   ```

2. (Optional but recommended) Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the script from your terminal, providing the starting URL as a positional argument.

```bash
python seo_checker.py https://example.com
```

### Optional Arguments

- `-m`, `--max-pages`: Maximum number of pages to crawl (default is 50).
- `-t`, `--timeout`: HTTP request timeout in seconds (default is 10).
- `-h`, `--help`: Show the help message and exit.

### Examples

Scan a website with a limit of 100 pages:
```bash
python seo_checker.py https://example.com -m 100
```

Scan a website with a custom timeout of 5 seconds:
```bash
python seo_checker.py https://example.com -t 5
```

## Output Interpretation

During the scan, the tool will output logs similar to this:
`Scanning: https://example.com/about... [200] [Canonical OK]`

- **[200] / [404] etc.:** The HTTP status code (Green for 200, Red for errors).
- **[Canonical OK]:** A canonical tag exists and points to the current URL.
- **[Canonical Mismatch]:** A canonical tag exists but points to a different URL.
- **[Missing Canonical]:** No canonical tag was found on the page.
- **[Non-HTML]:** The URL points to a resource that is not an HTML page (e.g., an image or PDF).
- **[FAILED]:** The request failed entirely (e.g., timeout or connection error).
