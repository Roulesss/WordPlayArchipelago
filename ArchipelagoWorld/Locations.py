from typing import Dict, NamedTuple, List
from BaseClasses import Location

class WordPlayLocation(Location):
    game: str = "Word Play"

class LocationData(NamedTuple):
    code: int

BASE_LOCATION_ID = 91000
MAX_SHOP_CHECKS = 300

def get_shop_check_code(index: int) -> int:
    """Returns the location ID for 1-based Shop Check #index.
    #1-#57 use 91101-91157; #58+ continue at 91401+ to avoid milestone IDs (91201-91309).
    """
    if index <= 57:
        return BASE_LOCATION_ID + 100 + index
    return BASE_LOCATION_ID + 400 + (index - 57)

# Complete Master Location Table (All possible locations across all gamemodes)
all_location_data_table: Dict[str, LocationData] = {}

# 1. Round Clears (Rounds 1 to 20)
for r in range(1, 21):
    all_location_data_table[f"Round {r} Clear"] = LocationData(BASE_LOCATION_ID + r)

# 2. Shop Checks (Shop Check #1 to #MAX_SHOP_CHECKS)
for idx in range(1, MAX_SHOP_CHECKS + 1):
    all_location_data_table[f"Shop Check #{idx}"] = LocationData(get_shop_check_code(idx))

# 3. Word Score Milestones (Points on a single word)
word_score_milestones = [
    ("Word Score: 30 Points", BASE_LOCATION_ID + 201),
    ("Word Score: 50 Points", BASE_LOCATION_ID + 202),
    ("Word Score: 80 Points", BASE_LOCATION_ID + 203),
    ("Word Score: 150 Points", BASE_LOCATION_ID + 204),
    ("Word Score: 300 Points", BASE_LOCATION_ID + 205),
    ("Word Score: 500 Points", BASE_LOCATION_ID + 206),
    ("Word Score: 650 Points", BASE_LOCATION_ID + 207),
    ("Word Score: 800 Points", BASE_LOCATION_ID + 208),
    ("Word Score: 1000 Points", BASE_LOCATION_ID + 209),
]
for name, code in word_score_milestones:
    all_location_data_table[name] = LocationData(code)

# 4. Run Score Milestones (Cumulative score in a single run)
run_score_milestones = [
    ("Run Score: 250 Points", BASE_LOCATION_ID + 301),
    ("Run Score: 500 Points", BASE_LOCATION_ID + 302),
    ("Run Score: 1000 Points", BASE_LOCATION_ID + 303),
    ("Run Score: 1500 Points", BASE_LOCATION_ID + 304),
    ("Run Score: 2000 Points", BASE_LOCATION_ID + 305),
    ("Run Score: 3000 Points", BASE_LOCATION_ID + 306),
    ("Run Score: 4000 Points", BASE_LOCATION_ID + 307),
    ("Run Score: 5000 Points", BASE_LOCATION_ID + 308),
    ("Run Score: 7500 Points", BASE_LOCATION_ID + 309),
]
for name, code in run_score_milestones:
    all_location_data_table[name] = LocationData(code)


def get_locations_for_pool_size(difficulty_name: str, target_total_locations: int) -> Dict[str, LocationData]:
    """Returns active locations for a run, scaling Shop Checks to match target_total_locations."""
    diff = difficulty_name.lower()

    if diff == "easy":
        rounds = 10
    elif diff in ("normal", "hard"):
        rounds = 12
    elif diff == "legendary":
        rounds = 14
    elif diff == "marathon":
        rounds = 20
    else:
        rounds = 12

    active_locations: Dict[str, LocationData] = {}

    # Round Clears
    for r in range(1, rounds + 1):
        name = f"Round {r} Clear"
        active_locations[name] = all_location_data_table[name]

    # All Word Score Milestones
    for name, _ in word_score_milestones:
        active_locations[name] = all_location_data_table[name]

    # All Run Score Milestones
    for name, _ in run_score_milestones:
        active_locations[name] = all_location_data_table[name]

    # Fill remaining needed locations with Shop Checks
    shop_needed = max(0, target_total_locations - len(active_locations))
    if shop_needed > MAX_SHOP_CHECKS:
        shop_needed = MAX_SHOP_CHECKS

    for idx in range(1, shop_needed + 1):
        name = f"Shop Check #{idx}"
        active_locations[name] = all_location_data_table[name]

    return active_locations
