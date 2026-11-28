# SmartPark AI

## Intelligent Parking Detection and Navigation System

SmartPark AI is an AI-powered smart parking management
system using deep learning, machine learning, computer
vision and intelligent route planning.
## Demo Link: https://smart-parking-detection.streamlit.app/

## Features

- Parking space occupancy detection
- MobileNetV2 and HOG-SVM hybrid classification
- Admin Dashboard
- Driver Dashboard
- Image-based parking detection
- Video-based occupancy monitoring
- Experimental online CCTV monitoring
- Multi-camera parking occupancy monitoring
- Automatic camera snapshot refresh
- A* algorithm-based smart navigation
- Model performance analytics
- System testing and evaluation
- CSV and JSON report downloads

## Technologies

- Python
- Streamlit
- TensorFlow
- Keras
- OpenCV
- Scikit-learn
- Scikit-image
- NumPy
- Pandas
- Plotly
- Matplotlib
- Graphviz

## Model Performance

PKLot test dataset results:

| Metric | Result |
|---|---:|
| Hybrid accepted accuracy | 99.53% |
| Prediction coverage | 99.27% |
| Available space recall | 98.13% |
| Observed false vacancies | 0 |
| Test samples | 1500 |

These results apply to the evaluated PKLot test dataset,
not necessarily to external CCTV cameras.

## Parking Status

- Green: Available
- Red: Occupied
- Yellow: Uncertain

## Installation

Python 3.13 is the tested development environment.

Install dependencies:

    pip install -r requirements.txt

Run the application:

    streamlit run app.py

## Deployment

Designed for deployment using GitHub and
Streamlit Community Cloud.

## Limitations

- CCTV classification remains experimental.
- Camera sources provide periodic snapshots.
- Camera polling requires provider permission.
- Navigation uses a demonstration parking map.
- Driver recommendations are not parking reservations.
- The Admin Dashboard does not implement authentication.
- Continuous monitoring depends on hosting availability.

## Project Type

Academic Computer Science and Engineering Project.
