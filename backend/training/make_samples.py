"""Creates the small sample files from the raw Kaggle downloads.

Run from the backend folder:  python training/make_samples.py
Names, emails and user names are left out on purpose.
"""

import random
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402

ROWS = 5_000


def save_sample(table, name):
    table = table.dropna(subset=[table.columns[0]])
    if len(table) > ROWS:
        table = table.sample(ROWS, random_state=config.RANDOM_SEED).sort_index()
    table.to_csv(config.SAMPLES_FOLDER / f"{name}.csv", index=False, encoding="utf-8")
    print(f"{name}: {len(table)} rows")


def make_airline_tweets():
    raw = pd.read_csv(config.TRAINING_DATA_FOLDER / "Tweets.csv")
    save_sample(raw[["text", "tweet_created", "airline"]], "airline_tweets")


def make_amazon_reviews():
    raw = pd.read_csv(
        config.TRAINING_DATA_FOLDER / "Datafiniti_Amazon_Consumer_Reviews_of_Amazon_Products_May19.csv"
    )
    table = raw[["reviews.text", "reviews.date", "reviews.rating", "name"]]
    table.columns = ["review_text", "review_date", "rating", "product"]
    save_sample(table, "amazon_reviews")


def make_support_tickets():
    raw = pd.read_csv(config.TRAINING_DATA_FOLDER / "customer_support_tickets.csv")
    # The raw texts contain a placeholder instead of the product name.
    raw["description"] = [
        text.replace("{product_purchased}", product)
        for text, product in zip(raw["Ticket Description"], raw["Product Purchased"])
    ]
    table = raw[["description", "Date of Purchase", "Ticket Type", "Ticket Priority", "Ticket Channel"]]
    table.columns = ["description", "purchase_date", "ticket_type", "priority", "channel"]
    save_sample(table, "support_tickets")


def make_demo_file():
    """Invented comments with known problems, to show and test the red flags."""
    chooser = random.Random(config.RANDOM_SEED)
    # subject: (good things to say, bad things to say)
    subjects = {
        "delivery": (["the parcel arrived a day early", "the courier was polite and careful",
                      "shipping took only two days", "the box was packed very well"],
                     ["the parcel arrived two weeks late", "the courier never called me",
                      "the box was torn and wet", "shipping took far too long"]),
        "battery": (["the battery lasts a full day", "charging takes less than an hour",
                     "battery life is excellent even with heavy use"],
                    ["the battery dies after one hour", "the phone gets hot while charging",
                     "battery life became terrible after the update"]),
        "support": (["customer service solved my problem quickly", "the support agent was friendly",
                     "support gave me a full refund"],
                    ["customer service ignored my emails", "the support agent was rude on the phone",
                     "support kept me waiting for an hour"]),
        "price": (["the price is great for this quality", "it costs less than in other shops",
                   "the discount made it a real bargain"],
                  ["the price is too high for what you get", "the price went up after I ordered",
                   "the discount code did not work"]),
    }
    openings = ["Second order from this shop:", "Bought this for my brother and", "To be honest,",
                "I live in Lahore and", "After one month of use,", "My sister told me about it and",
                "Ordered during the winter sale;", "As a student on a budget I noticed that",
                "Quick update:", "Compared with my old phone shop,"]
    endings = ["I will order again.", "That matters a lot to me.", "My whole family noticed it.",
               "Hope this helps other buyers.", "Let us see how it goes next time.",
               "I wrote to the shop about it.", "The colour is blue, as shown in the photos.",
               "Nothing else to add.", "I expected something different.", "It was a birthday present."]

    # Every combination once, so that ordinary comments are not copies of each other.
    combinations = []
    for good_facts, bad_facts in subjects.values():
        for opening in openings:
            for ending in endings:
                combinations += [(f"{opening} {fact}. {ending}", True) for fact in good_facts]
                combinations += [(f"{opening} {fact}. {ending}", False) for fact in bad_facts]

    rows = []
    days = pd.date_range("2026-01-01", "2026-03-31").strftime("%Y-%m-%d").tolist()
    for text, is_good in chooser.sample(combinations, 360):
        rows.append((text, chooser.choice(days), chooser.choice([4, 5] if is_good else [1, 2])))

    # Planted: 30 copies and 10 slightly changed copies, all on one day
    copied = "Amazing shop, best quality products and super fast delivery, I highly recommend it to everyone"
    rows += [(copied, "2026-02-14", 5)] * 30
    rows += [(f"{copied} {word}", "2026-02-14", 5) for word in
             ["friends", "today", "always", "really", "thanks", "honestly", "again", "truly", "folks", "now"]]
    # Planted: abusive, generic short, Roman Urdu and unusable comments
    rows += [("You are all idiots and this shop is run by a moron", "2026-03-02", 1),
             ("What a bunch of scumbags, give me my money back", "2026-03-09", 1)]
    rows += [("Good product", day, 5) for day in days[:12]]
    rows += [("Delivery bohat late thi aur packing bhi kharab thi", "2026-01-20", 1),
             ("Bohat acha phone hai, battery bhi theek hai", "2026-01-25", 5)]
    rows += [("👍👍👍", "2026-01-11", 5), ("ok", "2026-01-12", 3), (" ", "2026-01-13", 3)]
    chooser.shuffle(rows)
    save_sample(pd.DataFrame(rows, columns=["feedback", "date", "rating"]), "made_up_demo")


if __name__ == "__main__":
    make_airline_tweets()
    make_amazon_reviews()
    make_support_tickets()
    make_demo_file()
