# =====================================================================
# SECTION 3 - embedded name lists. ~100 first names (half read as female,
# half as male) + 60 surnames, combined deterministically. If a full name
# repeats, the surname gets a suffix number (-2, -3, ...) so IDs stay human.
# =====================================================================

from gen.rng import rpick

FIRST_FEMALE = [
    "Amara", "Aisha", "Amelia", "Anika", "Bethany", "Carla", "Chloe", "Clara",
    "Daniela", "Edith", "Eleanor", "Elif", "Emma", "Erin", "Farah", "Freya",
    "Gemma", "Grace", "Hana", "Harriet", "Imogen", "Iris", "Jamila", "Jasmine",
    "Kira", "Lena", "Leila", "Lucy", "Maja", "Marta", "Maya", "Mei",
    "Nadia", "Naomi", "Nina", "Noor", "Ola", "Petra", "Priya", "Rosa",
    "Ruby", "Salma", "Sara", "Sofia", "Tessa", "Thandi", "Una", "Valentina",
    "Wen", "Ximena", "Yuki", "Zara",
]
FIRST_MALE = [
    "Aaron", "Adam", "Andre", "Anton", "Bilal", "Callum", "Camilo", "Daniel",
    "Dario", "Declan", "Dmitri", "Ethan", "Felix", "Finnian", "Gabriel",
    "Gideon", "Hassan", "Hiro", "Ibrahim", "Idris", "Ivan", "Jacob", "Jonah",
    "Karim", "Kofi", "Leon", "Lewis", "Malik", "Marcus", "Mateo", "Milan",
    "Nikhil", "Omar", "Oscar", "Owen", "Patrick", "Quentin", "Rafael", "Ravi",
    "Reuben", "Samuel", "Sebastian", "Simon", "Stefan", "Tariq", "Theo",
    "Tomas", "Victor",
]
SURNAMES = [
    "Ashworth", "Baker", "Bennett", "Blackwood", "Booth", "Brooks", "Brown",
    "Campbell", "Carter", "Chapman", "Chen", "Clarke", "Cole", "Collins",
    "Cook", "Cooper", "Davies", "Dawson", "Deng", "Dixon", "Ellison", "Evans",
    "Farrell", "Fischer", "Fletcher", "Fox", "Gibson", "Graham", "Grant",
    "Green", "Hall", "Hamilton", "Hansen", "Harris", "Hart", "Hayes",
    "Henderson", "Hernandez", "Hoffman", "Holmes", "Hopkins", "Howard",
    "Hughes", "Hunt", "Ibrahim", "Jackson", "James", "Jensen", "Johnson",
    "Jones", "Kane", "Kelly", "Kennedy", "Kim", "King", "Klein", "Knight",
    "Lane", "Lawrence", "Le",
]

FIRST_NAMES = {"Female": FIRST_FEMALE, "Male": FIRST_MALE}


def pick_unique_name(seen, counts):
    """Draw F/M then first/surname; de-duplicate by suffixing the surname."""
    gender = rpick(("Female", "Male"))
    first = rpick(FIRST_NAMES[gender])
    last = rpick(SURNAMES)
    full = first + " " + last
    if full in seen:
        counts[last] = counts.get(last, 1) + 1
        last = "%s-%d" % (last, counts[last])
        full = first + " " + last
    seen.add(full)
    return gender, first, last
