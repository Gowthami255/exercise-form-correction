from gtts import gTTS
import os

# Pre-written feedback phrases per language.
# Add more keys here as you add more feedback types.
FEEDBACK_PHRASES = {
    "good_squat": {
        "en": "Good squat! Keep it up.",
        "hi": "अच्छा स्क्वॉट! ऐसे ही जारी रखें।",
        "kn": "ಒಳ್ಳೆಯ ಸ್ಕ್ವಾಟ್! ಮುಂದುವರಿಸಿ.",
    },
    "leaning_forward": {
        "en": "You are leaning too far forward. Keep your back straight.",
        "hi": "आप आगे की ओर बहुत झुक रहे हैं। अपनी पीठ सीधी रखें।",
        "kn": "ನೀವು ತುಂಬಾ ಮುಂದಕ್ಕೆ ಬಾಗಿದ್ದೀರಿ. ನಿಮ್ಮ ಬೆನ್ನನ್ನು ನೇರವಾಗಿ ಇರಿಸಿ.",
    },
    "too_shallow": {
        "en": "Go lower for a proper squat.",
        "hi": "सही स्क्वॉट के लिए और नीचे जाएं।",
        "kn": "ಸರಿಯಾದ ಸ್ಕ್ವಾಟ್‌ಗಾಗಿ ಇನ್ನೂ ಕೆಳಗೆ ಹೋಗಿ.",
    },
}

# gTTS language codes
LANG_CODES = {"en": "en", "hi": "hi", "kn": "kn"}


def speak_feedback(feedback_key, language="en"):
    """Generate and play a spoken feedback message in the chosen language."""
    if feedback_key not in FEEDBACK_PHRASES:
        print(f"No phrase defined for '{feedback_key}'")
        return

    text = FEEDBACK_PHRASES[feedback_key][language]
    lang_code = LANG_CODES[language]

    tts = gTTS(text=text, lang=lang_code)
    filename = f"feedback_{feedback_key}_{language}.mp3"
    tts.save(filename)

    print(f"Saved: {filename}  |  Text: {text}")

    # Play it (Windows: opens with default media player)
    os.system(f'start {filename}')


if __name__ == "__main__":
    print("Testing voice feedback in English, Hindi, and Kannada...\n")
    speak_feedback("good_squat", "en")
    speak_feedback("good_squat", "hi")
    speak_feedback("good_squat", "kn")
