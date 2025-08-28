import os
import json
import requests
import logging
from google import genai
from google.genai import types

# Initialize Gemini client
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
gemini_client = genai.Client(
    api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# Perplexity API configuration
PERPLEXITY_API_KEY = os.environ.get("PERPLEXITY_API_KEY")
PERPLEXITY_URL = "https://api.perplexity.ai/chat/completions"


def extract_medicines_from_image(base64_image):
    """
    Extract medicine names from a prescription image using Gemini Vision API.
    Returns a list of medicine names found in the image.
    """
    if not gemini_client:
        raise Exception("Gemini API key not configured")

    try:
        # Convert base64 to bytes
        import base64
        image_bytes = base64.b64decode(base64_image)

        system_prompt = (
            "You are a medical prescription reader. Extract all medicine names from the prescription image. "
            "Return only the medicine names in a JSON array format like this: {'medicines': ['Medicine1', 'Medicine2']}. "
            "Focus on the actual medicine names, not dosages, frequencies, or instructions. "
            "If no medicines are found, return {'medicines': []}.")

        response = gemini_client.models.generate_content(
            model=
            "gemini-2.5-pro",  # Note that the newest Gemini model series is "gemini-2.5-flash" or gemini-2.5-pro"
            contents=[
                types.Part.from_bytes(
                    data=image_bytes,
                    mime_type="image/jpeg",
                ),
                "Please extract all medicine names from this prescription image. Return the result as a JSON object with 'medicines' array containing only the medicine names."
            ],
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                response_mime_type="application/json"),
        )

        if not response.text:
            raise Exception("Empty response from Gemini API")

        result = json.loads(response.text)
        medicines = result.get('medicines', []) or result.get(
            'medicine_names', []) or []

        # Clean and validate medicine names
        cleaned_medicines = []
        for med in medicines:
            if isinstance(med, str) and len(med.strip()) > 1:
                cleaned_medicines.append(med.strip())

        logging.info(f"Extracted medicines: {cleaned_medicines}")
        return cleaned_medicines

    except Exception as e:
        error_msg = str(e)
        logging.error(f"Error extracting medicines from image: {error_msg}")

        # Check for specific API errors
        if "quota" in error_msg.lower() or "429" in error_msg:
            raise Exception(
                "Gemini API quota exceeded. Please check your Gemini account billing and usage limits, or try the text search instead."
            )
        elif "401" in error_msg or "unauthorized" in error_msg.lower():
            raise Exception(
                "Gemini API key is invalid or unauthorized. Please check your API key settings."
            )
        else:
            raise Exception(
                f"Failed to extract medicines from image: {error_msg}")


