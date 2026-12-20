
import random
from pathlib import Path

# ASCII Hangman stages
HANGMAN_STAGES = [
    """
     +---+
     |   |
         |
         |
         |
         |
    =========
    """,
    """
     +---+
     |   |
     O   |
         |
         |
         |
    =========
    """,
    """
     +---+
     |   |
     O   |
     |   |
         |
         |
    =========
    """,
    """
     +---+
     |   |
     O   |
    /|   |
         |
         |
    =========
    """,
    """
     +---+
     |   |
     O   |
    /|\\  |
         |
         |
    =========
    """,
    """
     +---+
     |   |
     O   |
    /|\\  |
    /    |
         |
    =========
    """,
    """
     +---+
     |   |
     O   |
    /|\\  |
    / \\  |
         |
    =========
    """
]


# Load English words from dataset
def load_words():
    file_path = Path(__file__).parent / "words.txt"

    if not file_path.exists():
        print("ERROR: words.txt not found!")
        return []

    with open(file_path, "r", encoding="utf-8") as file:
        words = [
            word.strip().lower()
            for word in file
            if word.strip().isalpha()
            and len(word.strip()) >= 3
        ]

    return words


# Display hidden word
def display_word(secret_word, guessed_letters):
    return " ".join(
        letter if letter in guessed_letters else "_"
        for letter in secret_word
    )


# Start the game
def play_game(words):

    secret_word = random.choice(words)

    guessed_letters = set()
    wrong_attempts = 0
    max_attempts = 6

    print("\n==============================")
    print("       HANGMAN GAME")
    print("==============================")
    print("\nGuess the hidden word!")
    print("You have 6 incorrect attempts.")

    while wrong_attempts < max_attempts:

        print(HANGMAN_STAGES[wrong_attempts])

        print("\nWord:", display_word(
            secret_word, guessed_letters
        ))

        print("Wrong attempts:", wrong_attempts, "/", max_attempts)

        print("Guessed letters:",
              " ".join(sorted(guessed_letters)) or "None")

        guess = input("\nEnter a letter: ").lower().strip()

        if len(guess) != 1 or not guess.isalpha():
            print("Please enter only one alphabet!")
            continue

        if guess in guessed_letters:
            print("You already guessed this letter!")
            continue

        guessed_letters.add(guess)

        if guess in secret_word:
            print("Correct guess!")
        else:
            wrong_attempts += 1
            print("Wrong guess!")

        # Check victory
        if all(letter in guessed_letters for letter in secret_word):
            print("\n" + HANGMAN_STAGES[wrong_attempts])
            print("==============================")
            print("       CONGRATULATIONS!")
            print("          YOU WON!")
            print("==============================")
            print("Secret word:", secret_word)
            return

    # Defeat screen
    print(HANGMAN_STAGES[6])
    print("\n==============================")
    print("          GAME OVER!")
    print("         YOU LOST!")
    print("==============================")
    print("Secret word was:", secret_word)


# Main program
def main():

    words = load_words()

    if not words:
        print("No English words available.")
        print("Please check your words.txt dataset.")
        return

    print("English words loaded:", len(words))

    while True:

        play_game(words)

        choice = input(
            "\nWould you like to play again? (yes/no): "
        ).lower().strip()

        if choice not in ("yes", "y"):
            print("\nThank you for playing Hangman!")
            print("Goodbye!")
            break


if __name__ == "__main__":
    main()
