
from pathlib import Path
import json, uuid

from flask import Flask, jsonify, render_template, request, send_file
from flask_cors import CORS

from database.db import (
    init_db, add_analysis, list_analyses,
    delete_analysis, stats, get_analysis
)
from services.predictor import predict, get_model
from services.gradcam import make_gradcam, save_gradcam
from services.guidance import get_guidance
from services.care_finder import search as care_search

from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Image as RLImage, Table, TableStyle
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
REPORT_DIR = BASE_DIR / "static" / "reports"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static")
)

app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

CORS(app)
init_db()

ALLOWED = {"image/jpeg", "image/png", "image/jpg"}


def public_record(r):
    r = dict(r)
    r["probabilities"] = json.loads(r["probabilities"])
    r["image_url"] = f"/static/uploads/{r['image_filename']}"
    r["gradcam_url"] = (
        f"/static/reports/{r['gradcam_filename']}"
        if r.get("gradcam_filename") else None
    )
    return r


@app.get("/")
def index():
    return render_template("index.html", page="home")


@app.get("/dashboard")
def dashboard():
    return render_template("dashboard.html", page="dashboard")


@app.get("/result")
def result():
    return render_template("result.html", page="result")


@app.get("/monitoring")
def monitoring():
    return render_template("monitoring.html", page="monitoring")


@app.get("/library")
def library():
    return render_template("library.html", page="library")


@app.get("/insights")
def insights():
    return render_template("insights.html", page="insights")


@app.get("/privacy")
def privacy():
    return render_template("privacy.html", page="privacy")


@app.get("/reports")
def reports():
    return render_template("reports.html", page="reports")


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "model_ready": (
            BASE_DIR / "model" /
            "EfficientNetB2_ClassBalancedFocal_BEST.keras"
        ).exists(),
        "class_mapping_ready": (
            BASE_DIR / "model" /
            "class_mapping_final.json"
        ).exists()
    })


@app.get("/api/stats")
def api_stats():
    return jsonify(stats())


@app.post("/api/predict")
def api_predict():

    file = request.files.get("image")

    if not file or not file.filename:
        return jsonify({
            "error": "Please upload an image."
        }), 400

    if file.mimetype not in ALLOWED:
        return jsonify({
            "error": "Only JPG, JPEG and PNG images are supported."
        }), 400

    ext = Path(file.filename).suffix.lower() or ".jpg"

    image_name = f"{uuid.uuid4().hex}{ext}"
    image_path = UPLOAD_DIR / image_name

    file.save(image_path)

    try:

        prediction, batch, pil = predict(image_path)

        model = get_model()

        cam = make_gradcam(
            model,
            batch,
            prediction["class_index"]
        )

        grad_name = f"{Path(image_name).stem}_gradcam.jpg"

        save_gradcam(
            pil,
            cam,
            REPORT_DIR / grad_name
        )

        guidance = get_guidance(
            prediction["predicted_class"],
            prediction["confidence"]
        )

        analysis_id = add_analysis(
            image_name,
            prediction["predicted_class"],
            prediction["confidence"],
            prediction["probabilities"],
            grad_name
        )

        return jsonify({
            "id": analysis_id,
            **prediction,
            "guidance": guidance,
            "image_url": f"/static/uploads/{image_name}",
            "gradcam_url": f"/static/reports/{grad_name}"
        })

    except Exception as exc:

        image_path.unlink(missing_ok=True)

        return jsonify({
            "error": str(exc)
        }), 500


# ==========================================
# PDF REPORT GENERATION
# ==========================================

