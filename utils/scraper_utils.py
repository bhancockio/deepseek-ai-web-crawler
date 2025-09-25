import json
import os
import random
import asyncio
from typing import List, Set, Tuple, Dict, Any, Optional

from crawl4ai import (
    AsyncWebCrawler,
    BrowserConfig,
    CacheMode,
    CrawlerRunConfig,
    LLMExtractionStrategy,
)

from models.venue import create_flexible_schema, get_model_for_type
from utils.data_utils import is_complete_item, is_duplicate_item
from config import ScraperConfig


def get_browser_config() -> BrowserConfig:
    """
    Returns the browser configuration for the crawler with anti-detection measures.

    Returns:
        BrowserConfig: The configuration settings for the browser.
    """
    return BrowserConfig(
        browser_type="chromium",
        headless=False,
        verbose=True,
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        extra_args=[
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-blink-features=AutomationControlled",
            "--disable-extensions",
            "--no-first-run",
            "--disable-default-apps",
            "--disable-features=VizDisplayCompositor",
            "--start-maximized",
        ],
        headers={
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        },
    )


def get_llm_strategy(
    website_config: Dict[str, Any], api_key: Optional[str] = None
) -> LLMExtractionStrategy:
    """
    Returns the configuration for the language model extraction strategy.

    Args:
        website_config (Dict[str, Any]): Website configuration containing extraction details
        api_key (Optional[str]): API key for LLM provider

    Returns:
        LLMExtractionStrategy: The settings for how to extract data using LLM.
    """
    # Create flexible schema based on website config
    schema = create_flexible_schema(
        required_keys=website_config.get("required_keys", []),
        item_type=website_config.get("item_type", "item"),
    )

    return LLMExtractionStrategy(
        provider="groq/llama-3.1-8b-instant",  # Using fastest, most efficient model
        api_token=api_key or os.getenv("GROQ_API_KEY"),
        schema=schema,
        extraction_type="schema",
        instruction=website_config.get(
            "extraction_instruction",
            "Extract all item information from the provided content.",
        )
        + " Focus only on the main product/item information and ignore navigation, ads, and promotional content.",
        input_format="markdown",
        verbose=True,
    )


async def check_no_results(
    crawler: AsyncWebCrawler,
    url: str,
    session_id: str,
    no_results_indicators: Optional[List[str]] = None,
) -> bool:
    """
    Checks if the "No Results Found" message is present on the page.

    Args:
        crawler (AsyncWebCrawler): The web crawler instance.
        url (str): The URL to check.
        session_id (str): The session identifier.
        no_results_indicators (Optional[List[str]]): Custom indicators for no results

    Returns:
        bool: True if "No Results Found" message is found, False otherwise.
    """
    if no_results_indicators is None:
        no_results_indicators = [
            "No Results Found",
            "No results",
            "Nothing found",
            "0 results",
            "Sonuç bulunamadı",  # Turkish
            "Hiçbir sonuç bulunamadı",  # Turkish
        ]

    try:
        # Add random delay to appear more human-like
        await asyncio.sleep(random.uniform(1, 3))

        # Fetch the page without any CSS selector or extraction strategy
        result = await crawler.arun(
            url=url,
            config=CrawlerRunConfig(
                cache_mode=CacheMode.BYPASS,
                session_id=session_id,
                page_timeout=60000,
                wait_until="domcontentloaded",
            ),
        )

        if result.success:
            content = result.cleaned_html.lower()
            for indicator in no_results_indicators:
                if indicator.lower() in content:
                    return True
        else:
            print(
                f"Error fetching page for 'No Results Found' check: {result.error_message}"
            )

    except Exception as e:
        print(f"Exception in check_no_results: {str(e)}")

    return False


