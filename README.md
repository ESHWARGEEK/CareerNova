# 🩸 AI-Powered Fingerprint Blood Group Prediction

This project is an advanced **web application** that predicts a person's blood group (ABO/Rh system) from a fingerprint image.  
It leverages a **hybrid AI model** that combines the pattern recognition power of Convolutional Neural Networks (CNNs) with the semantic search capabilities of a vector database, providing a **robust and nuanced prediction**.

The results are explained in simple, easy-to-understand language by a **Large Language Model (LLM)** powered by the **Groq API**, making the technology accessible to non-technical users.

---

# Results

![Result - 1](<results/Screenshot 2025-09-08 191124.png>)
![Result - 2](<results/Screenshot 2025-09-08 191306.png>)

## 📋 Table of Contents

- [✨ Key Features](#-key-features)
- [⚙️ How It Works (Architecture)](#️-how-it-works-architecture)
- [💻 Technology Stack](#-technology-stack)
- [🚀 Setup and Installation](#-setup-and-installation)
- [📖 Usage](#-usage)
- [🧠 The Prediction Logic Explained](#-the-prediction-logic-explained)
- [📁 Project Structure](#-project-structure)
- [🔮 Future Improvements](#-future-improvements)
- [⚠️ Disclaimer](#️-disclaimer)

---

## ✨ Key Features

- **Hybrid Prediction Model**: Utilizes a dual-path system for high accuracy:
  - **Path A (CNN Ensemble)**: An ensemble of three models (**ResNet50**, **EfficientNet-B0**, **ConvNeXt-Tiny**) vote for a classification.
  - **Path B (Vector Search)**: A fine-tuned **DINO (ViT-B/16)** model generates a unique **768-dimensional embedding** for the fingerprint.
- **Vector Database**: Uses **MongoDB Atlas Vector Search** for high-speed, scalable, and accurate similarity search on the 768-D embeddings.
- **🧠 LLM-Powered Explanations**: Integrates with the **Groq API** (using the `openai/gpt-oss-20b` model) to provide clear, natural-language explanations of the predicted blood group, including facts, population statistics, and a medical disclaimer.
- **Human-in-the-Loop Learning**: Features a "Submit Correction" button. This system uses a **persistent MongoDB-backed session** to store the user's last embedding, allowing them to reliably submit a correction. The new, verified embedding is then saved to the MongoDB collection to improve future model accuracy.
- **Advanced Image Preprocessing**: Automatically applies several techniques to standardize images:
  - Grayscale Conversion & Binarization
  - **CLAHE** (Contrast Limited Adaptive Histogram Equalization) for detail enhancement.
  - **Blur Detection** (using Laplacian variance) to warn users about low-quality images.
- **Smart Fusion Logic**: A priority-based threshold (80%) is used to combine predictions. If the CNN ensemble is less than 80% confident, the system intelligently defaults to the more robust vector search result.

---

## ⚙️ How It Works (Architecture)

1.  **Image Upload & Preprocessing**

    - A user uploads an image (`.png`, `.jpg`, `.jpeg`, or `.bmp`).
    - The image is converted to binary and enhanced using **CLAHE**.
    - A blur check is performed.

2.  **Dual-Path Prediction**

    - The preprocessed image is sent down two paths simultaneously:
    - **Path A (CNN Ensemble)**: The image is fed to `ResNet50`, `EfficientNet-B0`, and `ConvNeXt-Tiny`. Their outputs are averaged to get a `CNN_Prediction` and `CNN_Confidence`.
    - **Path B (Vector Similarity Search)**: The image is fed into the fine-tuned **DINO (ViT-B/16)** model, which generates a **768-dimensional vector embedding**. This embedding is used to query the **MongoDB Atlas** database using a `$vectorSearch` aggregation pipeline.

3.  **Prediction Fusion Logic**

    - The system uses a smart `combine_predictions` function:
    - **Rule 1**: If the `CNN_Confidence` is **less than 80%**, the system discards the CNN result and **defaults to the `Vector_Prediction`**.
    - **Rule 2**: If the `CNN_Confidence` is **80% or greater**, the `CNN_Prediction` is used as the primary result.

4.  **Result & Explanation**

    - The final predicted blood group is sent to the **Groq API** (`openai/gpt-oss-20b` model) with a detailed prompt.
    - Groq's LLM generates a multi-paragraph, easy-to-understand explanation.

5.  **Feedback Loop (Human-in-the-Loop)**
    - When the user uploads an image, the generated **768-D embedding** is stored in their **MongoDB-backed session** (which persists for 7 days).
    - If the user clicks "Submit Correction," the application retrieves this embedding from the session and inserts it into the main `fingerprints` collection in MongoDB with the correct label.

---

## 💻 Technology Stack

- **Backend**: **Flask**, **Flask-Session** (with MongoDB backend)
- **ML / AI Framework**: **PyTorch**, `torch.hub` (for DINO)
- **CNN Models**: ResNet50, EfficientNet-B0, ConvNeXt-Tiny
- **Embedding Model**: **DINO (ViT-B/16)** (loaded locally from `.pth` file)
- **Vector Database**: **MongoDB Atlas** (using `pymongo`)
- **LLM Provider**: **Groq API** (using `groq`)
- **Image Processing**: **OpenCV**, **Pillow (PIL)**
- **Data Handling**: NumPy
- **Environment**: `python-dotenv`

---

## 🚀 Setup and Installation

### Prerequisites

- Python 3.9+
- A **MongoDB Atlas URI** (e.g., `mongodb+srv://...`).
- Database & Collection names (you will set these in your `.env` file).
- A **Groq API Key**.

### Step 1: Clone the Repository

````bash
git clone [https://github.com/ESHWARGEEK/Fingerprint_based_blood_group_prediction_using_embeddings.git]
cd fingerprint-blood-group

### Step 2: Setup Python Environment
```bash
python -m venv venv
source venv/bin/activate  #windows: venv\Scripts\activate
````

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Setup MongoDB Atlas Database

```json
{
  "fields": [
    {
      "type": "vector",
      "path": "embedding",
      "numDimensions": 768,
      "similarity": "cosine"
    }
  ]
}
```

### Step 5: Place Pre-trained Models

####Create models/ folder at root and add:

####ResNet50_best.pth
####EfficientNet_best.pth
####ConvNeXt_best.pth

###Step 6: Configure Environment Variables

####Create .env file:

```bash
GROQ_API_KEY="your-groq-api-key-here"
FLASK_SECRET_KEY="a-very-strong-random-secret-key"
```

###Step 7: Run Application

```bash
flask run --port=8000
```

#### Navigate to 👉 http://127.0.0.1:8000

## 📖 Usage

1. Go to homepage
2. Upload fingerprint image
3. Click **Predict**
4. View result, confidence chart, and AI explanation
5. If wrong → select correct label & submit correction

---

## 🧠 The Prediction Logic Explained

The **`combine_predictions`** function fuses CNN and vector search outputs:

- ✅ **CNN ≥ 85%** → CNN prediction used
- 🔄 **CNN < 85%** → Use vector DB result
- 🤝 **Agreement** → Average confidences
- ⚖️ **Conflict** → Higher-confidence model overrides

---

## 📁 Project Structure

```bash
.
├── app.py               # Flask main app
├── requirements.txt     # Dependencies
├── .env                 # Env vars (keys)
├── models/              # Pre-trained model weights
│   ├── ResNet50_best.pth
│   ├── EfficientNet_best.pth
│   └── ConvNeXt_best.pth
├── static/              # CSS, JS, assets
│   ├── css/
│   └── js/
└── templates/           # HTML templates
    └── index.html
```

---

## 🔮 Future Improvements

- REST API endpoints for programmatic access
- Batch processing (ZIP uploads)
- Convert models to **ONNX / TensorRT** for faster inference
- Enhanced UI with **React or Vue.js**

---

## ⚠️ Disclaimer

This is an **experimental research project** and should **NOT** be used for actual medical diagnosis.  
Blood group identification must be performed by **certified medical professionals**.  
The predictions here are for **educational and demonstration purposes only**.
