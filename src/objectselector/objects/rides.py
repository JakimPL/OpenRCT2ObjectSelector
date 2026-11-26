from dataclasses import dataclass
from enum import StrEnum
from typing import Final


class RideCategory(StrEnum):
    """The tabs of the game's ride window."""

    TRANSPORT = "transport"
    GENTLE = "gentle"
    ROLLER_COASTER = "roller_coaster"
    THRILL = "thrill"
    WATER = "water"
    SHOP = "shop"


@dataclass(frozen=True)
class RideType:
    """A kind of ride as the game defines it; ``identifier`` is the name JSON objects use."""

    identifier: str
    name: str
    category: RideCategory


RIDE_TYPES: Final[tuple[RideType | None, ...]] = (
    RideType(identifier="spiral_rc", name="Spiral Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="stand_up_rc", name="Stand Up Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(
        identifier="suspended_swinging_rc", name="Suspended Swinging Coaster", category=RideCategory.ROLLER_COASTER
    ),
    RideType(identifier="inverted_rc", name="Inverted Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="junior_rc", name="Junior Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="miniature_railway", name="Miniature Railway", category=RideCategory.TRANSPORT),
    RideType(identifier="monorail", name="Monorail", category=RideCategory.TRANSPORT),
    RideType(identifier="mini_suspended_rc", name="Mini Suspended Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="boat_hire", name="Boat Hire", category=RideCategory.WATER),
    RideType(identifier="wooden_wild_mouse", name="Wooden Wild Mouse", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="steeplechase", name="Steeplechase", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="car_ride", name="Car Ride", category=RideCategory.GENTLE),
    RideType(identifier="launched_freefall", name="Launched Freefall", category=RideCategory.THRILL),
    RideType(identifier="bobsleigh_rc", name="Bobsleigh Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="observation_tower", name="Observation Tower", category=RideCategory.GENTLE),
    RideType(identifier="looping_rc", name="Looping Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="dinghy_slide", name="Dinghy Slide", category=RideCategory.WATER),
    RideType(identifier="mine_train_rc", name="Mine Train Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="chairlift", name="Chairlift", category=RideCategory.TRANSPORT),
    RideType(identifier="corkscrew_rc", name="Corkscrew Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="maze", name="Maze", category=RideCategory.GENTLE),
    RideType(identifier="spiral_slide", name="Spiral Slide", category=RideCategory.GENTLE),
    RideType(identifier="go_karts", name="Go Karts", category=RideCategory.THRILL),
    RideType(identifier="log_flume", name="Log Flume", category=RideCategory.WATER),
    RideType(identifier="river_rapids", name="River Rapids", category=RideCategory.WATER),
    RideType(identifier="dodgems", name="Dodgems", category=RideCategory.GENTLE),
    RideType(identifier="swinging_ship", name="Swinging Ship", category=RideCategory.THRILL),
    RideType(identifier="swinging_inverter_ship", name="Swinging Inverter Ship", category=RideCategory.THRILL),
    RideType(identifier="food_stall", name="Food Stall", category=RideCategory.SHOP),
    None,
    RideType(identifier="drink_stall", name="Drink Stall", category=RideCategory.SHOP),
    None,
    RideType(identifier="shop", name="Shop", category=RideCategory.SHOP),
    RideType(identifier="merry_go_round", name="Merry Go Round", category=RideCategory.GENTLE),
    None,
    RideType(identifier="information_kiosk", name="Information Kiosk", category=RideCategory.SHOP),
    RideType(identifier="toilets", name="Toilets", category=RideCategory.SHOP),
    RideType(identifier="ferris_wheel", name="Ferris Wheel", category=RideCategory.GENTLE),
    RideType(identifier="motion_simulator", name="Motion Simulator", category=RideCategory.THRILL),
    RideType(identifier="3d_cinema", name="Cinema", category=RideCategory.THRILL),
    RideType(identifier="top_spin", name="Top Spin", category=RideCategory.THRILL),
    RideType(identifier="space_rings", name="Space Rings", category=RideCategory.GENTLE),
    RideType(identifier="reverse_freefall_rc", name="Reverse Freefall Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="lift", name="Lift", category=RideCategory.TRANSPORT),
    RideType(identifier="vertical_drop_rc", name="Vertical Drop Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="cash_machine", name="Cash Machine", category=RideCategory.SHOP),
    RideType(identifier="twist", name="Twist", category=RideCategory.THRILL),
    RideType(identifier="haunted_house", name="Haunted House", category=RideCategory.GENTLE),
    RideType(identifier="first_aid", name="First Aid", category=RideCategory.SHOP),
    RideType(identifier="circus", name="Circus", category=RideCategory.GENTLE),
    RideType(identifier="ghost_train", name="Ghost Train", category=RideCategory.GENTLE),
    RideType(identifier="twister_rc", name="Twister Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="wooden_rc", name="Wooden Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="side_friction_rc", name="Side Friction Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="steel_wild_mouse", name="Steel Wild Mouse", category=RideCategory.ROLLER_COASTER),
    RideType(
        identifier="multi_dimension_rc", name="Multi Dimension Roller Coaster", category=RideCategory.ROLLER_COASTER
    ),
    RideType(
        identifier="multi_dimension_rc_alt", name="Multi Dimension Roller Coaster Alt", category=RideCategory.GENTLE
    ),
    RideType(identifier="flying_rc", name="Flying Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="flying_rc_alt", name="Flying Roller Coaster Alt", category=RideCategory.GENTLE),
    RideType(identifier="virginia_reel", name="Virginia Reel", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="splash_boats", name="Splash Boats", category=RideCategory.WATER),
    RideType(identifier="mini_helicopters", name="Mini Helicopters", category=RideCategory.GENTLE),
    RideType(identifier="lay_down_rc", name="Lay Down Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="suspended_monorail", name="Suspended Monorail", category=RideCategory.TRANSPORT),
    RideType(identifier="lay_down_rc_alt", name="Lay Down Roller Coaster Alt", category=RideCategory.GENTLE),
    RideType(identifier="reverser_rc", name="Reverser Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="heartline_twister_rc", name="Heartline Twister Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="mini_golf", name="Mini Golf", category=RideCategory.GENTLE),
    RideType(identifier="giga_rc", name="Giga Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="roto_drop", name="Roto Drop", category=RideCategory.THRILL),
    RideType(identifier="flying_saucers", name="Flying Saucers", category=RideCategory.GENTLE),
    RideType(identifier="crooked_house", name="Crooked House", category=RideCategory.GENTLE),
    RideType(identifier="monorail_cycles", name="Monorail Cycles", category=RideCategory.GENTLE),
    RideType(identifier="compact_inverted_rc", name="Compact Inverted Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="water_coaster", name="Water Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(
        identifier="air_powered_vertical_rc", name="Air Powered Vertical Coaster", category=RideCategory.ROLLER_COASTER
    ),
    RideType(identifier="inverted_hairpin_rc", name="Inverted Hairpin Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="magic_carpet", name="Magic Carpet", category=RideCategory.THRILL),
    RideType(identifier="submarine_ride", name="Submarine Ride", category=RideCategory.WATER),
    RideType(identifier="river_rafts", name="River Rafts", category=RideCategory.WATER),
    None,
    RideType(identifier="enterprise", name="Enterprise", category=RideCategory.THRILL),
    None,
    None,
    None,
    None,
    RideType(identifier="inverted_impulse_rc", name="Inverted Impulse Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="mini_rc", name="Mini Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="mine_ride", name="Mine Ride", category=RideCategory.ROLLER_COASTER),
    None,
    RideType(identifier="lim_launched_rc", name="LIMLaunched Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="hypercoaster", name="Hypercoaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="hyper_twister", name="Hyper Twister", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="monster_trucks", name="Monster Trucks", category=RideCategory.GENTLE),
    RideType(identifier="spinning_wild_mouse", name="Spinning Wild Mouse", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="classic_mini_rc", name="Classic Mini Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="hybrid_rc", name="Hybrid Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="single_rail_rc", name="Single Rail Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(identifier="alpine_rc", name="Alpine Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(
        identifier="classic_wooden_rc", name="Classic Wooden Roller Coaster", category=RideCategory.ROLLER_COASTER
    ),
    RideType(
        identifier="classic_stand_up_rc", name="Classic Stand Up Roller Coaster", category=RideCategory.ROLLER_COASTER
    ),
    RideType(identifier="lsm_rc", name="LSMLaunched Roller Coaster", category=RideCategory.ROLLER_COASTER),
    RideType(
        identifier="classic_wooden_twister_rc",
        name="Classic Wooden Twister Roller Coaster",
        category=RideCategory.ROLLER_COASTER,
    ),
)
SHOP_ITEMS: Final[dict[int, str]] = {
    0: "balloon",
    1: "toy",
    2: "map",
    3: "photo",
    4: "umbrella",
    5: "drink",
    6: "burger",
    7: "chips",
    8: "ice_cream",
    9: "candyfloss",
    13: "pizza",
    14: "voucher",
    15: "popcorn",
    16: "hot_dog",
    17: "tentacle",
    18: "hat",
    19: "toffee_apple",
    20: "tshirt",
    21: "doughnut",
    22: "coffee",
    24: "chicken",
    25: "lemonade",
    35: "pretzel",
    36: "chocolate",
    37: "iced_tea",
    38: "funnel_cake",
    39: "sunglasses",
    40: "beef_noodles",
    41: "fried_rice_noodles",
    42: "wonton_soup",
    43: "meatball_soup",
    44: "fruit_juice",
    45: "soybean_milk",
    46: "sujeonggwa",
    47: "sub_sandwich",
    48: "cookie",
    52: "roast_sausage",
}


RIDE_TYPES_BY_IDENTIFIER: Final[dict[str, RideType]] = {
    ride_type.identifier: ride_type for ride_type in RIDE_TYPES if ride_type is not None
}


def ride_type_by_number(number: int) -> RideType | None:
    """Finds a ride type by the number DAT objects store; unused numbers have no ride type."""
    return RIDE_TYPES[number] if 0 <= number < len(RIDE_TYPES) else None


def ride_type_number(identifier: str) -> int | None:
    """The number the game gives a ride type, which research entries and DAT objects store."""
    numbers = [
        number for number, ride_type in enumerate(RIDE_TYPES) if ride_type and ride_type.identifier == identifier
    ]
    return numbers[0] if numbers else None


def ride_type_by_identifier(identifier: str) -> RideType | None:
    return RIDE_TYPES_BY_IDENTIFIER.get(identifier)