def search_medicine_alternatives(medicine_name):
    """
    Search for medicine alternatives on Tata 1mg using Perplexity API.
    Returns a list of alternatives with name, price, and manufacturer.
    """
    if not PERPLEXITY_API_KEY:
        raise Exception("Perplexity API key not configured")

    try:
        headers = {
            "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
            "Content-Type": "application/json"
        }

        prompt = f"""Find the top 5 cheapest alternatives for the medicine "{medicine_name}" available on Tata 1mg website. 

For each alternative, provide:
- Medicine name (complete brand name)
- tablet price (price per tablet)
- Manufacturer name (full company name)
- Generic/salt name if available

Return the results in JSON format with this exact structure:
{{
  "alternatives": [
    {{
      "name": "complete medicine brand name",
      "price": "₹XX.XX per tablet",
      "manufacturer": "full manufacturer company name",
      "generic_name": "generic/salt composition"
    }}
  ]
}}

IMPORTANT: 
- Show Tablet prices only
- Include full manufacturer names (e.g., "Cipla Ltd", "Sun Pharmaceutical Industries Ltd")
- Focus only on alternatives available on 1mg.com
- Sort by tablet price from lowest to highest"""

        data = {
            "model":
            "sonar",
            "messages": [{
                "role":
                "system",
                "content":
                "You are a medicine price comparison expert. Provide accurate information about medicine alternatives and Tablet PRICES from Tata 1mg website only. Always return valid JSON format with complete manufacturer names."
            }, {
                "role": "user",
                "content": prompt
            }],
            "max_tokens":
            1000,
            "temperature":
            0.2,
            "top_p":
            0.9,
            "search_domain_filter": ["1mg.com"],
            "return_images":
            False,
            "return_related_questions":
            False,
            "search_recency_filter":
            "month",
            "top_k":
            0,
            "stream":
            False,
            "presence_penalty":
            0,
            "frequency_penalty":
            1
        }

        response = requests.post(PERPLEXITY_URL, headers=headers, json=data)
        response.raise_for_status()

        result = response.json()
        content = result['choices'][0]['message']['content']

        logging.info(f"Raw Perplexity response: {content}")

        # Parse the JSON response
        try:
            # Clean the content first - remove any markdown formatting and extra text
            cleaned_content = content.strip()
            if cleaned_content.startswith('```json'):
                cleaned_content = cleaned_content.replace(
                    '```json', '').replace('```', '').strip()
            elif cleaned_content.startswith('```'):
                cleaned_content = cleaned_content.replace('```', '').strip()

            # Remove trailing explanatory text after the JSON
            import re

            # Find the end of the JSON structure
            json_end_match = re.search(r'}[\s\n]*\][\s\n]*}', cleaned_content)
            if json_end_match:
                cleaned_content = cleaned_content[:json_end_match.end()]

            # Remove any content after the JSON structure (like "Note:" sections)
            cleaned_content = re.split(r'\n\s*Note:', cleaned_content)[0]
            cleaned_content = re.split(r'\n\s*\*', cleaned_content)[0]

            # Fix malformed JSON issues
            # Remove any stray newlines within JSON values
            cleaned_content = re.sub(r'"\s*\n\s*([^"]*)\s*"\s*', r'"\1"',
                                     cleaned_content)

            # Fix mixed quotes - replace unquoted property names and values
            cleaned_content = re.sub(r'\n?\s*(\w+):\s*([^",}\]\n]+)(?=[,}\]])',
                                     r'"\1": "\2"', cleaned_content)
            cleaned_content = re.sub(
                r'\n?\s*(\w+):\s*(null|true|false)(?=[,}\]])', r'"\1": \2',
                cleaned_content)

            # Fix missing quotes around property names that are already partially quoted
            cleaned_content = re.sub(r'(\w+):', r'"\1":', cleaned_content)

            # Fix already quoted property names (avoid double quotes)
            cleaned_content = re.sub(r'""(\w+)"":', r'"\1":', cleaned_content)

            # Fix currency symbols and prices
            cleaned_content = re.sub(r'₹([0-9.,]+)', r'₹\1', cleaned_content)

            # Remove extra spaces and normalize structure
            cleaned_content = re.sub(r'\s+', ' ', cleaned_content)
            cleaned_content = re.sub(r',\s*}', '}', cleaned_content)
            cleaned_content = re.sub(r',\s*]', ']', cleaned_content)

            # Remove trailing commas before closing brackets
            cleaned_content = re.sub(r',(\s*[}\]])', r'\1', cleaned_content)

            parsed_data = json.loads(cleaned_content)
            alternatives = parsed_data.get('alternatives', [])
            logging.info(
                f"Successfully parsed {len(alternatives)} alternatives from JSON"
            )
        except json.JSONDecodeError as e:
            # If JSON parsing fails, try to extract information from text
            logging.warning(
                f"Failed to parse JSON response: {e}, attempting text extraction"
            )
            logging.info(f"Content that failed to parse: {content}")
            alternatives = parse_alternatives_from_text(content)

        # If we still don't have alternatives, try a more aggressive extraction
        if not alternatives:
            alternatives = extract_from_malformed_json(content)

        # Clean and validate alternatives
        cleaned_alternatives = []
        for alt in alternatives[:5]:  # Limit to top 5
            if isinstance(alt, dict) and alt.get('name') and alt.get('price'):
                # Clean price - extract numeric value
                price_str = str(alt.get('price', '0'))
                price_clean = ''.join(filter(str.isdigit, price_str))
                price_value = int(price_clean) if price_clean else 0

                # Handle null/None values properly
                manufacturer = alt.get('manufacturer')
                if manufacturer is None or str(manufacturer).lower() == 'null':
                    manufacturer = 'Not specified'
                else:
                    manufacturer = str(manufacturer).strip()

                generic_name = alt.get('generic_name')
                if generic_name is None or str(generic_name).lower() == 'null':
                    generic_name = ''
                else:
                    generic_name = str(generic_name).strip()

                cleaned_alt = {
                    'name':
                    str(alt.get('name', '')).strip(),
                    'price':
                    str(alt.get('price', '₹0')).strip(),
                    'price_value':
                    price_value,
                    'manufacturer':
                    str(manufacturer).strip(),
                    'generic_name':
                    str(generic_name).strip() if generic_name else ''
                }
                cleaned_alternatives.append(cleaned_alt)

        # Sort by price (lowest first)
        cleaned_alternatives.sort(key=lambda x: x['price_value'])

        # Mark the cheapest option
        if cleaned_alternatives:
            cleaned_alternatives[0]['is_cheapest'] = True

        logging.info(
            f"Found {len(cleaned_alternatives)} alternatives for {medicine_name}"
        )
        return cleaned_alternatives

    except Exception as e:
        error_msg = str(e)
        logging.error(f"Error searching for alternatives: {error_msg}")

        # Check for specific API errors
        if "400" in error_msg or "bad request" in error_msg.lower():
            raise Exception(
                "Perplexity API request failed. Please check your API key or try again later."
            )
        elif "401" in error_msg or "unauthorized" in error_msg.lower():
            raise Exception(
                "Perplexity API key is invalid or unauthorized. Please check your API key settings."
            )
        elif "429" in error_msg or "quota" in error_msg.lower():
            raise Exception(
                "Perplexity API quota exceeded. Please check your account limits."
            )
        else:
            raise Exception(
                f"Failed to search for medicine alternatives: {error_msg}")