async def test_website_accessibility(
    crawler: AsyncWebCrawler,
    url: str,
    session_id: str,
) -> Tuple[bool, str]:
    """
    Test if a website is accessible and not blocking the crawler.

    Args:
        crawler (AsyncWebCrawler): The web crawler instance
        url (str): URL to test
        session_id (str): Session identifier

    Returns:
        Tuple[bool, str]: (is_accessible, status_message)
    """
    try:
        result = await crawler.arun(
            url=url,
            config=CrawlerRunConfig(
                cache_mode=CacheMode.BYPASS,
                session_id=session_id,
                page_timeout=30000,
                wait_until="domcontentloaded",
            ),
        )

        if result.success:
            content = result.cleaned_html.lower()

            # Check for bot detection indicators
            bot_indicators = [
                "blocked",
                "captcha",
                "verify you are human",
                "robot",
                "bot detection",
                "cloudflare",
                "access denied",
                "forbidden",
                "doğrulama",
                "robot değilim",  # Turkish indicators
            ]

            if any(indicator in content for indicator in bot_indicators):
                return False, "Bot detection detected"

            return True, "Accessible"
        else:
            return False, f"Failed to load: {result.error_message}"

    except Exception as e:
        return False, f"Exception: {str(e)}"


async def fetch_and_process_page(
    crawler: AsyncWebCrawler,
    page_number: int,
    url: str,
    website_config: Dict[str, Any],
    llm_strategy: LLMExtractionStrategy,
    session_id: str,
    seen_items: Set[str],
) -> Tuple[List[dict], bool]:
    """
    Fetches and processes a single page of data for any website type.

    Args:
        crawler (AsyncWebCrawler): The web crawler instance.
        page_number (int): The page number to fetch.
        url (str): The complete URL to fetch.
        website_config (Dict[str, Any]): Website configuration.
        llm_strategy (LLMExtractionStrategy): The LLM extraction strategy.
        session_id (str): The session identifier.
        seen_items (Set[str]): Set of item identifiers that have already been seen.

    Returns:
        Tuple[List[dict], bool]:
            - List[dict]: A list of processed items from the page.
            - bool: A flag indicating if the "No Results Found" message was encountered.
    """
    print(f"Loading page {page_number} from {url}")

    try:
        # Add random delay to appear more human-like
        await asyncio.sleep(random.uniform(2, 5))

        # Check if "No Results Found" message is present
        no_results = await check_no_results(crawler, url, session_id)
        if no_results:
            return [], True  # No more results, signal to stop crawling

        # Fetch page content with the extraction strategy
        result = await crawler.arun(
            url=url,
            config=CrawlerRunConfig(
                cache_mode=CacheMode.BYPASS,
                extraction_strategy=llm_strategy,
                css_selector=website_config.get("css_selector", ""),
                session_id=session_id,
                page_timeout=60000,
                wait_until="domcontentloaded",
                word_count_threshold=800,  # Reduce content size further
                only_text=True,  # Extract only text content to reduce token count
                js_code=[
                    # Add JavaScript to make the browser appear more human-like
                    "window.navigator.webdriver = undefined;",
                    "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});",
                    "window.chrome = { runtime: {} };",
                    "Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});",
                ],
            ),
        )

        if not result.success:
            print(f"Error fetching page {page_number}: {result.error_message}")

            # If it's a navigation error, provide helpful feedback
            if "ERR_ABORTED" in str(result.error_message):
                print("Detected ERR_ABORTED. The website may be blocking the crawler.")
                print("Consider using different user agents or proxy rotation.")
            elif "rate_limit" in str(result.error_message).lower():
                print("Rate limit exceeded. Waiting longer before retry...")
                await asyncio.sleep(30)  # Wait 30 seconds for rate limit
            elif "'list' object has no attribute 'usage'" in str(result.error_message):
                print("LLM response format error. This is usually temporary.")

            # Add specific handling for rate limit errors
            if "rate_limit" in str(result.error_message).lower():
                print("⚠️ Rate limit reached. Waiting 30 seconds...")
                await asyncio.sleep(30)
                return [], False
            elif "usage" in str(result.error_message).lower():
                print("⚠️ API response format issue. Retrying with delay...")
                await asyncio.sleep(10)
                return [], False

            return [], False

        if not result.extracted_content:
            print(f"No content extracted from page {page_number}")
            return [], False

        # Parse extracted content
        try:
            extracted_data = json.loads(result.extracted_content)
        except json.JSONDecodeError as e:
            print(f"Failed to parse JSON from page {page_number}: {str(e)}")
            return [], False

        if not extracted_data:
            print(f"No items found on page {page_number}.")
            return [], False

        # Process items
        complete_items = []
        for item in extracted_data:
            # Clean up the item data
            if isinstance(item, dict):
                # Remove error keys if they're False
                if item.get("error") is False:
                    item.pop("error", None)

                # Add metadata
                item["source_website"] = website_config.get("item_type", "unknown")
                item["page_number"] = page_number

                # Check if item is complete
                if not is_complete_item(item, website_config.get("required_keys", [])):
                    continue

                # Create a unique identifier for the item
                item_id = get_item_identifier(item)

                if is_duplicate_item(item_id, seen_items):
                    print(f"Duplicate item '{item_id}' found. Skipping.")
                    continue

                # Add item to the list
                seen_items.add(item_id)
                complete_items.append(item)
                title = item.get("title", item.get("name", "Unknown"))
                # Truncate long titles for cleaner output
                if len(title) > 80:
                    title = title[:80] + "..."
                print(f"✅ Found: {title}")

        if not complete_items:
            print(f"No complete items found on page {page_number}.")
            return [], False

        print(f"Extracted {len(complete_items)} items from page {page_number}.")
        return complete_items, False  # Continue crawling

    except Exception as e:
        print(f"Exception in fetch_and_process_page for page {page_number}: {str(e)}")
        return [], False


