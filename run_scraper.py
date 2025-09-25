#!/usr/bin/env python3
"""
Simple CLI Runner for the Flexible Web Scraper

This script provides an easy-to-use interface for running the web scraper
without needing to remember complex command line arguments.
"""

import asyncio
import sys
import os
from typing import Optional

# Add the current directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from main import FlexibleWebScraper
from config import ScraperConfig


def print_banner():
    """Print a nice banner for the application."""
    print("🕷️" * 20)
    print("🤖 FLEXIBLE WEB SCRAPER 🤖")
    print("🕷️" * 20)
    print("Scrape Amazon, Hepsiburada, Trendyol, and more!")
    print("=" * 40)


def show_quick_examples():
    """Show quick usage examples."""
    examples = [
        ("Amazon Laptops", "amazon_products", "laptop", 3),
        ("Hepsiburada Phones", "hepsiburada_products", "telefon", 2),
        ("Trendyol Shoes", "trendyol_products", "ayakkabı", 2),
        ("Sahibinden Cars", "sahibinden_listings", "araba", 1),
        ("Wedding Venues", "theknot_venues", "", 5),
    ]

    print("\n🚀 QUICK START EXAMPLES:")
    print("-" * 30)
    for i, (name, key, search, pages) in enumerate(examples, 1):
        print(f"{i}. {name}")
        print(f"   Website: {key}")
        if search:
            print(f"   Search: '{search}'")
        print(f"   Pages: {pages}")
        print()


def get_user_input(prompt: str, default: Optional[str] = None) -> str:
    """Get user input with optional default value."""
    if default:
        user_input = input(f"{prompt} [{default}]: ").strip()
        return user_input if user_input else default
    return input(f"{prompt}: ").strip()


def get_int_input(
    prompt: str, default: int = 5, min_val: int = 1, max_val: int = 50
) -> int:
    """Get integer input with validation."""
    while True:
        try:
            value = input(f"{prompt} [{default}]: ").strip()
            if not value:
                return default

            num = int(value)
            if min_val <= num <= max_val:
                return num
            else:
                print(f"❌ Please enter a number between {min_val} and {max_val}")
        except ValueError:
            print("❌ Please enter a valid number")


def get_yes_no(prompt: str, default: bool = True) -> bool:
    """Get yes/no input from user."""
    default_str = "Y/n" if default else "y/N"
    while True:
        response = input(f"{prompt} [{default_str}]: ").strip().lower()
        if not response:
            return default
        if response in ["y", "yes"]:
            return True
        elif response in ["n", "no"]:
            return False
        print("❌ Please enter 'y' for yes or 'n' for no")


