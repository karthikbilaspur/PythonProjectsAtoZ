import random
import os
import json
from datetime import datetime

SAVE_FOLDER = "madlibs_saves"
CUSTOM_STORIES_FILE = "custom_stories.json"

# Make sure save folder exists
if not os.path.exists(SAVE_FOLDER):
    os.makedirs(SAVE_FOLDER)

class MadLibsGame:
    """Main game class that handles stories, input, and saving"""

    def __init__(self):
        self.builtin_stories = self.load_builtin_stories()
        self.custom_stories = self.load_custom_stories()
        self.current_words = {}

    def load_builtin_stories(self):
        """All the default story templates. Each story has a title, blanks, and template"""
        return {
            "space_adventure": {
                "title": "Space Adventure",
                "description": "A silly trip to Mars",
                "blanks": [
                    ("adjective", "Give me an adjective: "),
                    ("noun_plural", "Give me a plural noun: "),
                    ("verb_ing", "Give me a verb ending in -ing: "),
                    ("celebrity", "Name a celebrity: "),
                    ("number", "Give me a number: "),
                    ("adjective2", "Give me another adjective: "),
                    ("food", "Name a type of food: "),
                    ("verb_past", "Give me a verb in past tense: "),
                    ("noun", "Give me a noun: "),
                    ("exclamation", "Give me an exclamation: ")
                ],
                "template": """
                On a {adjective} day, I boarded a rocket full of {noun_plural}.
                We were {verb_ing} through space when suddenly {celebrity} appeared!
                '{exclamation}!' they shouted. 'We only have {number} minutes to eat all the {adjective2} {food}!'
                So we {verb_past} as fast as we could and escaped in a {noun}.
                The end.
                """
            },

            "pirate_tale": {
                "title": "Pirate Tale",
                "description": "Arrr, matey!",
                "blanks": [
                    ("adjective", "Give me an adjective: "),
                    ("noun", "Give me a noun: "),
                    ("body_part", "Name a body part: "),
                    ("verb", "Give me a verb: "),
                    ("adjective2", "Give me another adjective: "),
                    ("liquid", "Name a liquid: "),
                    ("animal", "Name an animal: "),
                    ("verb_ing", "Give me a verb ending in -ing: "),
                    ("place", "Name a place: "),
                    ("noun_plural", "Give me plural nouns: ")
                ],
                "template": """
                Captain {adjective} Beard sailed the seven seas in search of the legendary {noun}.
                His {body_part} was hurt, but he would not {verb} until he found it.
                One {adjective2} night, his crew ran out of {liquid} and had to trade with a {animal}.
                They spent all day {verb_ing} until they reached {place}, where they found chests full of {noun_plural}.
                """
            },

            "school_day": {
                "title": "Crazy School Day",
                "description": "Your average Tuesday",
                "blanks": [
                    ("teacher_name", "Make up a teacher name: "),
                    ("subject", "Name a school subject: "),
                    ("adjective", "Give me an adjective: "),
                    ("noun", "Give me a noun: "),
                    ("verb_ed", "Give me a verb ending in -ed: "),
                    ("food_plural", "Name a plural food: "),
                    ("number", "Give me a number: "),
                    ("noise", "Make a silly noise: "),
                    ("adjective2", "Give me another adjective: "),
                    ("clothing", "Name an article of clothing: ")
                ],
                "template": """
                Today in {subject} class, Mr. {teacher_name} brought a {adjective} {noun} to school.
                The whole class {verb_ed} when it started eating {food_plural}.
                After {number} minutes, it yelled '{noise}!' and put on a {adjective2} {clothing}.
                Best school day ever.
                """
            },

            "cooking_show": {
                "title": "Cooking Show Disaster",
                "description": "Gordon Ramsay would be mad",
                "blanks": [
                    ("chef_name", "Make up a chef name: "),
                    ("adjective", "Give me an adjective: "),
                    ("food", "Name a food: "),
                    ("verb", "Give me a verb: "),
                    ("kitchen_tool", "Name a kitchen tool: "),
                    ("number", "Give me a number: "),
                    ("liquid", "Name a liquid: "),
                    ("adjective2", "Give me another adjective: "),
                    ("animal", "Name an animal: "),
                    ("exclamation", "Give me an exclamation: ")
                ],
                "template": """
                Welcome to Chef {chef_name}'s {adjective} Kitchen!
                Today we're making {food}. First, you {verb} it with a {kitchen_tool}.
                Add {number} cups of {liquid} and mix until {adjective2}.
                Finally, garnish with a tiny {animal} and yell '{exclamation}!' before serving.
                """
            },

            "superhero": {
                "title": "Superhero Origin",
                "description": "With great power comes great laundry",
                "blanks": [
                    ("name", "Give me a silly superhero name: "),
                    ("adjective", "Give me an adjective: "),
                    ("noun", "Give me a noun: "),
                    ("verb_ed", "Give me a verb ending in -ed: "),
                    ("superpower", "Make up a superpower: "),
                    ("villain_name", "Make up a villain name: "),
                    ("place", "Name a place: "),
                    ("number", "Give me a number: "),
                    ("adjective2", "Give me another adjective: "),
                    ("vehicle", "Name a vehicle: ")
                ],
                "template": """
                When a {adjective} {noun} {verb_ed} me, I became {name}!
                My power is {superpower}, which I use to fight {villain_name}.
                Last week I saved {place} from {number} {adjective2} robots.
                I escaped on my trusty {vehicle}. The city is safe again!
                """
            },

            "haunted_house": {
                "title": "Haunted House",
                "description": "Spooky but not really",
                "blanks": [
                    ("adjective", "Give me an adjective: "),
                    ("room", "Name a room in a house: "),
                    ("noise", "Make a spooky noise: "),
                    ("noun", "Give me a noun: "),
                    ("verb_ing", "Give me a verb ending in -ing: "),
                    ("color", "Name a color: "),
                    ("body_part", "Name a body part: "),
                    ("adjective2", "Give me another adjective: "),
                    ("food", "Name a food: "),
                    ("exclamation", "Give me an exclamation: ")
                ],
                "template": """
                The {adjective} house had a {room} where you could hear '{noise}' all night.
                I saw a {noun} {verb_ing} with {color} light coming from its {body_part}.
                It offered me {adjective2} {food} and then vanished.
                '{exclamation}!' I said, and ran home.
                """
            }
        }

    def load_custom_stories(self):
        """Load user created stories from JSON file"""
        if os.path.exists(CUSTOM_STORIES_FILE):
            try:
                with open(CUSTOM_STORIES_FILE, "r") as f:
                    return json.load(f)
            except json.JSONDecodeError:
                print("Warning: Custom stories file corrupted. Starting fresh.")
                return {}
        return {}

    def save_custom_stories(self):
        """Save custom stories to JSON file"""
        with open(CUSTOM_STORIES_FILE, "w") as f:
            json.dump(self.custom_stories, f, indent=4)

    def get_all_stories(self):
        """Combine builtin and custom stories for menu"""
        all_stories = {}
        all_stories.update(self.builtin_stories)
        all_stories.update(self.custom_stories)
        return all_stories

    def display_menu(self):
        """Show main menu"""
        print("\n" + "="*50)
        print(" MAD LIBS GENERATOR DELUXE")
        print("="*50)
        print("1. Play a story")
        print("2. Create custom story")
        print("3. View saved Mad Libs")
        print("4. Delete a save")
        print("5. List all story templates")
        print("6. Quit")
        print("="*50)

    def list_stories(self):
        """Show all available stories with descriptions"""
        stories = self.get_all_stories()
        print("\n--- Available Stories ---")
        for i, (key, story) in enumerate(stories.items(), 1):
            story_type = "Built-in" if key in self.builtin_stories else "Custom"
            print(f"{i}. {story['title']} [{story_type}]")
            print(f" {story['description']}")
        print("-" * 27)
        return list(stories.keys())

    def validate_input(self, prompt, word_type):
        """Keep asking until user gives non-empty input"""
        while True:
            user_input = input(prompt).strip()
            if user_input:
                # Extra validation for numbers
                if word_type == "number":
                    if user_input.isdigit():
                        return user_input
                    else:
                        print("That needs to be a number. Try again.")
                        continue
                return user_input
            print("You can't leave it blank! Try again.")

    def collect_words(self, story):
        """Ask user for each blank in the story"""
        words = {}
        print(f"\n--- {story['title']} ---")
        print("I need some words from you. Don't think too hard!")
        print("-" * 40)

        for word_type, prompt in story["blanks"]:
            words[word_type] = self.validate_input(prompt, word_type)

        return words

    def fill_template(self, template, words):
        """Replace {blanks} with user words"""
        try:
            return template.format(**words)
        except KeyError as e:
            return f"Error: Missing word for {e}. Story template might be broken."

    def save_filled_story(self, title, filled_story, words):
        """Save completed Mad Lib to a file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_title = "".join(c for c in title if c.isalnum() or c in " _-").rstrip()
        filename = f"{safe_title}_{timestamp}.txt"
        filepath = os.path.join(SAVE_FOLDER, filename)

        with open(filepath, "w") as f:
            f.write(f"Title: {title}\n")
            f.write(f"Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Words used: {json.dumps(words)}\n")
            f.write("\n" + "="*50 + "\n")
            f.write(filled_story)
            f.write("\n" + "="*50 + "\n")

        print(f"\nSaved! Your story is in: {filepath}")
        return filepath

    def view_saved_stories(self):
        """List and display saved Mad Libs"""
        files = [f for f in os.listdir(SAVE_FOLDER) if f.endswith(".txt")]
        if not files:
            print("\nNo saved stories yet. Go make one!")
            return

        print("\n--- Your Saved Mad Libs ---")
        for i, file in enumerate(files, 1):
            print(f"{i}. {file}")

        choice = input("\nEnter number to read, or press Enter to go back: ").strip()
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(files):
                filepath = os.path.join(SAVE_FOLDER, files[idx])
                with open(filepath, "r") as f:
                    print("\n" + f.read())
            else:
                print("Invalid number.")

    def delete_save(self):
        """Delete a saved story file"""
        files = [f for f in os.listdir(SAVE_FOLDER) if f.endswith(".txt")]
        if not files:
            print("\nNo saved stories to delete.")
            return

        print("\n--- Delete a Saved Story ---")
        for i, file in enumerate(files, 1):
            print(f"{i}. {file}")

        choice = input("\nEnter number to delete, or press Enter to cancel: ").strip()
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(files):
                filepath = os.path.join(SAVE_FOLDER, files[idx])
                confirm = input(f"Delete {files[idx]}? y/n: ").lower()
                if confirm == 'y':
                    os.remove(filepath)
                    print("Deleted!")
                else:
                    print("Cancelled.")
            else:
                print("Invalid number.")

    def create_custom_story(self):
        """Let user make their own Mad Lib template"""
        print("\n--- Create Your Own Story ---")
        print("Use {word_name} for blanks. Example: 'The {adjective} {noun} ran away.'")

        title = self.validate_input("Story title: ", "text")
        description = self.validate_input("Short description: ", "text")

        print("\nNow enter your story. Use {blank_name} where you want user input.")
        print("Example: On a {adjective} day, I saw a {animal}.")
        template = input("Your story template:\n").strip()

        # Find all {blanks} in the template
        import re
        blanks_found = re.findall(r"\{(\w+)\}", template)
        blanks = []

        print(f"\nFound {len(blanks_found)} blanks. Now write prompts for each:")
        for blank in blanks_found:
            prompt = self.validate_input(f"Prompt for '{blank}': ", "text")
            blanks