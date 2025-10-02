# apps/api/app/product_extractor.py
import re
import logging
from typing import Dict, Any, Optional
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

class ProductExtractor:
    """Extract product information from HTML using heuristics"""
    
    def extract_from_html(self, page_url: str, page_html: str) -> Dict[str, Any]:
        """Extract product information from HTML"""
        try:
            soup = BeautifulSoup(page_html, 'html.parser')
            
            # Determine merchant from URL first
            merchant = self._extract_merchant(page_url)
            
            if merchant == "eBay":
                return self._extract_ebay_product(soup, page_url)
            elif merchant == "Craigslist":
                return self._extract_craigslist_product(soup, page_url)
            else:
                # Fallback to generic extraction
                return self._extract_generic_product(soup, page_url, merchant)
            
        except Exception as e:
            logger.error(f"Error extracting product info: {e}")
            return self._get_fallback_product(page_url)
    
    def _extract_ebay_product(self, soup: BeautifulSoup, page_url: str) -> Dict[str, Any]:
        """Extract product information from eBay product page using BeautifulSoup's intelligent parsing"""
        
        # Let BeautifulSoup find the most relevant content naturally
        page_text = soup.get_text()
        
        # Use BeautifulSoup's find methods to locate meaningful content
        title = self._find_product_title(soup)
        price_info = self._find_price_information(soup, page_text)
        condition_info = self._find_condition_information(soup, page_text)
        shipping_info = self._find_shipping_information(soup, page_text)
        
        # If we get a bad title (contains "Price:" or other non-title content), try fallback
        if title == "Unknown Product" or "Price:" in title or "Shipping:" in title or "Condition:" in title:
            title = self._extract_title_from_page_text(page_text)
        
        # If we get a bad price (too low, likely shipping cost), try fallback
        if price_info["price_cents"] == 99900 or price_info["price_cents"] < 1000:
            price_info = self._extract_price_from_page_text(page_text)
        
        # Extract brand and model from title
        brand, model = self._extract_brand_model(title)
        
        # Extract basic attributes from the content we found
        attrs = self._extract_attributes_from_content(page_text, title)
        
        return {
            "title": title,
            "brand": brand,
            "model": model,
            "attrs": attrs,
            "price_cents": price_info["price_cents"],
            "shipping_cents": shipping_info["shipping_cents"],
            "condition": condition_info["condition"],
            "merchant": "eBay",
            "url": page_url,
            "raw_content": {
                "title": title,
                "price_text": price_info["price_text"],
                "condition_text": condition_info["condition_text"],
                "shipping_text": shipping_info["shipping_text"],
                "page_snippet": page_text[:1000]  # First 1000 chars for LLM context
            }
        }
    
    def _find_product_title(self, soup: BeautifulSoup) -> str:
        """Use BeautifulSoup to intelligently find the product title"""
        # First, remove script and style elements to avoid JavaScript interference
        for script in soup(["script", "style", "noscript", "meta"]):
            script.decompose()
        
        # Try specific eBay selectors first (expanded list)
        ebay_selectors = [
            'h1[id*="title"]',
            'h1[data-testid*="title"]', 
            'h1.x-title-label-lbl',
            'h1[class*="title"]',
            '.x-title-label-lbl',
            '[data-testid="x-title-label-lbl"]',
            'h1[id="x-title-label-lbl"]',
            'h1[data-testid="x-title-label-lbl"]',
            '.x-title-label-lbl h1',
            'h1[class*="x-title"]',
            '.x-title-label-lbl span',
            '.x-title-label-lbl div',
            # More generic selectors for different eBay layouts
            'h1[class*="itemTitle"]',
            '.itemTitle',
            '.itemTitle h1',
            '.itemTitle span',
            # Look for any h1 that might contain the title
            'h1'
        ]
        
        for selector in ebay_selectors:
            element = soup.select_one(selector)
            if element:
                text = element.get_text().strip()
                if len(text) > 5 and len(text) < 200:
                    # Additional filtering for eBay-specific content
                    if not any(word in text.lower() for word in ['ebay', 'welcome', 'sign in', 'cart', 'account', 'help', 'search', 'seo', 'metadata', 'navigation', 'menu']):
                        return text
        
        # Look for headings that contain product information
        headings = soup.find_all(['h1', 'h2', 'h3'])
        
        for heading in headings:
            text = heading.get_text().strip()
            # Filter out JavaScript, navigation, and meta content
            if (len(text) > 10 and len(text) < 200 and 
                not any(word in text.lower() for word in ['ebay', 'welcome', 'sign in', 'cart', 'account', 'help', 'search', 'seo', 'metadata', 'navigation', 'menu']) and
                not text.startswith('$') and  # Avoid JavaScript variables
                not '=' in text and  # Avoid JavaScript assignments
                not 'function' in text.lower() and  # Avoid JavaScript functions
                not 'var ' in text.lower() and  # Avoid JavaScript variables
                not text.startswith('SEO') and  # Avoid SEO metadata
                not text.startswith('META')):  # Avoid meta tags
                return text
        
        # Fallback: look for any text that seems like a product title
        # Find elements with text that looks like product names
        for element in soup.find_all(text=True):
            text = element.strip()
            if (len(text) > 15 and len(text) < 150 and 
                not any(word in text.lower() for word in ['ebay', 'welcome', 'sign in', 'cart', 'shopping', 'account', 'help', 'search', 'navigation', 'seo', 'metadata', 'menu']) and
                not text.startswith('$') and  # Avoid JavaScript variables
                not '=' in text and  # Avoid JavaScript assignments
                not 'function' in text.lower() and  # Avoid JavaScript functions
                not 'var ' in text.lower() and  # Avoid JavaScript variables
                not text.startswith('SEO') and  # Avoid SEO metadata
                not text.startswith('META')):  # Avoid meta tags
                return text
        
        return "Unknown Product"
    
    def _extract_title_from_page_text(self, page_text: str) -> str:
        """Fallback method to extract title from page text using regex patterns"""
        # Look for patterns that might indicate a product title
        # eBay often has titles in the format "Brand Model Description | eBay"
        title_patterns = [
            r'([^|]+)\s*\|\s*eBay',  # "Product Title | eBay"
            r'([^|]+)\s*\|\s*ebay',  # "Product Title | ebay"
            r'([A-Z][^|]{10,100})\s*\|\s*eBay',  # Capitalized titles
        ]
        
        for pattern in title_patterns:
            matches = re.findall(pattern, page_text)
            for match in matches:
                title = match.strip()
                if (len(title) > 10 and len(title) < 200 and 
                    not any(word in title.lower() for word in ['ebay', 'welcome', 'sign in', 'cart', 'account', 'help', 'search', 'seo', 'metadata', 'navigation', 'menu', 'price:', 'shipping:', 'condition:'])):
                    return title
        
        # Look for any long text that might be a product title
        words = page_text.split()
        for i, word in enumerate(words):
            if len(word) > 5 and word[0].isupper():
                # Try to build a title from consecutive capitalized words
                title_words = [word]
                for j in range(i+1, min(i+10, len(words))):
                    next_word = words[j]
                    if (len(next_word) > 2 and 
                        (next_word[0].isupper() or next_word.isdigit()) and
                        not any(bad_word in next_word.lower() for bad_word in ['ebay', 'welcome', 'sign', 'cart', 'account', 'help', 'search', 'price:', 'shipping:', 'condition:'])):
                        title_words.append(next_word)
                    else:
                        break
                
                if len(title_words) >= 3:
                    title = " ".join(title_words)
                    if len(title) > 15 and len(title) < 150:
                        return title
        
        return "Unknown Product"
    
    def _extract_price_from_page_text(self, page_text: str) -> Dict[str, Any]:
        """Fallback method to extract price from page text using regex patterns"""
        # Look for price patterns in the text, prioritizing main product price over shipping
        price_patterns = [
            r'Price:\s*\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # "Price: $1,234.56"
            r'Price:\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # "Price:$1,234.56" (no space)
            r'Cost:\s*\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # "Cost: $1,234.56"
            r'Buy\s+it\s+now:\s*\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # "Buy it now: $1,234.56"
            r'Current\s+price:\s*\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # "Current price: $1,234.56"
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # $1,234.56 (general)
        ]
        
        prices_found = []
        price_text = ""
        
        for pattern in price_patterns:
            matches = re.findall(pattern, page_text)
            for match in matches:
                try:
                    price_float = float(match.replace(',', ''))
                    if 5 <= price_float <= 50000:  # Reasonable price range
                        prices_found.append(price_float)
                        if not price_text:
                            price_text = f"${price_float:.2f}"
                except ValueError:
                    continue
        
        # Parse the price - prioritize larger prices (likely main product price)
        price_cents = 99900  # Default
        if prices_found:
            # Sort prices and take the largest one (likely the main product price)
            sorted_prices = sorted(prices_found, reverse=True)
            main_price = sorted_prices[0]
            price_cents = int(main_price * 100)
            price_text = f"${main_price:.2f}"
        
        return {
            "price_cents": price_cents,
            "price_text": price_text
        }
    
    def _find_price_information(self, soup: BeautifulSoup, page_text: str) -> Dict[str, Any]:
        """Use BeautifulSoup to find price information"""
        # Try specific eBay price selectors first (expanded list)
        ebay_price_selectors = [
            '.x-price-primary',
            '.x-price-primary span',
            '.notranslate',
            '[data-testid*="price"]',
            '.u-flL.condText',
            '.notranslate.condText',
            # More eBay price selectors
            '.x-price-primary .ux-textspans',
            '.x-price-primary .notranslate',
            '.x-price-primary span.ux-textspans',
            '.x-price-primary span.notranslate',
            # Generic price selectors
            '.price',
            '.price-current',
            '.price-current .notranslate',
            '.price-current span',
            # Look for any element with price-like classes
            '[class*="price"]',
            '[class*="Price"]',
            '[class*="cost"]',
            '[class*="Cost"]'
        ]
        
        for selector in ebay_price_selectors:
            element = soup.select_one(selector)
            if element:
                text = element.get_text().strip()
                # Extract price from text
                price_match = re.search(r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)', text)
                if price_match:
                    try:
                        price_float = float(price_match.group(1).replace(',', ''))
                        if 5 <= price_float <= 50000:  # Reasonable price range
                            return {
                                "price_cents": int(price_float * 100),
                                "price_text": f"${price_float:.2f}"
                            }
                    except ValueError:
                        continue
        
        # Fallback: Clean the page text by removing JavaScript and other noise
        clean_text = re.sub(r'<script.*?</script>', '', page_text, flags=re.DOTALL)
        clean_text = re.sub(r'<style.*?</style>', '', clean_text, flags=re.DOTALL)
        
        # Look for price patterns in the cleaned text
        price_patterns = [
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # $1,234.56
            r'\$(\d+(?:\.\d{2})?)',  # $123.45
            r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*USD',  # 1,234.56 USD
        ]
        
        prices_found = []
        price_text = ""
        
        for pattern in price_patterns:
            matches = re.findall(pattern, clean_text)
            for match in matches:
                try:
                    price_float = float(match.replace(',', ''))
                    if 5 <= price_float <= 50000:  # Reasonable price range
                        prices_found.append(price_float)
                        if not price_text:
                            price_text = f"${price_float:.2f}"
                except ValueError:
                    continue
        
        # Parse the price
        price_cents = 99900  # Default
        if prices_found:
            # Take the most common price (likely the main product price)
            price_counts = {}
            for price in prices_found:
                price_counts[price] = price_counts.get(price, 0) + 1
            
            most_common_price = max(price_counts, key=price_counts.get)
            price_cents = int(most_common_price * 100)
            price_text = f"${most_common_price:.2f}"
        
        return {
            "price_cents": price_cents,
            "price_text": price_text
        }
    
    def _find_condition_information(self, soup: BeautifulSoup, page_text: str) -> Dict[str, Any]:
        """Use BeautifulSoup to find condition information"""
        page_text_lower = page_text.lower()
        
        condition_text = ""
        condition = "used"  # Default
        
        # Look for condition-related text
        condition_keywords = {
            "new": ["new", "brand new", "sealed", "unopened"],
            "used": ["used", "pre-owned", "second hand", "good condition"],
            "refurbished": ["refurbished", "reconditioned", "renewed"]
        }
        
        for cond_type, keywords in condition_keywords.items():
            for keyword in keywords:
                if keyword in page_text_lower:
                    condition = cond_type
                    condition_text = keyword
                    break
            if condition_text:
                break
        
        return {
            "condition": condition,
            "condition_text": condition_text
        }
    
    def _find_shipping_information(self, soup: BeautifulSoup, page_text: str) -> Dict[str, Any]:
        """Use BeautifulSoup to find shipping information"""
        page_text_lower = page_text.lower()
        
        shipping_text = ""
        shipping_cents = 0
        
        if 'free shipping' in page_text_lower:
            shipping_text = "Free shipping"
            shipping_cents = 0
        else:
            # Look for shipping cost patterns
            shipping_patterns = [
                r'shipping:\s*\$(\d+(?:\.\d{2})?)',
                r'shipping\s*cost:\s*\$(\d+(?:\.\d{2})?)',
                r'\$(\d+(?:\.\d{2})?)\s*shipping',
            ]
            
            for pattern in shipping_patterns:
                matches = re.findall(pattern, page_text_lower)
                if matches:
                    try:
                        shipping_cost = float(matches[0])
                        shipping_cents = int(shipping_cost * 100)
                        shipping_text = f"${shipping_cost:.2f} shipping"
                        break
                    except ValueError:
                        continue
        
        return {
            "shipping_cents": shipping_cents,
            "shipping_text": shipping_text
        }
    
    def _extract_attributes_from_content(self, page_text: str, title: str) -> Dict[str, str]:
        """Extract attributes from the content we found"""
        attrs = {}
        
        # Combine title and page text for attribute extraction
        text_to_search = f"{title} {page_text}".lower()
        
        # RAM
        ram_match = re.search(r'(\d+)\s*gb\s*ram', text_to_search)
        if ram_match:
            attrs["ram"] = f"{ram_match.group(1)}GB"
        
        # Storage
        storage_match = re.search(r'(\d+)\s*gb\s*storage', text_to_search)
        if storage_match:
            attrs["storage"] = f"{storage_match.group(1)}GB"
        
        # Screen size
        screen_match = re.search(r'(\d+(?:\.\d+)?)\s*inch', text_to_search)
        if screen_match:
            attrs["screen_size"] = f"{screen_match.group(1)}\""
        
        # Color
        colors = ["black", "white", "silver", "gold", "blue", "red", "green", "pink", "purple"]
        for color in colors:
            if color in text_to_search:
                attrs["color"] = color.title()
                break
        
        return attrs
    
    def _extract_title_from_text(self, soup: BeautifulSoup, page_text: str) -> str:
        """Extract product title using BeautifulSoup's text-based search"""
        # Look for the most prominent text that looks like a product title
        # Usually the largest text on the page that's not navigation/meta
        
        # First try to find h1 tags (most common for product titles)
        h1_tags = soup.find_all('h1')
        for h1 in h1_tags:
            title_text = h1.get_text().strip()
            if (len(title_text) > 10 and len(title_text) < 200 and 
                not title_text.lower().startswith(('ebay', 'welcome', 'sign in', 'cart'))):
                return title_text
        
        # Try h2 tags
        h2_tags = soup.find_all('h2')
        for h2 in h2_tags:
            title_text = h2.get_text().strip()
            if (len(title_text) > 10 and len(title_text) < 200 and 
                not title_text.lower().startswith(('ebay', 'welcome', 'sign in', 'cart'))):
                return title_text
        
        # Fallback: look for text that appears to be a product title
        # Find text that's reasonably long and doesn't contain common non-product words
        lines = page_text.split('\n')
        for line in lines:
            line = line.strip()
            if (len(line) > 15 and len(line) < 150 and 
                not any(word in line.lower() for word in ['ebay', 'welcome', 'sign in', 'cart', 'shopping', 'account', 'help'])):
                return line
        
        return "Unknown Product"
    
    def _extract_price_from_text(self, page_text: str) -> int:
        """Extract price using regex patterns on page text"""
        # Look for price patterns in the text
        price_patterns = [
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',  # $1,234.56
            r'\$(\d+(?:\.\d{2})?)',  # $123.45
            r'(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*USD',  # 1,234.56 USD
            r'Price:\s*\$(\d+(?:,\d{3})*(?:\.\d{2})?)',  # Price: $123.45
            r'Buy\s*it\s*now\s*\$(\d+(?:,\d{3})*(?:\.\d{2})?)',  # Buy it now $123.45
        ]
        
        all_prices = []
        for pattern in price_patterns:
            matches = re.findall(pattern, page_text, re.IGNORECASE)
            for match in matches:
                try:
                    price_float = float(match.replace(',', ''))
                    if 5 <= price_float <= 50000:  # Reasonable price range
                        all_prices.append(price_float)
                except ValueError:
                    continue
        
        if all_prices:
            # Return the most common price (likely the main product price)
            # If there's a tie, return the largest reasonable price
            price_counts = {}
            for price in all_prices:
                price_counts[price] = price_counts.get(price, 0) + 1
            
            # Get the most frequent price
            most_common_price = max(price_counts, key=price_counts.get)
            return int(most_common_price * 100)
        
        return 99900  # Default fallback
    
    def _extract_condition_from_text(self, page_text: str) -> str:
        """Extract condition from page text"""
        page_text_lower = page_text.lower()
        
        if any(word in page_text_lower for word in ['new', 'brand new', 'sealed']):
            return "new"
        elif any(word in page_text_lower for word in ['used', 'pre-owned', 'second hand']):
            return "used"
        elif any(word in page_text_lower for word in ['refurbished', 'reconditioned']):
            return "refurbished"
        else:
            return "used"  # Default for eBay
    
    def _extract_shipping_from_text(self, page_text: str) -> int:
        """Extract shipping cost from page text"""
        page_text_lower = page_text.lower()
        
        if 'free shipping' in page_text_lower:
            return 0
        
        # Look for shipping cost patterns
        shipping_patterns = [
            r'shipping:\s*\$(\d+(?:\.\d{2})?)',
            r'shipping\s*cost:\s*\$(\d+(?:\.\d{2})?)',
            r'\$(\d+(?:\.\d{2})?)\s*shipping',
        ]
        
        for pattern in shipping_patterns:
            matches = re.findall(pattern, page_text_lower)
            if matches:
                try:
                    shipping_cost = float(matches[0])
                    return int(shipping_cost * 100)
                except ValueError:
                    continue
        
        return 0  # Default to free shipping
    
    def _extract_attributes_from_text(self, page_text: str, title: str) -> Dict[str, str]:
        """Extract attributes from page text and title"""
        attrs = {}
        
        # Extract common specs from title and page text
        text_to_search = f"{title} {page_text}".lower()
        
        # RAM
        ram_match = re.search(r'(\d+)\s*gb\s*ram', text_to_search)
        if ram_match:
            attrs["ram"] = f"{ram_match.group(1)}GB"
        
        # Storage
        storage_match = re.search(r'(\d+)\s*gb\s*storage', text_to_search)
        if storage_match:
            attrs["storage"] = f"{storage_match.group(1)}GB"
        
        # Screen size
        screen_match = re.search(r'(\d+(?:\.\d+)?)\s*inch', text_to_search)
        if screen_match:
            attrs["screen_size"] = f"{screen_match.group(1)}\""
        
        # Color
        colors = ["black", "white", "silver", "gold", "blue", "red", "green", "pink", "purple"]
        for color in colors:
            if color in text_to_search:
                attrs["color"] = color.title()
                break
        
        return attrs
    
    def _extract_craigslist_product(self, soup: BeautifulSoup, page_url: str) -> Dict[str, Any]:
        """Extract product information from Craigslist post"""
        # Extract title - Craigslist uses h2 with class="postingtitle"
        title_element = soup.find('h2', class_='postingtitle')
        title = title_element.get_text().strip() if title_element else "Unknown Product"
        
        # Extract price from title (Craigslist often puts price in title)
        price_cents = self._parse_price_to_cents(title)
        
        # Extract brand and model from title
        brand, model = self._extract_brand_model(title)
        
        # Extract condition - Craigslist posts are usually used
        condition = "used"
        
        # Extract basic attributes
        attrs = self._extract_attributes(soup, title)
        
        return {
            "title": title,
            "brand": brand,
            "model": model,
            "attrs": attrs,
            "price_cents": price_cents,
            "shipping_cents": 0,  # Craigslist is usually local pickup
            "condition": condition,
            "merchant": "Craigslist",
            "url": page_url
        }
    
    def _extract_generic_product(self, soup: BeautifulSoup, page_url: str, merchant: str) -> Dict[str, Any]:
        """Generic product extraction for unknown sites"""
        title = self._extract_title(soup)
        price_cents = self._extract_price(soup)
        brand, model = self._extract_brand_model(title)
        attrs = self._extract_attributes(soup, title)
        
        return {
            "title": title,
            "brand": brand,
            "model": model,
            "attrs": attrs,
            "price_cents": price_cents,
            "shipping_cents": 0,
            "condition": "new",
            "merchant": merchant,
            "url": page_url
        }
    
    def _parse_price_to_cents(self, price_text: str) -> int:
        """Parse price text to cents"""
        # Remove common currency symbols and text
        price_text = price_text.replace('$', '').replace('USD', '').replace('EUR', '').replace(',', '')
        
        # Extract number with optional decimal - look for the largest number
        price_matches = re.findall(r'(\d+(?:\.\d{2})?)', price_text)
        if price_matches:
            # Take the largest number found (likely the main price)
            largest_price = 0
            for match in price_matches:
                try:
                    price_float = float(match)
                    if price_float > largest_price and 1 <= price_float <= 50000:
                        largest_price = price_float
                except ValueError:
                    pass
            
            if largest_price > 0:
                return int(largest_price * 100)
        
        return 99900  # Default fallback
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract product title using various selectors"""
        title_selectors = [
            # Amazon specific - more comprehensive
            '#productTitle',
            '[data-automation-id="product-title"]',
            '.product-title',
            'h1[data-testid="product-title"]',
            'h1[data-automation-id="product-title"]',
            '.a-size-large.product-title-word-break',
            '.a-size-large',
            'h1.a-size-large',
            
            # Best Buy specific
            '[data-testid="product-title"]',
            '.product-title',
            '.product-name',
            '[data-testid="product-name"]',
            'h1[data-testid="product-title"]',
            
            # Generic selectors
            'h1.product-title',
            'h1[class*="product"]',
            'h1[class*="title"]',
            '.product-name',
            '.product-title',
            'h1',
            'title'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element:
                title = element.get_text().strip()
                # Better filtering for valid titles
                if (title and len(title) > 5 and 
                    not title.lower().startswith(('amazon.com', 'best buy', 'official online store', 'welcome to')) and
                    not title.lower().endswith(('amazon.com', 'best buy')) and
                    len(title) < 200):  # Reasonable title length
                    return title
        
        return "Unknown Product"
    
    def _extract_price(self, soup: BeautifulSoup) -> int:
        """Extract price in cents"""
        # Look for price patterns
        price_patterns = [
            r'\$(\d+(?:,\d{3})*(?:\.\d{2})?)',  # $123.45 or $1,234.56
            r'(\d+(?:,\d{3})*(?:\.\d{2})?)\s*dollars?',  # 123.45 dollars
        ]
        
        # Common price selectors - prioritize more specific ones
        price_selectors = [
            # Amazon specific - more comprehensive
            '.a-price-whole',
            '.a-price .a-offscreen',
            '#price_inside_buybox',
            '.a-price-range',
            '[data-automation-id="product-price"]',
            '.a-price.a-text-price',
            '.a-price.a-size-medium',
            '.a-price-current',
            '.a-price.a-align-bottom',
            
            # Best Buy specific
            '[data-testid="customer-price"]',
            '.priceView-customer-price',
            '.priceView-hero-price',
            '[data-testid="product-price"]',
            
            # Generic selectors
            '.current-price',
            '.sale-price',
            '.regular-price',
            '.price',
            '[class*="price"]',
            '[data-testid*="price"]'
        ]
        
        for selector in price_selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text()
                for pattern in price_patterns:
                    match = re.search(pattern, text, re.IGNORECASE)
                    if match:
                        price_str = match.group(1).replace(',', '')
                        try:
                            price_float = float(price_str)
                            # Only accept reasonable prices (between $1 and $50,000)
                            if 1 <= price_float <= 50000:
                                return int(price_float * 100)  # Convert to cents
                        except ValueError:
                            continue
                
                # Special handling for Amazon's split price format
                if 'a-price-whole' in selector:
                    # Look for sibling elements with price parts
                    parent = element.parent
                    if parent:
                        whole_elem = parent.select_one('.a-price-whole')
                        fraction_elem = parent.select_one('.a-price-fraction')
                        if whole_elem and fraction_elem:
                            try:
                                whole = float(whole_elem.get_text().replace(',', ''))
                                fraction = float(fraction_elem.get_text())
                                price_float = whole + (fraction / 100)
                                if 1 <= price_float <= 50000:
                                    return int(price_float * 100)
                            except ValueError:
                                continue
        
        # Fallback: search entire page for price patterns
        page_text = soup.get_text()
        for pattern in price_patterns:
            matches = re.findall(pattern, page_text)
            if matches:
                try:
                    price_str = matches[0].replace(',', '')
                    price_float = float(price_str)
                    if 1 <= price_float <= 50000:
                        return int(price_float * 100)
                except ValueError:
                    continue
        
        return 99900  # Default fallback price
    
    def _extract_brand_model(self, title: str) -> tuple[str, str]:
        """Extract brand and model from title"""
        if not title or title == "Unknown Product":
            return "Unknown", "Unknown"
        
        # Common brand patterns
        brands = [
            "Apple", "Samsung", "Google", "Microsoft", "Dell", "HP", "Lenovo",
            "ASUS", "Acer", "MSI", "NVIDIA", "AMD", "Intel", "Sony", "LG",
            "Panasonic", "Canon", "Nikon", "Bose", "JBL", "Sennheiser"
        ]
        
        brand = "Unknown"
        for b in brands:
            if b.lower() in title.lower():
                brand = b
                break
        
        # Extract model (usually after brand)
        model = "Unknown"
        if brand != "Unknown":
            brand_pos = title.lower().find(brand.lower())
            if brand_pos != -1:
                after_brand = title[brand_pos + len(brand):].strip()
                # Take first few words as model
                model_words = after_brand.split()[:3]
                if model_words:
                    model = " ".join(model_words)
        
        return brand, model
    
    def _extract_attributes(self, soup: BeautifulSoup, title: str) -> Dict[str, str]:
        """Extract basic attributes from title and page"""
        attrs = {}
        
        # Extract common specs from title
        title_lower = title.lower()
        
        # RAM
        ram_match = re.search(r'(\d+)\s*gb\s*ram', title_lower)
        if ram_match:
            attrs["ram"] = f"{ram_match.group(1)}GB"
        
        # Storage
        storage_match = re.search(r'(\d+)\s*gb\s*storage', title_lower)
        if storage_match:
            attrs["storage"] = f"{storage_match.group(1)}GB"
        
        # Screen size
        screen_match = re.search(r'(\d+(?:\.\d+)?)\s*inch', title_lower)
        if screen_match:
            attrs["screen_size"] = f"{screen_match.group(1)}\""
        
        # Color
        colors = ["black", "white", "silver", "gold", "blue", "red", "green"]
        for color in colors:
            if color in title_lower:
                attrs["color"] = color.title()
                break
        
        return attrs
    
    def _extract_merchant(self, url: str) -> str:
        """Extract merchant name from URL"""
        if "ebay.com" in url:
            return "eBay"
        elif "craigslist.org" in url:
            return "Craigslist"
        elif "amazon.com" in url:
            return "Amazon"
        elif "bestbuy.com" in url:
            return "Best Buy"
        elif "walmart.com" in url:
            return "Walmart"
        elif "target.com" in url:
            return "Target"
        else:
            return "Unknown"
    
    def _get_fallback_product(self, page_url: str) -> Dict[str, Any]:
        """Return fallback product data when extraction fails"""
        return {
            "title": "Unknown Product",
            "brand": "Unknown",
            "model": "Unknown",
            "attrs": {},
            "price_cents": 99900,
            "shipping_cents": 0,
            "condition": "new",
            "merchant": self._extract_merchant(page_url),
            "url": page_url
        }

# Global instance
_product_extractor = None

def get_product_extractor() -> ProductExtractor:
    global _product_extractor
    if _product_extractor is None:
        _product_extractor = ProductExtractor()
    return _product_extractor
