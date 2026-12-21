# OTD – AI Clothing Recognition

An AI-powered clothing recognition service built using FashionCLIP, Hugging Face Transformers, PyTorch, OpenCV and FastAPI.

## Project Overview

This service identifies clothing categories and estimates clothing attributes from uploaded images for the OTD Digital Closet application.

## Features

- Clothing category classification
- Dominant and secondary colour detection
- Pattern recognition
- Sleeve and neckline detection
- Style classification
- Material estimation
- REST API for image-based predictions

## Technologies

- Python
- FashionCLIP
- Hugging Face Transformers
- PyTorch
- OpenCV
- NumPy
- FastAPI
- Uvicorn

## Project Structure

```text
kundana-clothing-recognition/
├── src/
│   ├── attribute_detector.py
│   ├── clothing_classifier.py
│   ├── color_detector.py
│   ├── material_detector.py
│   ├── model_manager.py
│   ├── pattern_detector.py
│   └── style_detector.py
├── dataset/
├── reports/
├── scripts/
├── tests/
├── api.py
├── main.py
├── requirements.txt
└── README.md
```

## Installation

```bash
pip install -r requirements.txt
```

## Run the AI Recognition API

```bash
python -m uvicorn api:app --host 127.0.0.1 --port 8001 --reload
```

## API Documentation

Open:

`http://127.0.0.1:8001/docs`

## Limitations

- Material detection is an image-based estimation.
- Style classification can be subjective.
- Similarity scores are not calibrated probabilities.
- Recognition may vary with lighting, image quality and background.

## Project Role

AI/ML and Computer Vision – OTD Project