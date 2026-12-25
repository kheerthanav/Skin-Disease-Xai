# DermaXAI – Explainable AI-Based Skin Disease Detection and Decision Support System

DermaXAI is an AI-powered skin disease detection and decision support system developed using Deep Learning and Explainable Artificial Intelligence (XAI). The system analyzes uploaded skin images and classifies them into seven different skin disease categories using a fine-tuned EfficientNetB2 model.

To improve transparency and interpretability, DermaXAI integrates **Grad-CAM (Gradient-weighted Class Activation Mapping)** to generate visual heatmaps highlighting image regions that contributed to the model's predictions. This helps users understand how the AI model arrives at its classification results.

### Key Features

- **AI-Based Skin Disease Classification:** Detects and classifies skin conditions into seven categories.
- **Deep Learning Model:** Uses EfficientNetB2 with Class-Balanced Focal Loss.
- **Explainable AI:** Implements Grad-CAM to visualize regions influencing model predictions.
- **Prediction Confidence:** Displays prediction probabilities and class-wise confidence scores.
- **PDF Report Generation:** Generates downloadable skin analysis reports with prediction details and Grad-CAM explanations.
- **Analysis Dashboard:** Provides access to previous analyses and monitoring statistics.
- **Healthcare Guidance:** Offers condition-related health information and general care guidance.
- **Nearby Care Finder:** Helps users locate nearby healthcare facilities.

### Technology Stack

- **Programming Language:** Python
- **Deep Learning:** TensorFlow / Keras
- **Model Architecture:** EfficientNetB2
- **Explainable AI:** Grad-CAM
- **Backend:** Flask
- **Frontend:** HTML, CSS, JavaScript
- **Database:** SQLite
- **Visualization:** ReportLab, Grad-CAM heatmaps

### Project Objective

The primary objective of DermaXAI is to develop a transparent and accessible AI-assisted skin disease classification system that combines deep learning predictions with visual explanations and healthcare decision-support features.

By integrating Explainable AI, the project aims to make model predictions easier to inspect and understand rather than presenting classification results as unexplained outputs.

### Disclaimer

DermaXAI is an academic project intended for educational and research purposes. Its predictions are AI-generated and should not be considered a medical diagnosis or a replacement for professional dermatological consultation.