async def run_simple_scraper():
    """Run the scraper with simple prompts."""
    print_banner()

    scraper = FlexibleWebScraper()

    # Show available websites
    print("\n📋 Available Websites:")
    websites = scraper.config_manager.list_available_configs()
    for i, website in enumerate(websites, 1):
        config = scraper.config_manager.get_config(website)
        item_type = config.get("item_type", "generic").title()
        print(f"  {i:2d}. {website} ({item_type})")

    show_quick_examples()

    # Get website selection
    print("\n" + "=" * 40)
    website_key = get_user_input("Enter website key")

    # Validate website key
    try:
        config = scraper.config_manager.get_config(website_key)
        print(f"✅ Selected: {website_key}")
        print(f"   Target: {config['base_url']}")
        print(f"   Type: {config.get('item_type', 'generic')}")
    except ValueError:
        print(f"❌ Invalid website key: {website_key}")
        print(f"Available options: {', '.join(websites)}")
        return

    # Get search term
    search_term = get_user_input("Enter search term (optional)", "")

    # Get number of pages
    max_pages = get_int_input("Number of pages to scrape", 5, 1, 20)

    # Test accessibility first?
    test_first = get_yes_no("Test website accessibility first?", True)

    # Setup and run scraping
    print(f"\n🔧 Setting up scraping session...")
    if not scraper.setup_scraping_session(website_key, search_term):
        print("❌ Failed to setup scraping session")
        return

    print(f"\n🚀 Starting scraping process...")
    print(f"   Website: {website_key}")
    if search_term:
        print(f"   Search: '{search_term}'")
    print(f"   Pages: {max_pages}")

    try:
        results = await scraper.scrape_website(
            max_pages=max_pages, test_first=test_first
        )

        if results:
            print(f"\n🎉 Successfully scraped {len(results)} items!")

            # Ask about saving
            save_results = get_yes_no("Save results to files?", True)
            if save_results:
                # Generate filename suggestions
                base_name = f"{website_key}"
                if search_term:
                    # Clean search term for filename
                    clean_search = "".join(
                        c for c in search_term if c.isalnum() or c in "._-"
                    )
                    base_name += f"_{clean_search}"

                csv_filename = f"{base_name}.csv"
                json_filename = f"{base_name}.json"

                print(f"📁 Suggested filenames:")
                print(f"   CSV: {csv_filename}")
                print(f"   JSON: {json_filename}")

                custom_name = get_user_input("Custom filename prefix (optional)", "")
                if custom_name:
                    csv_filename = f"{custom_name}.csv"
                    json_filename = f"{custom_name}.json"

                success = scraper.save_results(
                    csv_filename=csv_filename,
                    json_filename=json_filename,
                    include_summary=True,
                )

                if success:
                    print(f"\n💾 Files saved successfully!")
                    print(f"   📊 CSV: {csv_filename}")
                    print(f"   📋 JSON: {json_filename}")
                else:
                    print("❌ Error saving files")

            # Show summary
            print(f"\n📊 SCRAPING COMPLETE")
            print(f"   Items found: {len(results)}")
            print(f"   Website: {website_key}")
            if search_term:
                print(f"   Search term: '{search_term}'")
            print(f"   Pages processed: {max_pages}")

        else:
            print("\n😞 No items were scraped")
            print("💡 Tips:")
            print("   • Try a different search term")
            print("   • Check if the website is accessible")
            print("   • Verify the website configuration")

    except KeyboardInterrupt:
        print("\n🛑 Scraping interrupted by user")
    except Exception as e:
        print(f"\n💥 Error during scraping: {str(e)}")
        print("💡 Try running again or check your internet connection")


def show_help():
    """Show help information."""
    print_banner()
    print("\n📖 HELP & USAGE")
    print("=" * 30)
    print("This scraper can extract data from various websites:")
    print()
    print("🛒 E-commerce Sites:")
    print("  • Amazon (amazon_products)")
    print("  • Hepsiburada (hepsiburada_products)")
    print("  • Trendyol (trendyol_products)")
    print()
    print("📋 Classified Ads:")
    print("  • Sahibinden (sahibinden_listings)")
    print()
    print("💒 Venues:")
    print("  • The Knot (theknot_venues)")
    print()
    print("🔧 Usage:")
    print("  python run_scraper.py       # Interactive mode")
    print("  python run_scraper.py help  # Show this help")
    print()
    print("💡 Tips:")
    print("  • Use specific search terms for better results")
    print("  • Start with fewer pages to test")
    print("  • Check accessibility if scraping fails")
    print("  • Results are saved as both CSV and JSON")


async def main():
    """Main entry point."""
    if len(sys.argv) > 1:
        if sys.argv[1].lower() in ["help", "-h", "--help"]:
            show_help()
            return
        elif sys.argv[1].lower() in ["list", "-l", "--list"]:
            scraper = FlexibleWebScraper()
            scraper.list_available_websites()
            return

    # Check if required environment variables are set
    if not os.getenv("GROQ_API_KEY"):
        print("⚠️  WARNING: GROQ_API_KEY not found in environment variables")
        print("   Make sure to set up your .env file with your API key")
        print("   Example: GROQ_API_KEY=your_api_key_here")
        print()

        continue_anyway = get_yes_no("Continue anyway?", False)
        if not continue_anyway:
            print("👋 Setup your API key and try again!")
            return

    await run_simple_scraper()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"\n💥 Unexpected error: {str(e)}")
        sys.exit(1)
