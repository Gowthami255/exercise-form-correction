# -*- coding: utf-8 -*-
"""
Pre-written feedback phrases in English, Hindi and Kannada.
Used by the Real Time Exercise Correction Web App.
"""

PHRASES = {

    # ---------------- SQUAT FEEDBACK ----------------

    "good_squat": {
        "en": "Good squat! Keep it up.",
        "hi": "अच्छा स्क्वॉट! ऐसे ही जारी रखें।",
        "kn": "ಒಳ್ಳೆಯ ಸ್ಕ್ವಾಟ್! ಮುಂದುವರಿಸಿ."
    },

    "leaning_forward": {
        "en": "You are leaning too far forward. Keep your back straight.",
        "hi": "आप आगे की ओर बहुत झुक रहे हैं। अपनी पीठ सीधी रखें।",
        "kn": "ನೀವು ತುಂಬಾ ಮುಂದಕ್ಕೆ ಬಾಗಿದ್ದೀರಿ. ನಿಮ್ಮ ಬೆನ್ನನ್ನು ನೇರವಾಗಿ ಇರಿಸಿ."
    },

    "too_deep": {
        "en": "That was too deep. Ease up slightly.",
        "hi": "यह बहुत नीचे था। थोड़ा ऊपर आएं।",
        "kn": "ಅದು ತುಂಬಾ ಆಳವಾಗಿತ್ತು. ಸ್ವಲ್ಪ ಮೇಲೆ ಬನ್ನಿ."
    },


    # ---------------- PUSH-UP FEEDBACK ----------------

    "good_pushup": {
        "en": "Good push-up! Nice form.",
        "hi": "अच्छा पुश-अप! बढ़िया फॉर्म।",
        "kn": "ಒಳ್ಳೆಯ ಪುಶ್-ಅಪ್! ಚೆನ್ನಾಗಿದೆ."
    },

    "hips_sagging": {
        "en": "Your hips are sagging. Keep your back straight.",
        "hi": "आपके कूल्हे झुक रहे हैं। पीठ सीधी रखें।",
        "kn": "ನಿಮ್ಮ ಸೊಂಟ ಕುಸಿಯುತ್ತಿದೆ. ಬೆನ್ನನ್ನು ನೇರವಾಗಿ ಇರಿಸಿ."
    },

    "shallow_pushup": {
        "en": "Go lower. Bend your elbows more.",
        "hi": "और नीचे जाएं, कोहनी ज्यादा मोड़ें।",
        "kn": "ಇನ್ನೂ ಕೆಳಗೆ ಹೋಗಿ, ಮೊಣಕೈ ಹೆಚ್ಚು ಬಗ್ಗಿಸಿ."
    },

    "body_alignment": {
        "en": "Keep your body straight. Do not raise or drop your hips.",
        "hi": "अपने शरीर को सीधा रखें। कूल्हों को ऊपर या नीचे न करें।",
        "kn": "ನಿಮ್ಮ ದೇಹವನ್ನು ನೇರವಾಗಿ ಇರಿಸಿ. ಸೊಂಟವನ್ನು ಮೇಲೆ ಅಥವಾ ಕೆಳಗೆ ಎತ್ತಬೇಡಿ."
    },


    # ---------------- PLANK FEEDBACK ----------------

    "plank_good": {
        "en": "Good plank! Keep holding.",
        "hi": "अच्छा प्लैंक, ऐसे ही बने रहें।",
        "kn": "ಒಳ್ಳೆಯ ಪ್ಲ್ಯಾಂಕ್, ಹಾಗೇ ಮುಂದುವರಿಸಿ."
    },

    "plank_hips_high": {
        "en": "Lower your hips a little.",
        "hi": "अपने कूल्हे थोड़ा नीचे करें।",
        "kn": "ನಿಮ್ಮ ಸೊಂಟವನ್ನು ಸ್ವಲ್ಪ ಕೆಳಗೆ ಇಳಿಸಿ."
    },

    "plank_hips_low": {
        "en": "Lift your hips. Don't let them sag.",
        "hi": "कूल्हे ऊपर उठाएं, झुकने न दें।",
        "kn": "ಸೊಂಟವನ್ನು ಮೇಲಕ್ಕೆ ಎತ್ತಿ, ಕುಸಿಯಲು ಬಿಡಬೇಡಿ."
    }

}


# ---------------- EXERCISE FEEDBACK KEYS ----------------

KEYS_BY_EXERCISE = {

    "squat": [
        "good_squat",
        "leaning_forward",
        "too_deep"
    ],

    "pushup": [
        "good_pushup",
        "hips_sagging",
        "shallow_pushup",
        "body_alignment"
    ],

    "plank": [
        "plank_good",
        "plank_hips_high",
        "plank_hips_low"
    ]

}