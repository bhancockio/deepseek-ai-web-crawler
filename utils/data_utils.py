# utils/data_utils.py - Generic Data Processing Utilities

import csv
import json
import os
from typing import List, Dict, Set, Any, Optional
from datetime import datetime


def is_complete_item(item: Dict[str, Any], required_keys: List[str]) -> bool:
    """
    Check if an item has all required fields with non-empty values.

    Args:
        item (Dict[str, Any]): The item dictionary to check
        required_keys (List[str]): List of required field names

    Returns:
        bool: True if the item is complete, False otherwise
    """
    if not required_keys:
        # If no required keys specified, check for basic fields
        basic_fields = ["title", "name", "price", "url"]
        return any(
            item.get(field) and str(item[field]).strip() not in ["", "N/A", "None"]
            for field in basic_fields
        )

    # Check that at least 50% of required fields are present and non-empty
    valid_fields = 0
    for key in required_keys:
        value = item.get(key)
        if value and str(value).strip() not in ["", "N/A", "None", "null"]:
            valid_fields += 1

    return valid_fields >= max(1, len(required_keys) * 0.5)


def is_duplicate_item(item_id: str, seen_items: Set[str]) -> bool:
    """
    Check if an item is a duplicate based on its identifier.

    Args:
        item_id (str): Unique identifier for the item
        seen_items (Set[str]): Set of previously seen item identifiers

    Returns:
        bool: True if the item is a duplicate, False otherwise
    """
    if not item_id or not item_id.strip():
        return False

    normalized_id = item_id.strip().lower()
    return normalized_id in seen_items


