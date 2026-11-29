
import re
from typing import List, Tuple


NUMBER_PATTERN = re.compile(
    r"(?<!\w)[₹$€]?\s*"
    r"\d[\d,]*(?:\.\d+)?"
    r"\s*(?:lakh|lakhs|crore|crores|thousand|million)?"
    r"\s*%?(?!\w)",
    re.IGNORECASE
)


def normalize_number(value: str) -> str:
    """Normalize numeric values for comparison."""

    value = value.lower().strip()
    value = value.replace(",", "")
    value = value.replace("₹", "")
    value = value.replace("$", "")
    value = value.replace("€", "")
    value = value.replace("%", "")
    value = value.strip()

    multiplier = 1

    if "lakh" in value:
        multiplier = 100000
    elif "crore" in value:
        multiplier = 10000000
    elif "thousand" in value:
        multiplier = 1000
    elif "million" in value:
        multiplier = 1000000

    number_match = re.search(r"\d+(?:\.\d+)?", value)

    if not number_match:
        return value

    number = float(number_match.group())
    result = number * multiplier

    return str(result)


def extract_numbers(text: str) -> List[str]:
    """Extract numeric values from text."""

    return [
        match.group().strip()
        for match in NUMBER_PATTERN.finditer(text)
    ]


def validate_numeric_faithfulness(
    answer: str,
    cited_texts: List[str]
) -> Tuple[bool, List[str]]:
    """
    Check whether every numeric value in the answer
    is supported by the cited source documents.
    """

    answer_numbers = extract_numbers(answer)

    source_text = " ".join(cited_texts)
    source_numbers = extract_numbers(source_text)

    normalized_sources = {
        normalize_number(number)
        for number in source_numbers
    }

    unsupported_numbers = []

    for number in answer_numbers:

        normalized = normalize_number(number)

        if normalized not in normalized_sources:
            unsupported_numbers.append(number)

    # Remove duplicates while preserving order
    unsupported_numbers = list(dict.fromkeys(
        unsupported_numbers
    ))

    return len(unsupported_numbers) == 0, unsupported_numbers
