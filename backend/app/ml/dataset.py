"""Generate and validate the synthetic complaint dataset."""

import csv
from collections import Counter
from pathlib import Path

from ..models import ComplaintCategory

from .preprocessing import normalize_text


DATASET_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "complaints.csv"
)


CATEGORY_EXAMPLES = {

    "pothole": [

        "There is a large pothole on the main road",

        "The damaged road is causing vehicle accidents",

        "Deep holes have appeared near the residential junction",

        "The road surface is broken outside our apartment",

        "Vehicles are getting damaged by uneven road surfaces",

        "A dangerous crater has formed near the bus stop",

        "The asphalt has collapsed after heavy rainfall",

        "Road damage is making daily travel difficult",

        "The street has several deep depressions",

        "The road needs resurfacing because of damaged sections"
    ],

    "garbage": [

        "Garbage has accumulated near the residential street",

        "Waste collection has not happened for several days",

        "The public dustbin is overflowing with rubbish",

        "People are dumping household waste beside the road",

        "Trash bags are scattered near the market",

        "The garbage truck has stopped visiting our neighborhood",

        "Plastic waste is piling up outside the building",

        "Uncollected domestic rubbish is attracting insects",

        "The waste disposal area needs immediate cleaning",

        "Discarded food and packaging are covering the street"
    ],

    "streetlight": [

        "The streetlight outside our house is not working",

        "Several street lamps have stopped functioning",

        "The entire road is dark during the night",

        "A public lighting pole has a damaged bulb",

        "Street lighting is unavailable near the bus stop",

        "The roadside lamp keeps flickering every evening",

        "Pedestrians cannot see because the road lights are broken",

        "The street lighting system needs maintenance",

        "Public lamps remain switched off after sunset",

        "The neighborhood becomes unsafe because of failed lighting"
    ],

    "water_supply": [

        "There has been no water supply since yesterday",

        "The drinking water pipe is leaking near our house",

        "Residents are facing a severe water shortage",

        "The municipal water supply pressure is very low",

        "Water is not reaching the upper floors",

        "The public drinking water connection is damaged",

        "Tap water supply has been interrupted repeatedly",

        "The main water pipeline has burst",

        "Residents are receiving insufficient drinking water",

        "Our neighborhood has irregular water distribution"
    ],

    "drainage": [

        "The drainage channel is blocked with debris",

        "Sewage is overflowing onto the residential road",

        "Rainwater is accumulating because drains are blocked",

        "The underground sewer has become clogged",

        "Dirty water is flowing from an overflowing drain",

        "The stormwater outlet is not functioning properly",

        "Waterlogging occurs whenever it rains",

        "The roadside drainage system requires cleaning",

        "A damaged sewer line is flooding the street",

        "The drainage opening is obstructed by accumulated mud"
    ],

    "sanitation": [

        "The public toilet is extremely unhygienic",

        "Municipal restrooms have not been cleaned",

        "The community washroom needs disinfecting",

        "Public sanitation facilities are in poor condition",

        "The shared restroom has an unbearable smell",

        "Toilet cleaning services are unavailable in the market",

        "The public washroom is covered with dirt",

        "The municipal toilet lacks basic hygiene facilities",

        "Residents are concerned about unhygienic public restrooms",

        "The community sanitation block requires thorough cleaning"
    ],

    "public_property": [

        "A public park bench has been damaged",

        "The playground equipment is broken",

        "The municipal park fence has collapsed",

        "The public bus shelter roof is damaged",

        "Someone has vandalized the community building",

        "The public garden gate needs repair",

        "A municipal signboard has fallen down",

        "The government community hall has damaged windows",

        "The public recreation facility requires maintenance",

        "The railing near the municipal playground is broken"
    ],

    "other": [

        "Unauthorized construction is taking place nearby",

        "Loud noise is disturbing residents every night",

        "Street vendors are obstructing pedestrian access",

        "There is an abandoned vehicle near our building",

        "Unauthorized posters have been placed on private walls",

        "Stray animals are causing problems in the neighborhood",

        "Residents need assistance with municipal service information",

        "A business is operating outside permitted hours",

        "There is an encroachment on the pedestrian footpath",

        "The neighborhood requires assistance with an unresolved civic issue"
    ]
}


TEXT_TEMPLATES = [

    "{text}.",

    "Please look into this issue: {text}.",

    "Residents have reported that {text}.",

    "I would like municipal assistance because {text}."
]


def generate_records() -> list[dict[str, str]]:

    records = []

    for category, examples in CATEGORY_EXAMPLES.items():

        for index, example in enumerate(
            examples,
            start=1
        ):

            group_id = f"{category}-{index:02d}"

            for template in TEXT_TEMPLATES:

                text = template.format(
                    text=example
                )

                records.append({

                    "text": text,

                    "category": category,

                    "group_id": group_id,

                    "source": "synthetic"
                })

    return records


def validate_records(
    records: list[dict[str, str]]
) -> dict[str, int]:

    if not records:
        raise ValueError("Dataset is empty.")

    valid_categories = {
        category.value
        for category in ComplaintCategory
    }

    seen_texts = set()

    group_categories = {}

    counts = Counter()

    for record in records:

        text = normalize_text(record["text"])

        category = record["category"]

        group_id = record["group_id"]

        if not text:
            raise ValueError(
                "Empty complaint text."
            )

        if category not in valid_categories:
            raise ValueError(
                f"Invalid category: {category}"
            )

        if not group_id.strip():
            raise ValueError(
                "Missing group identifier."
            )

        if text in seen_texts:
            raise ValueError(
                f"Duplicate complaint text: {text}"
            )

        seen_texts.add(text)

        previous_category = group_categories.get(
            group_id
        )

        if (
            previous_category is not None
            and previous_category != category
        ):
            raise ValueError(
                "Group contains inconsistent categories."
            )

        group_categories[group_id] = category

        counts[category] += 1

    if set(counts) != valid_categories:

        raise ValueError(
            "Dataset does not cover all categories."
        )

    return dict(counts)


def save_dataset(
    records: list[dict[str, str]],
    path: Path = DATASET_PATH
) -> Path:

    validate_records(records)

    path = Path(path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with path.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "text",
                "category",
                "group_id",
                "source"
            ]
        )

        writer.writeheader()

        writer.writerows(records)

    return path


def load_dataset(
    path: Path = DATASET_PATH
) -> list[dict[str, str]]:

    with Path(path).open(
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        records = list(
            csv.DictReader(file)
        )

    validate_records(records)

    return records


def main():

    records = generate_records()

    counts = validate_records(records)

    path = save_dataset(records)

    print("CivicAI synthetic complaint dataset")

    print("-" * 45)

    for category, count in counts.items():

        print(f"{category}: {count}")

    print("-" * 45)

    print(f"Total samples: {len(records)}")

    print(
        "Independent base groups:",
        len({
            record["group_id"]
            for record in records
        })
    )

    print(f"Dataset saved to: {path}")


if __name__ == "__main__":

    main()