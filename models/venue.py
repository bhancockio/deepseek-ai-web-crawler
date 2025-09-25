# models/venue.py - Generic Data Models for Web Scraping

from pydantic import BaseModel, Field
from typing import Optional, Any, Dict, List
from datetime import datetime


class BaseItem(BaseModel):
    """
    Base model for all scraped items with common fields.
    """

    title: Optional[str] = Field(None, description="Title or name of the item")
    price: Optional[str] = Field(None, description="Price information")
    url: Optional[str] = Field(None, description="URL link to the item")
    image_url: Optional[str] = Field(None, description="Image URL")
    description: Optional[str] = Field(None, description="Description of the item")
    source_website: Optional[str] = Field(None, description="Source website")
    scraped_at: Optional[str] = Field(
        default_factory=lambda: datetime.now().isoformat(),
        description="Timestamp when scraped",
    )
    additional_data: Optional[Dict[str, Any]] = Field(
        default_factory=dict, description="Additional custom fields"
    )


class Venue(BaseItem):
    """
    Data model for wedding venues and event locations.
    """

    name: Optional[str] = Field(None, description="Name of the venue")
    location: Optional[str] = Field(None, description="Location or address")
    capacity: Optional[str] = Field(None, description="Maximum guest capacity")
    rating: Optional[str] = Field(None, description="Rating score")
    reviews: Optional[str] = Field(None, description="Number of reviews")

    # Map base fields for compatibility
    def __init__(self, **data):
        # Map venue-specific fields to base fields
        if "name" in data and "title" not in data:
            data["title"] = data["name"]
        super().__init__(**data)


class Product(BaseItem):
    """
    Data model for e-commerce products.
    """

    brand: Optional[str] = Field(None, description="Brand name")
    rating: Optional[str] = Field(None, description="Product rating")
    reviews: Optional[str] = Field(None, description="Number of reviews")
    discount_price: Optional[str] = Field(None, description="Discounted price")
    original_price: Optional[str] = Field(
        None, description="Original price before discount"
    )
    availability: Optional[str] = Field(None, description="Stock availability")
    seller: Optional[str] = Field(None, description="Seller information")
    shipping: Optional[str] = Field(None, description="Shipping information")
    category: Optional[str] = Field(None, description="Product category")


class Listing(BaseItem):
    """
    Data model for classified ads and listings.
    """

    location: Optional[str] = Field(None, description="Location of the listing")
    date_posted: Optional[str] = Field(None, description="Date when posted")
    condition: Optional[str] = Field(None, description="Item condition")
    seller_name: Optional[str] = Field(None, description="Seller name")
    contact_info: Optional[str] = Field(None, description="Contact information")
    listing_type: Optional[str] = Field(None, description="Type of listing")


class GenericItem(BaseItem):
    """
    Generic data model that can adapt to any website structure.
    """

    pass


# Model registry for easy access
MODEL_REGISTRY = {
    "venue": Venue,
    "product": Product,
    "listing": Listing,
    "item": GenericItem,
    "generic": GenericItem,
}


def get_model_for_type(item_type: str) -> BaseModel:
    """
    Get the appropriate Pydantic model for an item type.

    Args:
        item_type (str): Type of item (venue, product, listing, etc.)

    Returns:
        BaseModel: Pydantic model class
    """
    return MODEL_REGISTRY.get(item_type.lower(), GenericItem)


def create_flexible_schema(
    required_keys: List[str], item_type: str = "item"
) -> Dict[str, Any]:
    """
    Create a flexible JSON schema based on required keys and item type.

    Args:
        required_keys (List[str]): List of required field names
        item_type (str): Type of item to determine base schema

    Returns:
        Dict[str, Any]: JSON schema for LLM extraction
    """
    # Base schema structure
    base_properties = {
        "title": {"type": "string", "description": "Title or name of the item"},
        "price": {"type": "string", "description": "Price information"},
        "url": {"type": "string", "description": "URL link to the item"},
        "image_url": {"type": "string", "description": "Image URL"},
        "description": {"type": "string", "description": "Description of the item"},
    }

    # Type-specific properties
    type_properties = {
        "venue": {
            "name": {"type": "string", "description": "Name of the venue"},
            "location": {"type": "string", "description": "Location or address"},
            "capacity": {"type": "string", "description": "Maximum guest capacity"},
            "rating": {"type": "string", "description": "Rating score"},
            "reviews": {"type": "string", "description": "Number of reviews"},
        },
        "product": {
            "brand": {"type": "string", "description": "Brand name"},
            "rating": {"type": "string", "description": "Product rating"},
            "reviews": {"type": "string", "description": "Number of reviews"},
            "discount_price": {"type": "string", "description": "Discounted price"},
            "availability": {"type": "string", "description": "Stock availability"},
            "category": {"type": "string", "description": "Product category"},
        },
        "listing": {
            "location": {"type": "string", "description": "Location of the listing"},
            "date_posted": {"type": "string", "description": "Date when posted"},
            "condition": {"type": "string", "description": "Item condition"},
            "seller_name": {"type": "string", "description": "Seller name"},
            "listing_type": {"type": "string", "description": "Type of listing"},
        },
    }

    # Combine base and type-specific properties
    properties = base_properties.copy()
    if item_type in type_properties:
        properties.update(type_properties[item_type])

    # Add any custom required keys that aren't in standard properties
    for key in required_keys:
        if key not in properties:
            properties[key] = {"type": "string", "description": f"Custom field: {key}"}

    # Create the schema
    schema = {
        "type": "array",
        "items": {
            "type": "object",
            "properties": properties,
            "required": [key for key in required_keys if key in properties][
                :3
            ],  # Limit required fields
        },
    }

    return schema


# Legacy support for existing venue model
def model_json_schema():
    """
    Legacy function to support existing venue scraper.
    """
    return Venue.model_json_schema()