def get_item_identifier(item: Dict[str, Any]) -> str:
    """
    Generate a unique identifier for an item to detect duplicates.

    Args:
        item (Dict[str, Any]): Item dictionary

    Returns:
        str: Unique identifier string
    """
    # Try different fields that could serve as unique identifiers
    for field in ["title", "name", "url", "product_url", "listing_url"]:
        if item.get(field):
            return str(item[field]).strip().lower()

    # Fallback to a combination of available fields
    identifier_parts = []
    for field in ["price", "location", "brand"]:
        if item.get(field):
            identifier_parts.append(str(item[field]).strip())

    return (
        " ".join(identifier_parts).lower() if identifier_parts else str(hash(str(item)))
    )


def create_scraping_session(
    website_key: str,
    search_term: str = "",
    custom_config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Create a scraping session configuration for a specific website.

    Args:
        website_key (str): Key for the website configuration
        search_term (str): Search term to use
        custom_config (Optional[Dict[str, Any]]): Custom configuration overrides

    Returns:
        Dict[str, Any]: Complete session configuration
    """
    config = ScraperConfig()

    try:
        website_config = config.get_config(website_key)
    except ValueError as e:
        print(f"Error: {str(e)}")
        print(f"Available configurations: {config.list_available_configs()}")
        raise

    # Apply custom configuration overrides
    if custom_config:
        website_config.update(custom_config)

    # Add search term if provided
    if search_term:
        website_config["search_term"] = search_term

    return {
        "website_key": website_key,
        "website_config": website_config,
        "config_manager": config,
        "session_id": f"{website_key}_{hash(search_term)}_{random.randint(1000, 9999)}",
    }


def validate_configuration(config: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Validate a website configuration.

    Args:
        config (Dict[str, Any]): Website configuration to validate

    Returns:
        Tuple[bool, List[str]]: (is_valid, list_of_errors)
    """
    errors = []
    required_fields = [
        "base_url",
        "css_selector",
        "required_keys",
        "extraction_instruction",
    ]

    for field in required_fields:
        if field not in config:
            errors.append(f"Missing required field: {field}")

    if config.get("base_url") and not config["base_url"].startswith(
        ("http://", "https://")
    ):
        errors.append("base_url must start with http:// or https://")

    if config.get("required_keys") and not isinstance(config["required_keys"], list):
        errors.append("required_keys must be a list")

    return len(errors) == 0, errors
