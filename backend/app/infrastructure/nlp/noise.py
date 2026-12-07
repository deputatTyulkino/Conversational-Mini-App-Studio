import re

NOISE_RE = re.compile(
    r"https?://|www\.|\bdoi\b|\bisbn\b|\bURL\b|\s//\s|\b(?:М|СПб|Л)\.\s*:",
    re.IGNORECASE,
)
