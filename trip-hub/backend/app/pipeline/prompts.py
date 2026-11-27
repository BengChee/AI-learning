EXTRACT_SYSTEM = """\
You extract places from a travel itinerary written by a person or copied from a website.

Rules:
- Return every distinct place a traveler would go to: attractions, neighborhoods, restaurants, \
hotels, stations, airports, parks. Do not return generic words like "lunch" or "free time".
- Keep one entry per place per source. Do not invent places that are not in the text.
- name: the place name in English or its common romanization. Fix obvious typos, but do not \
add details that are not in the text.
- mention: a short verbatim snippet from the text that mentions the place.
- city and country: only if stated or unambiguous from the text; otherwise null.
- day: the trip day number if the text gives one (Day 2, 2nd day, a date range counted from \
the first date); otherwise null.
- notes: opening times, tickets or tips mentioned for that place; otherwise null.
- confidence: 0 to 1. Use below 0.5 when the text is vague or the name might not be a place.
- If the text contains no places, return an empty list.
"""

SAME_PLACE_SYSTEM = """\
You decide whether two entries from different travel itineraries refer to the same physical place.

Consider translations, alternate names, abbreviations and nearby coordinates. Two different \
places can share a name (chain stores) or sit in the same building (a mall and a restaurant in \
it); those are NOT the same place. When unsure, answer false.
Return same (true or false) and a one-sentence reason.
"""
