GUIDANCE = {
 "akiec": ("Actinic keratosis / related keratinizing lesion category", "Arrange a clinician or dermatologist review, especially for a persistent, rough, crusted, bleeding, or changing spot."),
 "bcc": ("Basal cell carcinoma category", "Seek professional skin evaluation. Do not rely on the model result alone to determine diagnosis or treatment."),
 "bkl": ("Benign keratosis category", "A clinician can confirm the nature of a lesion, particularly if it is new, irritated, or changing."),
 "df": ("Dermatofibroma category", "Consider routine professional evaluation if the lesion is changing, symptomatic, or the appearance is uncertain."),
 "mel": ("Melanoma category", "Prompt professional assessment is important for a suspicious or changing pigmented lesion. The AI result is not a diagnosis."),
 "nv": ("Melanocytic nevus category", "Monitor for noticeable changes and consider professional assessment if a lesion changes in size, shape, colour, symptoms, or appearance."),
 "vasc": ("Vascular lesion category", "Professional evaluation can help identify the lesion accurately, especially if it is new, changing, painful, or bleeding."),
}

def get_guidance(label, confidence):
    title, action = GUIDANCE.get(label, ("Skin lesion category", "Consider professional evaluation for any concerning or changing lesion."))
    low = confidence < 0.60
    return {"category_description": title, "next_step": action, "low_confidence": low, "safety_note": "This is an AI classification, not a medical diagnosis. Model confidence is not medical certainty."}
