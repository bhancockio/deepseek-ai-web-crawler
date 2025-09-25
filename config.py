# config.py - Flexible Web Scraper Configuration

import json
from typing import Dict, List, Optional, Any


class ScraperConfig:
    """
    Flexible configuration class that can be adapted for different websites.
    """

    def __init__(self):
        # Website configurations for different targets
        self.website_configs = {
            "theknot_venues": {
                "base_url": "https://www.theknot.com/marketplace/wedding-reception-venues-atlanta-ga",
                "css_selector": "[class^='info-container']",
                "required_keys": [
                    "name",
                    "price",
                    "location",
                    "capacity",
                    "rating",
                    "reviews",
                    "description",
                ],
                "extraction_instruction": (
                    "Extract all venue objects with 'name', 'location', 'price', 'capacity', "
                    "'rating', 'reviews', and a 1 sentence description of the venue."
                ),
                "item_type": "venue",
            },
            "amazon_products": {
                "base_url": "https://www.amazon.com/s",
                "css_selector": "[data-component-type='s-search-result']:nth-child(-n+8)",
                "required_keys": [
                    "title",
                    "price",
                    "rating",
                    "reviews",
                ],
                "extraction_instruction": (
                    "Extract Amazon product data: title, price, rating, and review count. "
                    "Focus on main product information only, ignore sponsored content and ads."
                ),
                "item_type": "product",
                "search_params": {
                    "k": "laptop",
                    "ref": "sr_pg_",
                },
            },
            "hepsiburada_products": {
                "base_url": "https://www.hepsiburada.com/ara",
                "css_selector": "li[class*='product']:nth-child(-n+12)",
                "required_keys": [
                    "title",
                    "price",
                    "rating",
                    "reviews",
                    "brand",
                ],
                "extraction_instruction": (
                    "Extract Turkish e-commerce product data: title, price, rating, reviews count, and brand. "
                    "Focus only on actual product listings, ignore ads and navigation. Keep descriptions brief."
                ),
                "item_type": "product",
                "search_params": {
                    "q": "laptop",
                    "sayfa": "",
                },
            },
            "trendyol_products": {
                "base_url": "https://www.trendyol.com/sr",
                "css_selector": "[data-id]:nth-child(-n+10)",
                "required_keys": [
                    "title",
                    "price",
                    "discount_price",
                    "rating",
                    "brand",
                ],
                "extraction_instruction": (
                    "Extract Trendyol product data: title, price, discount price, rating, and brand. "
                    "Focus on main product info only, ignore promotions and ads."
                ),
                "item_type": "product",
                "search_params": {
                    "q": "laptop",
                    "pi": "",
                },
            },
            "sahibinden_listings": {
                "base_url": "https://www.sahibinden.com/arama",
                "css_selector": "tr[class*='searchResultsItem']:nth-child(-n+10)",
                "required_keys": [
                    "title",
                    "price",
                    "location",
                    "date",
                ],
                "extraction_instruction": (
                    "Extract classified ad data: title, price, location, and posting date. "
                    "Focus on essential listing information only. Note: This site may have anti-bot protection."
                ),
                "item_type": "listing",
                "search_params": {"query": "laptop", "pageno": ""},
            },
            "generic_scraper": {
                "base_url": "",  # To be set dynamically
                "css_selector": "article, div[class*='item'], div[class*='product'], div[class*='card']",
                "required_keys": ["title", "price", "description", "url", "image_url"],
                "extraction_instruction": (
                    "Extract general item information including title, price, description, "
                    "URL, and image URL from the provided content."
                ),
                "item_type": "item",
            },
        }

    def get_config(self, website_key: str) -> Dict[str, Any]:
        """
        Get configuration for a specific website.

        Args:
            website_key (str): Key for the website configuration

        Returns:
            Dict[str, Any]: Configuration dictionary for the website
        """
        if website_key not in self.website_configs:
            raise ValueError(
                f"Website configuration '{website_key}' not found. "
                f"Available: {list(self.website_configs.keys())}"
            )

        return self.website_configs[website_key].copy()

    def add_custom_config(self, key: str, config: Dict[str, Any]):
        """
        Add a custom website configuration.

        Args:
            key (str): Unique key for the configuration
            config (Dict[str, Any]): Configuration dictionary
        """
        required_fields = [
            "base_url",
            "css_selector",
            "required_keys",
            "extraction_instruction",
        ]

        for field in required_fields:
            if field not in config:
                raise ValueError(f"Missing required field '{field}' in configuration")

        self.website_configs[key] = config

    def list_available_configs(self) -> List[str]:
        """
        List all available website configurations.

        Returns:
            List[str]: List of available configuration keys
        """
        return list(self.website_configs.keys())

    def get_search_url(
        self, website_key: str, search_term: str = "", page: int = 1
    ) -> str:
        """
        Build search URL for a website with search parameters.

        Args:
            website_key (str): Website configuration key
            search_term (str): Search term to use
            page (int): Page number

        Returns:
            str: Complete URL with search parameters
        """
        config = self.get_config(website_key)
        base_url = config["base_url"]

        if "search_params" not in config:
            # Simple page parameter
            separator = "&" if "?" in base_url else "?"
            return f"{base_url}{separator}page={page}"

        search_params = config["search_params"]
        url_params = []

        # Add search term if provided and supported
        for param, default_value in search_params.items():
            if param in ["k", "q", "query"] and search_term:
                url_params.append(f"{param}={search_term}")
            elif param in ["sayfa", "pi", "pageno", "ref"] and page > 1:
                if param == "ref":
                    url_params.append(f"{param}={default_value}{page}")
                else:
                    url_params.append(f"{param}={page}")
            elif default_value and not search_term:
                url_params.append(f"{param}={default_value}")

        if url_params:
            separator = "&" if "?" in base_url else "?"
            return f"{base_url}{separator}{'&'.join(url_params)}"

        return base_url

    def save_config_to_file(self, filepath: str):
        """
        Save current configurations to a JSON file.

        Args:
            filepath (str): Path to save the configuration file
        """
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.website_configs, f, indent=2, ensure_ascii=False)

    def load_config_from_file(self, filepath: str):
        """
        Load configurations from a JSON file.

        Args:
            filepath (str): Path to the configuration file
        """
        with open(filepath, "r", encoding="utf-8") as f:
            self.website_configs = json.load(f)


# Default configuration instance
default_config = ScraperConfig()


# Convenience functions for backward compatibility
def get_config(website_key: str) -> Dict[str, Any]:
    return default_config.get_config(website_key)


def list_available_websites() -> List[str]:
    return default_config.list_available_configs()


# Legacy support for existing venue scraper
BASE_URL = default_config.website_configs["theknot_venues"]["base_url"]
CSS_SELECTOR = default_config.website_configs["theknot_venues"]["css_selector"]
REQUIRED_KEYS = default_config.website_configs["theknot_venues"]["required_keys"]