def parse_alternatives_from_text(text):
    """
    Fallback function to parse alternatives from text response when JSON parsing fails.
    """
    alternatives = []

    # Try to extract structured information from the text
    import re

    # Enhanced patterns to match different formats from the malformed JSON
    patterns = [
        # Pattern 1: Full JSON entries (quoted)
        r'"name":\s*"([^"]+)",\s*"price":\s*"([^"]+)",\s*"manufacturer":\s*"([^"]*)"(?:,\s*"generic_name":\s*"([^"]*)")?',
        # Pattern 2: Mixed JSON entries (partially quoted)
        r'"name":\s*"([^"]+)",\s*"price":\s*"([^"]+)",\s*"manufacturer":\s*([^,\n}]+)(?:,\s*"generic_name":\s*([^,\n}]+))?',
        # Pattern 3: Unquoted JSON entries
        r'name:\s*([^,\n]+),\s*price:\s*([^,\n]+),\s*manufacturer:\s*([^,\n]+)(?:,\s*generic_name:\s*([^,\n}]+))?',
        # Pattern 4: Line-by-line format
        r'([A-Z][^-₹\n]*?(?:Tablet|Capsule|Syrup|Strip))[^-]*?\s*[-–]\s*(₹?[\d.,]+[^-]*?)\s*[-–]\s*([^-\n]+)',
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text, re.MULTILINE | re.IGNORECASE)
        for match in matches:
            if len(match) >= 3:
                name = match[0].strip().strip('"').strip()
                price = match[1].strip().strip('"').strip()
                manufacturer = match[2].strip().strip('"').strip()
                generic_name = match[3].strip().strip(
                    '"').strip() if len(match) > 3 and match[3] else ''

                # Clean up the extracted data
                name = re.sub(r'^[\d.-]+\s*', '',
                              name)  # Remove leading numbers
                name = name.strip(':').strip(',').strip()

                # Clean price format
                if not price.startswith('₹'):
                    price = f"₹{price}"

                # Clean manufacturer
                manufacturer = manufacturer.strip('.,').strip()
                manufacturer = re.sub(
                    r'\s*\([^)]*\)', '',
                    manufacturer)  # Remove parenthetical notes

                # Clean generic name
                if generic_name and generic_name.lower() not in [
                        'null', 'none', 'not specified'
                ]:
                    generic_name = re.sub(
                        r'\s*\([^)]*\)', '',
                        generic_name)  # Remove parenthetical notes
                else:
                    generic_name = ''

                if len(name) > 2 and len(manufacturer) > 2:
                    alternatives.append({
                        'name': name,
                        'price': price,
                        'manufacturer': manufacturer,
                        'generic_name': generic_name
                    })

    # Remove duplicates based on name
    seen_names = set()
    unique_alternatives = []
    for alt in alternatives:
        if alt['name'] not in seen_names:
            unique_alternatives.append(alt)
            seen_names.add(alt['name'])

    logging.info(
        f"Text parsing extracted {len(unique_alternatives)} unique alternatives"
    )
    return unique_alternatives[:5]  # Return max 5 alternatives


def extract_from_malformed_json(text):
    """
    Extract medicine data from heavily malformed JSON response.
    """
    import re
    alternatives = []

    # Look for individual medicine entries with any structure
    medicine_blocks = re.split(r'[{}]\s*,?\s*[{]', text)

    for block in medicine_blocks:
        if not block.strip() or len(block) < 20:
            continue

        name = ""
        price = ""
        manufacturer = ""

        # Extract name
        name_match = re.search(r'(?:"name":\s*"([^"]+)"|name:\s*([^,\n]+))',
                               block, re.IGNORECASE)
        if name_match:
            name = name_match.group(1) or name_match.group(2)
            name = name.strip().strip('"').strip()

        # Extract price
        price_match = re.search(
            r'(?:"price":\s*"([^"]+)"|price:\s*₹?([\d.,]+))', block,
            re.IGNORECASE)
        if price_match:
            price = price_match.group(1) or price_match.group(2)
            price = price.strip().strip('"').strip()
            if not price.startswith('₹'):
                price = f"₹{price}"

        # Extract manufacturer
        mfr_match = re.search(
            r'(?:"manufacturer":\s*"([^"]*)"|manufacturer:\s*([^,\n]+))',
            block, re.IGNORECASE)
        if mfr_match:
            manufacturer = mfr_match.group(1) or mfr_match.group(2)
            manufacturer = manufacturer.strip().strip('"').strip()

        # Only add if we have at least name and price
        if name and price and len(name) > 2:
            alternatives.append({
                'name':
                name,
                'price':
                price,
                'manufacturer':
                manufacturer if manufacturer else 'Not specified',
                'generic_name':
                ''
            })

    logging.info(
        f"Malformed JSON extraction found {len(alternatives)} alternatives")
    return alternatives[:5]