def normalize_item_data(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normalize and clean item data.

    Args:
        item (Dict[str, Any]): Raw item data

    Returns:
        Dict[str, Any]: Normalized item data
    """
    normalized = {}

    for key, value in item.items():
        if value is None:
            normalized[key] = "N/A"
        elif isinstance(value, str):
            # Clean up string values
            cleaned = value.strip()
            if cleaned.lower() in ["", "none", "null", "n/a", "-"]:
                normalized[key] = "N/A"
            else:
                normalized[key] = cleaned
        else:
            normalized[key] = str(value).strip()

    # Add timestamp if not present
    if "scraped_at" not in normalized:
        normalized["scraped_at"] = datetime.now().isoformat()

    return normalized


def save_items_to_csv(
    items: List[Dict[str, Any]],
    filename: str = "scraped_items.csv",
    normalize_data: bool = True,
) -> bool:
    """
    Save items to a CSV file.

    Args:
        items (List[Dict[str, Any]]): List of items to save
        filename (str): Name of the CSV file
        normalize_data (bool): Whether to normalize data before saving

    Returns:
        bool: True if successful, False otherwise
    """
    try:
        if not items:
            print("❌ No items to save to CSV")
            return False

        # Normalize data if requested
        if normalize_data:
            items = [normalize_item_data(item) for item in items]

        # Get all possible fieldnames from all items
        all_fieldnames = set()
        for item in items:
            all_fieldnames.update(item.keys())

        # Sort fieldnames for consistent output
        fieldnames = sorted(list(all_fieldnames))

        # Move common fields to the front
        priority_fields = [
            "title",
            "name",
            "price",
            "location",
            "brand",
            "rating",
            "reviews",
            "url",
            "image_url",
            "description",
            "source_website",
            "scraped_at",
        ]

        ordered_fieldnames = []
        for field in priority_fields:
            if field in fieldnames:
                ordered_fieldnames.append(field)
                fieldnames.remove(field)

        # Add remaining fields
        ordered_fieldnames.extend(fieldnames)

        # Write to CSV
        with open(filename, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=ordered_fieldnames)
            writer.writeheader()

            for item in items:
                # Ensure all fields are present
                row = {field: item.get(field, "N/A") for field in ordered_fieldnames}
                writer.writerow(row)

        print(f"✅ Successfully saved {len(items)} items to {filename}")
        return True

    except Exception as e:
        print(f"❌ Error saving items to CSV: {str(e)}")
        return False


def save_items_to_json(
    items: List[Dict[str, Any]],
    filename: str = "scraped_items.json",
    indent: int = 2,
) -> bool:
    """
    Save items to a JSON file.

    Args:
        items (List[Dict[str, Any]]): List of items to save
        filename (str): Name of the JSON file
        indent (int): JSON indentation level

    Returns:
        bool: True if successful, False otherwise
    """
    try:
        if not items:
            print("❌ No items to save to JSON")
            return False

        with open(filename, "w", encoding="utf-8") as jsonfile:
            json.dump(items, jsonfile, indent=indent, ensure_ascii=False)

        print(f"✅ Successfully saved {len(items)} items to {filename}")
        return True

    except Exception as e:
        print(f"❌ Error saving items to JSON: {str(e)}")
        return False


def load_items_from_json(filename: str) -> Optional[List[Dict[str, Any]]]:
    """
    Load items from a JSON file.

    Args:
        filename (str): Name of the JSON file

    Returns:
        Optional[List[Dict[str, Any]]]: List of loaded items or None if failed
    """
    try:
        if not os.path.exists(filename):
            print(f"❌ File {filename} does not exist")
            return None

        with open(filename, "r", encoding="utf-8") as jsonfile:
            items = json.load(jsonfile)

        print(f"✅ Successfully loaded {len(items)} items from {filename}")
        return items

    except Exception as e:
        print(f"❌ Error loading items from JSON: {str(e)}")
        return None


def merge_item_datasets(datasets: List[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    """
    Merge multiple item datasets while removing duplicates.

    Args:
        datasets (List[List[Dict[str, Any]]]): List of item datasets to merge

    Returns:
        List[Dict[str, Any]]: Merged dataset with duplicates removed
    """
    merged_items = []
    seen_identifiers = set()

    for dataset in datasets:
        for item in dataset:
            # Create identifier for duplicate detection
            identifier = create_item_identifier(item)

            if not is_duplicate_item(identifier, seen_identifiers):
                merged_items.append(item)
                seen_identifiers.add(identifier.lower())

    print(
        f"✅ Merged datasets: {len(merged_items)} unique items from {len(datasets)} datasets"
    )
    return merged_items


def create_item_identifier(item: Dict[str, Any]) -> str:
    """
    Create a unique identifier for an item.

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
    for field in ["price", "location", "brand", "description"]:
        if item.get(field) and len(str(item[field]).strip()) > 0:
            identifier_parts.append(str(item[field]).strip()[:50])  # Limit length

    return (
        " ".join(identifier_parts).lower() if identifier_parts else str(hash(str(item)))
    )


def filter_items_by_criteria(
    items: List[Dict[str, Any]], criteria: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Filter items based on specified criteria.

    Args:
        items (List[Dict[str, Any]]): List of items to filter
        criteria (Dict[str, Any]): Filter criteria (field: value pairs)

    Returns:
        List[Dict[str, Any]]: Filtered items
    """
    filtered_items = []

    for item in items:
        matches_criteria = True

        for field, expected_value in criteria.items():
            item_value = item.get(field)

            if item_value is None:
                matches_criteria = False
                break

            # Handle different comparison types
            if isinstance(expected_value, str):
                if expected_value.lower() not in str(item_value).lower():
                    matches_criteria = False
                    break
            elif isinstance(expected_value, (int, float)):
                try:
                    if float(item_value) != expected_value:
                        matches_criteria = False
                        break
                except (ValueError, TypeError):
                    matches_criteria = False
                    break
            elif item_value != expected_value:
                matches_criteria = False
                break

        if matches_criteria:
            filtered_items.append(item)

    print(
        f"✅ Filtered {len(items)} items to {len(filtered_items)} items matching criteria"
    )
    return filtered_items


def get_items_summary(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Generate a summary of the scraped items.

    Args:
        items (List[Dict[str, Any]]): List of items to analyze

    Returns:
        Dict[str, Any]: Summary statistics
    """
    if not items:
        return {"total_items": 0, "message": "No items to analyze"}

    summary = {
        "total_items": len(items),
        "unique_fields": set(),
        "source_websites": {},
        "items_with_prices": 0,
        "items_with_images": 0,
        "items_with_ratings": 0,
        "sample_items": items[:3],
    }

    for item in items:
        # Collect unique fields
        summary["unique_fields"].update(item.keys())

        # Count source websites
        source = item.get("source_website", "unknown")
        summary["source_websites"][source] = (
            summary["source_websites"].get(source, 0) + 1
        )

        # Count items with specific attributes
        if item.get("price") and str(item["price"]).strip() not in ["N/A", "", "None"]:
            summary["items_with_prices"] += 1

        if item.get("image_url") and str(item["image_url"]).strip() not in [
            "N/A",
            "",
            "None",
        ]:
            summary["items_with_images"] += 1

        if item.get("rating") and str(item["rating"]).strip() not in [
            "N/A",
            "",
            "None",
        ]:
            summary["items_with_ratings"] += 1

    summary["unique_fields"] = sorted(list(summary["unique_fields"]))

    return summary


def print_items_summary(items: List[Dict[str, Any]]):
    """
    Print a formatted summary of the scraped items.

    Args:
        items (List[Dict[str, Any]]): List of items to summarize
    """
    summary = get_items_summary(items)

    print("\n" + "=" * 60)
    print("📊 SCRAPED ITEMS SUMMARY")
    print("=" * 60)

    if summary["total_items"] == 0:
        print("❌ No items found")
        return

    print(f"Total items: {summary['total_items']}")
    print(f"Items with prices: {summary['items_with_prices']}")
    print(f"Items with images: {summary['items_with_images']}")
    print(f"Items with ratings: {summary['items_with_ratings']}")

    print(f"\nSource websites:")
    for website, count in summary["source_websites"].items():
        print(f"  • {website}: {count} items")

    print(f"\nAvailable fields: {', '.join(summary['unique_fields'])}")

    print(f"\nSample items:")
    for i, item in enumerate(summary["sample_items"], 1):
        title = item.get("title", item.get("name", "Unknown"))
        price = item.get("price", "N/A")
        source = item.get("source_website", "Unknown")
        print(f"{i}. {title} - {price} ({source})")

    print("=" * 60)


# Legacy functions for backward compatibility with venue scraper
def is_complete_venue(venue: Dict[str, Any], required_keys: List[str]) -> bool:
    """Legacy function for venue compatibility."""
    return is_complete_item(venue, required_keys)


def is_duplicate_venue(venue_name: str, seen_names: Set[str]) -> bool:
    """Legacy function for venue compatibility."""
    return is_duplicate_item(venue_name, seen_names)


def save_venues_to_csv(venues: List[Dict[str, Any]], filename: str = "venues.csv"):
    """Legacy function for venue compatibility."""
    return save_items_to_csv(venues, filename)