@app.post("/api/reports/<int:analysis_id>")
def generate_report(analysis_id):

    row = get_analysis(analysis_id)

    if not row:
        return jsonify({
            "error": "Analysis not found"
        }), 404

    pdf_path = REPORT_DIR / f"analysis_report_{analysis_id}.pdf"

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="SmallMuted",
            parent=styles["BodyText"],
            fontSize=9,
            textColor=colors.HexColor("#63757a"),
            leading=13
        )
    )

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        rightMargin=42,
        leftMargin=42,
        topMargin=42,
        bottomMargin=42
    )

    story = [
        Paragraph("DermaXAI", styles["Title"]),
        Paragraph("AI Skin Analysis Report", styles["Heading2"]),
        Spacer(1, 12)
    ]

    story += [
        Paragraph(
            f"Analysis ID: {row['id']}",
            styles["SmallMuted"]
        ),
        Paragraph(
            f"Date: {row['created_at']}",
            styles["SmallMuted"]
        ),
        Spacer(1, 16)
    ]

    # Original uploaded image
    image_path = UPLOAD_DIR / row["image_filename"]

    if image_path.exists():

        img = RLImage(
            str(image_path),
            width=3.2 * inch,
            height=3.2 * inch,
            kind="proportional"
        )

        story += [
            img,
            Spacer(1, 12)
        ]

    # AI Prediction
    story += [
        Paragraph("AI Prediction", styles["Heading2"]),

        Paragraph(
            f"Predicted category: <b>{row['prediction']}</b>",
            styles["BodyText"]
        ),

        Paragraph(
            f"Model confidence: <b>{row['confidence'] * 100:.1f}%</b>",
            styles["BodyText"]
        ),

        Spacer(1, 12)
    ]

    # Probability distribution
    probs = json.loads(row["probabilities"])

    data = [
        ["Class", "Probability"]
    ] + [
        [k.upper(), f"{v * 100:.1f}%"]
        for k, v in sorted(
            probs.items(),
            key=lambda x: x[1],
            reverse=True
        )
    ]

    table = Table(
        data,
        colWidths=[2.4 * inch, 1.5 * inch]
    )

    table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#e5f5f0")
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#dfe8e6")
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                7
            )
        ])
    )

    story += [
        table,
        Spacer(1, 16)
    ]

    # ==========================================
    # IMPROVED GRAD-CAM EXPLANATION
    # ==========================================

    grad_path = (
        REPORT_DIR / row["gradcam_filename"]
        if row.get("gradcam_filename")
        else None
    )

    if grad_path and grad_path.exists():

        predicted_class = str(
            row["prediction"]
        ).upper()

        confidence = row["confidence"] * 100

        story += [

            Paragraph(
                "Grad-CAM Explanation",
                styles["Heading2"]
            ),

            Paragraph(
                "Grad-CAM (Gradient-weighted Class Activation "
                "Mapping) provides a visual explanation of the "
                "deep learning model's prediction by highlighting "
                "image regions that contributed most strongly "
                "to the selected class.",
                styles["BodyText"]
            ),

            Spacer(1, 8),

            RLImage(
                str(grad_path),
                width=3.2 * inch,
                height=3.2 * inch,
                kind="proportional"
            ),

            Spacer(1, 8),

            Paragraph(
                f"<b>Prediction being explained:</b> {predicted_class}",
                styles["BodyText"]
            ),

            Paragraph(
                f"<b>Model confidence:</b> {confidence:.1f}%",
                styles["BodyText"]
            ),

            Spacer(1, 8),

            Paragraph(
                "<b>Understanding the heatmap:</b>",
                styles["BodyText"]
            ),

            Paragraph(
                "Warmer colours, such as red and yellow, generally "
                "indicate regions with higher model activation, "
                "while cooler colours, such as blue, indicate "
                "lower activation. These regions show which parts "
                "of the image influenced the selected prediction.",
                styles["BodyText"]
            ),

            Spacer(1, 8),

            Paragraph(
                "<b>Prediction interpretation:</b>",
                styles["BodyText"]
            ),

            Paragraph(
                "The heatmap allows the user to visually inspect "
                "whether the model's activation is concentrated "
                "around the visible skin lesion or extends to "
                "unrelated image regions. This provides additional "
                "insight into how the model arrived at its "
                f"prediction of {predicted_class}.",
                styles["BodyText"]
            ),

            Spacer(1, 8),

            Paragraph(
                "<b>Important limitation:</b>",
                styles["BodyText"]
            ),

            Paragraph(
                "Grad-CAM visualizes model activation and does not "
                "identify confirmed cancerous features or establish "
                "a medical diagnosis. The highlighted regions should "
                "be interpreted as supporting information about "
                "the model's behaviour, not as proof of the "
                "predicted skin condition.",
                styles["BodyText"]
            ),

            Spacer(1, 16)
        ]

    # Model Information
    story += [

        Paragraph(
            "Model Information",
            styles["Heading2"]
        ),

        Paragraph(
            "EfficientNetB2 · Input 260×260×3 · 7 classes · "
            "Class-Balanced Focal Loss · Grad-CAM explainability · "
            "Reported test accuracy: 80.94%",
            styles["BodyText"]
        ),

        Spacer(1, 14),

        Paragraph(
            "Safety notice",
            styles["Heading2"]
        ),

        Paragraph(
            "This report contains an AI-assisted image "
            "classification result and is not a medical diagnosis. "
            "Model confidence is not medical certainty. Seek "
            "professional evaluation for concerning, persistent, "
            "painful, bleeding, or changing skin findings.",
            styles["BodyText"]
        )
    ]

    doc.build(story)

    return jsonify({
        "report_url": (
            f"/static/reports/analysis_report_{analysis_id}.pdf"
        )
    })


# ==========================================
# REPORT HISTORY
# ==========================================

@app.get("/api/reports")
def report_history():

    rows = list_analyses()

    return jsonify([
        {
            **x,
            "report_url": (
                f"/static/reports/analysis_report_{x['id']}.pdf"
                if (
                    REPORT_DIR /
                    f"analysis_report_{x['id']}.pdf"
                ).exists()
                else None
            )
        }
        for x in rows
    ])


# ==========================================
# ANALYSIS HISTORY
# ==========================================

@app.get("/api/history")
def history():

    return jsonify([
        public_record(x)
        for x in list_analyses()
    ])


@app.delete("/api/history/<int:analysis_id>")
def remove_history(analysis_id):

    row = delete_analysis(analysis_id)

    if not row:
        return jsonify({
            "error": "Record not found"
        }), 404

    for sub, key in [
        ("uploads", "image_filename"),
        ("reports", "gradcam_filename")
    ]:

        if row.get(key):

            (
                BASE_DIR / "static" / sub / row[key]
            ).unlink(missing_ok=True)

    return jsonify({
        "deleted": True
    })


# ==========================================
# NEARBY CARE FINDER
# ==========================================

@app.get("/api/care")
def care():

    try:

        lat = float(request.args["lat"])
        lon = float(request.args["lon"])

        radius = int(
            request.args.get("radius", 5000)
        )

        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Invalid coordinates")

        return jsonify({
            "results": care_search(lat, lon, radius),
            "source": "OpenStreetMap / Overpass",
            "location_used": (
                "only after user requested nearby care"
            )
        })

    except Exception as exc:

        return jsonify({
            "error": f"Nearby care search failed: {exc}"
        }), 502


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
