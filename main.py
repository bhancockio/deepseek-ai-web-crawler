# main.py - Flexible and Scalable Web Scraper

import asyncio
import random
import sys
import argparse
from typing import List, Dict, Any, Optional

from crawl4ai import AsyncWebCrawler
from dotenv import load_dotenv

from config import ScraperConfig
from utils.data_utils import (
    save_items_to_csv,
    save_items_to_json,
    print_items_summary,
    merge_item_datasets,
)
from utils.scraper_utils import (
    fetch_and_process_page,
    get_browser_config,
    get_llm_strategy,
    create_scraping_session,
    test_website_accessibility,
)

load_dotenv()


class FlexibleWebScraper:
    """
    A flexible and scalable web scraper that can handle multiple websites and item types.
    """

    def __init__(self):
        self.config_manager = ScraperConfig()
        self.all_items = []
        self.seen_items = set()
        self.session_config = None

    def list_available_websites(self):
        """Print available website configurations."""
        websites = self.config_manager.list_available_configs()
        print("🌐 Available Website Configurations:")
        print("=" * 50)
        for website in websites:
            config = self.config_manager.get_config(website)
            print(f"• {website}")
            print(f"  └─ Target: {config.get('base_url', 'N/A')}")
            print(f"  └─ Type: {config.get('item_type', 'generic')}")
        print("=" * 50)

    def setup_scraping_session(
        self,
        website_key: str,
        search_term: str = "",
        custom_config: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Setup a scraping session for a specific website.

        Args:
            website_key (str): Website configuration key
            search_term (str): Search term for the scraping
            custom_config (Optional[Dict[str, Any]]): Custom configuration overrides

        Returns:
            bool: True if setup successful, False otherwise
        """
        try:
            self.session_config = create_scraping_session(
                website_key=website_key,
                search_term=search_term,
                custom_config=custom_config,
            )

            website_config = self.session_config["website_config"]
            print(f"✅ Session setup complete for {website_key}")
            print(f"   Target: {website_config['base_url']}")
            print(f"   Item Type: {website_config.get('item_type', 'generic')}")
            if search_term:
                print(f"   Search Term: {search_term}")

            return True

        except Exception as e:
            print(f"❌ Failed to setup session: {str(e)}")
            return False

    async def test_accessibility(self) -> bool:
        """
        Test if the target website is accessible.

        Returns:
            bool: True if accessible, False otherwise
        """
        if not self.session_config:
            print("❌ No session configured. Run setup_scraping_session first.")
            return False

        print("🧪 Testing website accessibility...")

        website_config = self.session_config["website_config"]
        browser_config = get_browser_config()

        async with AsyncWebCrawler(config=browser_config) as crawler:
            # Build test URL
            config_manager = self.session_config["config_manager"]
            test_url = config_manager.get_search_url(
                self.session_config["website_key"],
                search_term=website_config.get("search_term", ""),
                page=1,
            )

            is_accessible, message = await test_website_accessibility(
                crawler, test_url, self.session_config["session_id"]
            )

            if is_accessible:
                print(f"✅ Website is accessible: {message}")
                return True
            else:
                print(f"❌ Website accessibility issue: {message}")
                print(
                    "💡 Tips: Try a different user agent, use proxies, or check if the website requires JavaScript"
                )
                return False

    async def scrape_website(
        self,
        max_pages: int = 10,
        delay_range: tuple = (3, 7),
        test_first: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        Scrape items from the configured website.

        Args:
            max_pages (int): Maximum number of pages to scrape
            delay_range (tuple): Range for random delays between requests
            test_first (bool): Whether to test accessibility first

        Returns:
            List[Dict[str, Any]]: List of scraped items
        """
        if not self.session_config:
            print("❌ No session configured. Run setup_scraping_session first.")
            return []

        # Test accessibility first if requested
        if test_first:
            if not await self.test_accessibility():
                print("⚠️ Proceeding despite accessibility issues...")

        print("🚀 Starting web scraping...")

        website_config = self.session_config["website_config"]
        browser_config = get_browser_config()
        llm_strategy = get_llm_strategy(website_config)
        session_id = self.session_config["session_id"]
        config_manager = self.session_config["config_manager"]

        # Initialize tracking variables
        page_number = 1
        consecutive_failures = 0
        max_consecutive_failures = 3

        async with AsyncWebCrawler(config=browser_config) as crawler:
            while page_number <= max_pages:
                try:
                    # Build URL for current page
                    url = config_manager.get_search_url(
                        self.session_config["website_key"],
                        search_term=website_config.get("search_term", ""),
                        page=page_number,
                    )

                    print(f"📄 Processing page {page_number}/{max_pages}...")

                    # Fetch and process page data
                    page_items, no_results_found = await fetch_and_process_page(
                        crawler=crawler,
                        page_number=page_number,
                        url=url,
                        website_config=website_config,
                        llm_strategy=llm_strategy,
                        session_id=session_id,
                        seen_items=self.seen_items,
                    )

                    if no_results_found:
                        print("🏁 No more results found. Ending scrape.")
                        break

                    if not page_items:
                        consecutive_failures += 1
                        print(
                            f"⚠️ No items found on page {page_number}. "
                            f"Consecutive failures: {consecutive_failures}/{max_consecutive_failures}"
                        )

                        if consecutive_failures >= max_consecutive_failures:
                            print("❌ Too many consecutive failures. Stopping scrape.")
                            break
                    else:
                        # Reset failure counter on success
                        consecutive_failures = 0
                        self.all_items.extend(page_items)
                        print(
                            f"📊 Page {page_number}: Found {len(page_items)} items. "
                            f"Total: {len(self.all_items)}"
                        )

                    page_number += 1

                    # Human-like delay between pages
                    if page_number <= max_pages:
                        delay = random.uniform(delay_range[0], delay_range[1])
                        print(f"⏳ Waiting {delay:.1f}s before next page...")
                        await asyncio.sleep(delay)

                except KeyboardInterrupt:
                    print("\n🛑 Scraping interrupted by user.")
                    break

                except Exception as e:
                    print(f"❌ Error on page {page_number}: {str(e)}")
                    consecutive_failures += 1

                    if consecutive_failures >= max_consecutive_failures:
                        print("❌ Too many consecutive errors. Stopping scrape.")
                        break

                    # Wait longer after an error
                    error_delay = random.uniform(10, 20)
                    print(f"⏳ Waiting {error_delay:.1f}s after error...")
                    await asyncio.sleep(error_delay)
                    page_number += 1

        return self.all_items

    def save_results(
        self,
        csv_filename: Optional[str] = None,
        json_filename: Optional[str] = None,
        include_summary: bool = True,
    ) -> bool:
        """
        Save scraped results to files.

        Args:
            csv_filename (Optional[str]): CSV filename (auto-generated if None)
            json_filename (Optional[str]): JSON filename (auto-generated if None)
            include_summary (bool): Whether to print a summary

        Returns:
            bool: True if saved successfully, False otherwise
        """
        if not self.all_items:
            print("❌ No items to save")
            return False

        success = True
        website_key = (
            self.session_config["website_key"] if self.session_config else "scraped"
        )
        timestamp = asyncio.get_event_loop().time()

        # Generate filenames if not provided
        if csv_filename is None:
            csv_filename = f"{website_key}_items_{int(timestamp)}.csv"

        if json_filename is None:
            json_filename = f"{website_key}_items_{int(timestamp)}.json"

        # Save to CSV
        if not save_items_to_csv(self.all_items, csv_filename):
            success = False

        # Save to JSON
        if not save_items_to_json(self.all_items, json_filename):
            success = False

        # Print summary
        if include_summary:
            print_items_summary(self.all_items)

        if success:
            print(f"💾 Results saved to:")
            print(f"   • CSV: {csv_filename}")
            print(f"   • JSON: {json_filename}")

        return success

    def reset_session(self):
        """Reset the current scraping session."""
        self.all_items = []
        self.seen_items = set()
        self.session_config = None
        print("🔄 Session reset complete")


async def interactive_mode():
    """Interactive mode for easy website selection and scraping."""
    scraper = FlexibleWebScraper()

    print("🤖 Flexible Web Scraper - Interactive Mode")
    print("=" * 60)

    # Show available websites
    scraper.list_available_websites()

    while True:
        print("\n📋 What would you like to do?")
        print("1. Scrape a website")
        print("2. List available websites")
        print("3. Add custom website configuration")
        print("4. Exit")

        choice = input("\nEnter your choice (1-4): ").strip()

        if choice == "1":
            # Website selection and scraping
            website_key = input("Enter website key (e.g., 'amazon_products'): ").strip()

            try:
                config = scraper.config_manager.get_config(website_key)
            except ValueError as e:
                print(f"❌ {str(e)}")
                continue

            search_term = input("Enter search term (optional): ").strip()
            max_pages = input("Enter max pages to scrape (default 5): ").strip()

            try:
                max_pages = int(max_pages) if max_pages else 5
            except ValueError:
                max_pages = 5

            # Setup and run scraping
            if scraper.setup_scraping_session(website_key, search_term):
                results = await scraper.scrape_website(max_pages=max_pages)

                if results:
                    save_choice = input("Save results? (y/n): ").strip().lower()
                    if save_choice in ["y", "yes"]:
                        scraper.save_results()
                else:
                    print("😞 No items were scraped")

                scraper.reset_session()

        elif choice == "2":
            scraper.list_available_websites()

        elif choice == "3":
            print("💡 Feature coming soon: Custom website configuration")

        elif choice == "4":
            print("👋 Goodbye!")
            break

        else:
            print("❌ Invalid choice. Please try again.")


async def command_line_mode(args):
    """Command line mode for automated scraping."""
    scraper = FlexibleWebScraper()

    # Setup scraping session
    if not scraper.setup_scraping_session(
        website_key=args.website,
        search_term=args.search or "",
    ):
        return

    # Run scraping
    results = await scraper.scrape_website(
        max_pages=args.pages,
        delay_range=(args.min_delay, args.max_delay),
        test_first=not args.skip_test,
    )

    if results:
        # Save results
        csv_file = args.output + ".csv" if args.output else None
        json_file = args.output + ".json" if args.output else None

        scraper.save_results(
            csv_filename=csv_file,
            json_filename=json_file,
            include_summary=not args.quiet,
        )

        print(f"🎉 Successfully scraped {len(results)} items!")
    else:
        print("😞 No items were scraped")


def create_argument_parser():
    """Create command line argument parser."""
    parser = argparse.ArgumentParser(
        description="Flexible Web Scraper - Scrape various websites for different data types",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive mode
  python main.py

  # Scrape Amazon products
  python main.py amazon_products --search "laptop" --pages 3

  # Scrape Turkish e-commerce sites
  python main.py hepsiburada_products --search "telefon" --pages 2 --output hepsiburada_phones

  # List available websites
  python main.py --list
        """,
    )

    parser.add_argument(
        "website",
        nargs="?",
        help="Website configuration key to scrape (e.g., amazon_products, hepsiburada_products)",
    )

    parser.add_argument("--search", "-s", help="Search term to use for scraping")

    parser.add_argument(
        "--pages", "-p", type=int, default=5, help="Maximum number of pages to scrape"
    )

    parser.add_argument(
        "--output", "-o", help="Output filename prefix (without extension)"
    )

    parser.add_argument(
        "--min-delay", type=float, default=3, help="Minimum delay between requests"
    )

    parser.add_argument(
        "--max-delay", type=float, default=7, help="Maximum delay between requests"
    )

    parser.add_argument(
        "--skip-test", action="store_true", help="Skip accessibility test"
    )

    parser.add_argument(
        "--quiet", "-q", action="store_true", help="Suppress summary output"
    )

    parser.add_argument(
        "--list",
        "-l",
        action="store_true",
        help="List available website configurations",
    )

    return parser


async def main():
    """Main entry point."""
    parser = create_argument_parser()
    args = parser.parse_args()

    # Handle special cases
    if args.list:
        scraper = FlexibleWebScraper()
        scraper.list_available_websites()
        return

    if args.website:
        # Command line mode
        await command_line_mode(args)
    else:
        # Interactive mode
        await interactive_mode()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Scraping interrupted. Goodbye!")
    except Exception as e:
        print(f"💥 Unexpected error: {str(e)}")
        sys.exit(1)
