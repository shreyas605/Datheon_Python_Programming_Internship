
import streamlit as st
import random
import string
from pathlib import Path

# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="Hangman Pro | Word Challenge",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================
# PROFESSIONAL CSS DESIGN
# =====================================

st.markdown("""
<style>

.stApp {
    background: #0b1220;
    color: #f1f5f9;
}

.block-container {
    max-width: 100% !important;
    padding: 2rem 4rem !important;
}

.hero {
    background: linear-gradient(120deg,#142b35,#123d36);
    border: 1px solid #24634f;
    border-radius: 22px;
    padding: 35px;
    text-align: center;
    margin-bottom: 28px;
}

.hero h1 {
    color: white;
    font-size: 45px;
    font-weight: 900;
}

.hero p {
    color: #a7c9bc;
    font-size: 17px;
    letter-spacing: 3px;
}

.panel {
    background: #141f30;
    border: 1px solid #26364b;
    padding: 25px;
    border-radius: 18px;
    margin-bottom: 18px;
}

.word {
    font-size: 38px;
    font-weight: 900;
    letter-spacing: 12px;
    text-align: center;
    color: #62e6a5;
    padding: 25px 5px;
}

.stButton button {
    background: #183c35;
    color: #ffffff;
    border: 1px solid #32866b;
    border-radius: 10px;
    font-weight: bold;
    min-height: 45px;
}

.stButton button:hover {
    background: #24634f;
    color: white;
    border-color: #62e6a5;
}

[data-testid="stMetric"] {
    background: #172638;
    border: 1px solid #29445a;
    padding: 15px;
    border-radius: 12px;
}

[data-testid="stMetricValue"] {
    color: #62e6a5;
}

h1, h2, h3 {
    color: #f1f5f9;
}

footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)

# =====================================
# LOAD ENGLISH DATASET
# =====================================

@st.cache_data
def load_words():

    file_path = Path(__file__).parent / "words.txt"

    with open(file_path, "r", encoding="utf-8") as file:

        return [
            word.strip().lower()
            for word in file
            if word.strip().isalpha()
            and len(word.strip()) >= 3
        ]

try:
    words = load_words()

except FileNotFoundError:
    st.error("words.txt not found! Please add the dataset.")
    st.stop()

if not words:
    st.error("No valid English words found.")
    st.stop()

# =====================================
# HANGMAN DRAWINGS
# =====================================

HANGMAN_STAGES = [
""" +---+
 |   |
     |
     |
     |
     |
=========""",
""" +---+
 |   |
 O   |
     |
     |
     |
=========""",
""" +---+
 |   |
 O   |
 |   |
     |
     |
=========""",
""" +---+
 |   |
 O   |
/|   |
     |
     |
=========""",
""" +---+
 |   |
 O   |
/|\\  |
     |
     |
=========""",
""" +---+
 |   |
 O   |
/|\\  |
/    |
     |
=========""",
""" +---+
 |   |
 O   |
/|\\  |
/ \\  |
     |
========="""
]

# =====================================
# GAME INITIALIZATION
# =====================================

def new_game():

    low, high = {
        "Easy": (3, 5),
        "Medium": (4, 7),
        "Hard": (7, 15)
    }[st.session_state.difficulty]

    available_words = [
        word for word in words
        if low <= len(word) <= high
    ]

    if not available_words:
        available_words = words

    st.session_state.secret = random.choice(
        available_words
    )

    st.session_state.guessed = set()
    st.session_state.wrong = 0
    st.session_state.finished = False
    st.session_state.result = None

# =====================================
# SESSION STATE
# =====================================

if "difficulty" not in st.session_state:
    st.session_state.difficulty = "Medium"

if "score" not in st.session_state:
    st.session_state.score = 0

if "wins" not in st.session_state:
    st.session_state.wins = 0

if "losses" not in st.session_state:
    st.session_state.losses = 0

if "streak" not in st.session_state:
    st.session_state.streak = 0

if "secret" not in st.session_state:
    new_game()

# =====================================
# HEADER
# =====================================

st.markdown("""
<div class="hero">

<h1>🎯 HANGMAN PRO</h1>

<p>THINK SMART • GUESS RIGHT • WIN BIG</p>

</div>
""", unsafe_allow_html=True)

# =====================================
# SIDEBAR SETTINGS
# =====================================

with st.sidebar:

    st.title("⚙️ GAME SETTINGS")

    difficulty = st.selectbox(
        "Select Difficulty",
        ["Easy", "Medium", "Hard"],
        index=["Easy", "Medium", "Hard"].index(
            st.session_state.difficulty
        )
    )

    if difficulty != st.session_state.difficulty:

        st.session_state.difficulty = difficulty
        new_game()
        st.rerun()

    st.divider()

    st.subheader("📊 PLAYER STATISTICS")

    st.metric("Total Score", st.session_state.score)
    st.metric("Games Won", st.session_state.wins)
    st.metric("Games Lost", st.session_state.losses)
    st.metric("Win Streak", st.session_state.streak)

    st.divider()

    st.caption("HANGMAN PRO | VERSION 2.0")

# =====================================
# GAME INFORMATION
# =====================================

secret = st.session_state.secret
guessed = st.session_state.guessed
wrong = st.session_state.wrong

# =====================================
# MAIN GAME LAYOUT
# =====================================

left, right = st.columns([1, 1.2])

with left:

    st.markdown(
        '<div class="panel">',
        unsafe_allow_html=True
    )

    st.subheader("🪢 HANGMAN ARENA")

    st.code(
        HANGMAN_STAGES[wrong],
        language="text"
    )

    st.markdown('</div>', unsafe_allow_html=True)

with right:

    st.markdown(
        '<div class="panel">',
        unsafe_allow_html=True
    )

    st.subheader("🎮 GAME STATUS")

    col1, col2 = st.columns(2)

    col1.metric("Mistakes", f"{wrong}/6")
    col2.metric("Remaining", 6 - wrong)

    st.progress((6 - wrong) / 6)

    st.markdown("**Guessed Letters**")

    st.write(
        ", ".join(sorted(guessed)).upper()
        if guessed else "None"
    )

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="panel">',
        unsafe_allow_html=True
    )

    st.subheader("🔤 SECRET WORD")

    display = " ".join(
        letter.upper() if letter in guessed else "_"
        for letter in secret
    )

    st.markdown(
        f'<div class="word">{display}</div>',
        unsafe_allow_html=True
    )

    st.markdown('</div>', unsafe_allow_html=True)

# =====================================
# CHECK WIN / LOSS
# =====================================

won = all(
    letter in guessed
    for letter in secret
)

if won and not st.session_state.finished:

    st.session_state.finished = True
    st.session_state.result = "win"

    st.session_state.wins += 1
    st.session_state.streak += 1

    st.session_state.score += max(
        10, 100 - wrong * 10
    )

    st.balloons()

if wrong >= 6 and not st.session_state.finished:

    st.session_state.finished = True
    st.session_state.result = "loss"

    st.session_state.losses += 1
    st.session_state.streak = 0

# =====================================
# RESULT DISPLAY
# =====================================

if st.session_state.finished:

    if st.session_state.result == "win":

        st.success(
            f"🏆 YOU WON! Secret word: {secret.upper()}"
        )

    else:

        st.error(
            f"GAME OVER! Secret word: {secret.upper()}"
        )

    if st.button(
        "🔄 PLAY NEW GAME",
        use_container_width=True
    ):

        new_game()
        st.rerun()

# =====================================
# INTERACTIVE KEYBOARD
# =====================================

else:

    st.markdown("## ⌨️ CHOOSE YOUR LETTER")

    letters = string.ascii_uppercase

    for start in range(0, 26, 7):

        cols = st.columns(7)

        for col, letter in zip(
            cols,
            letters[start:start + 7]
        ):

            with col:

                if st.button(
                    letter,
                    key=f"guess_{letter}",
                    disabled=letter.lower() in guessed,
                    use_container_width=True
                ):

                    guessed.add(letter.lower())

                    if letter.lower() not in secret:

                        st.session_state.wrong += 1

                    st.rerun()

# =====================================
# FOOTER
# =====================================

st.divider()

st.markdown(
    """
    <div style="text-align:center;color:#8ca3b5;padding:15px;">
    🎯 HANGMAN PRO | ENGLISH WORD CHALLENGE<br>
    Developed using Python and Streamlit
    </div>
    """,
    unsafe_allow_html=True
)
