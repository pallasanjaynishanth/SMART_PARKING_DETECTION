
<div align="center">

# SmartPark AI

### Intelligent Parking Management Using Computer Vision

An AI-powered parking management system that detects parking space
occupancy, identifies available spaces, monitors CCTV snapshots,
and provides intelligent parking assistance.

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Launch%20SmartPark-047857?style=for-the-badge)](https://smart-parking-detection.streamlit.app/)
[![GitHub](https://img.shields.io/badge/GitHub-Source%20Code-181717?style=for-the-badge&logo=github)](https://github.com/pallasanjaynishanth/SMART_PARKING_DETECTION)

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![TensorFlow](https://img.shields.io/badge/TensorFlow-Deep%20Learning-FF6F00?logo=tensorflow&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?logo=opencv&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Deployed-FF4B4B?logo=streamlit&logoColor=white)
![Scikit-learn](https://img.shields.io/badge/Scikit--learn-Machine%20Learning-F7931E?logo=scikitlearn&logoColor=white)

**Detect. Verify. Monitor. Navigate.**

</div>

---

## Live Demo

Experience the deployed SmartPark AI application:

### [Launch SmartPark AI](https://smart-parking-detection.streamlit.app/)

The application provides an interactive interface for parking detection,
CCTV monitoring, driver assistance, administrative analytics,
recorded video analysis and navigation demonstrations.

> The application is an academic research prototype.
> Initial loading may take longer when the cloud instance is inactive.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Problem Statement](#problem-statement)
- [Objectives](#objectives)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Proposed Hybrid Model](#proposed-hybrid-model)
- [Project Novelty](#project-novelty)
- [Dataset](#dataset)
- [Model Performance](#model-performance)
- [Application Modules](#application-modules)
- [A-Star Navigation](#a-star-navigation)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [System Testing](#system-testing)
- [Real-World Applications](#real-world-applications)
- [Limitations](#limitations)
- [Future Scope](#future-scope)
- [Author](#author)

---

## Project Overview

SmartPark AI is an intelligent parking management system that combines
computer vision, machine learning, deep learning and graph-based
navigation to address parking availability and management challenges.

The system analyzes parking images and camera snapshots to classify
individual parking spaces into three categories:

| Status | Description |
|--------|-------------|
| 🟢 Available | Classified as an empty parking space |
| 🔴 Occupied | Classified as an occupied parking space |
| 🟡 Uncertain | Conflicting predictions requiring further verification |

Unlike conventional binary parking classification systems, SmartPark AI
introduces a hybrid verification mechanism that prioritizes reliable
availability detection.

The application integrates multiple parking data sources into a
unified platform for drivers and parking administrators.

---

## Problem Statement

Finding an available parking space is a common challenge in urban
areas, universities, shopping malls, hospitals and commercial spaces.

Traditional parking management systems may suffer from:

- Excessive time spent searching for parking.
- Traffic congestion inside parking facilities.
- Dependence on manual monitoring.
- Expensive individual parking sensors.
- Incorrect parking availability information.
- Limited integration between detection and driver assistance.
- Lack of centralized parking analytics.

SmartPark AI addresses these challenges through camera-based
parking occupancy detection and intelligent decision support.

---

## Objectives

- Automatically detect available and occupied parking spaces.
- Reduce incorrect vacant-space predictions.
- Combine deep learning and classical machine learning.
- Support image, CCTV snapshot and recorded video analysis.
- Provide separate Driver and Admin dashboards.
- Recommend suitable parking spaces from supported sources.
- Demonstrate shortest-path navigation using the A* algorithm.
- Compare multiple machine learning models.
- Develop a deployable and interactive web application.

---

## Key Features

| Feature | Description |
|---------|-------------|
| AI Parking Detection | Classifies individual parking spaces using computer vision |
| Hybrid Verification | Combines MobileNetV2 with selective HOG-SVM verification |
| Uncertainty Handling | Identifies conflicting predictions instead of forcing binary decisions |
| Image Detection | Processes parking images with predefined slot layouts |
| CCTV Monitoring | Supports periodic snapshots from two configured cameras |
| Multi-Camera Integration | Combines occupancy information from 26 mapped spaces |
| Driver Dashboard | Displays availability, parking layouts and parking candidates |
| Admin Dashboard | Provides occupancy analytics, congestion insights and reports |
| Recorded Video Monitoring | Supports frame-level parking occupancy inspection |
| Parking Recommendations | Ranks available spaces using supported distance information |
| A* Navigation | Demonstrates shortest-path parking navigation |
| Dynamic Rerouting | Recalculates demonstration routes when occupancy changes |
| Model Analytics | Presents model comparisons and evaluation metrics |
| Report Generation | Supports CSV and JSON downloads |
| System Testing | Displays project validation and testing information |

---

## System Architecture

```mermaid
flowchart TD
    A[Parking Data Sources]

    A --> B[Parking Images]
    A --> C[CCTV Snapshots]
    A --> D[Recorded Video]

    B --> E[Parking Space Extraction]
    C --> E

    E --> F[Image Preprocessing]
    F --> G[MobileNetV2 Classification]

    G --> H{Occupied Prediction?}

    H -->|Yes| I[Occupied]
    H -->|No| J[HOG-SVM Verification]

    J -->|Available| K[Available]
    J -->|Occupied| L[Uncertain]

    I --> M[Unified Parking Data]
    K --> M
    L --> M

    D --> N[Recovered Frame Predictions]
    N --> M

    M --> O[Driver Dashboard]
    M --> P[Admin Dashboard]
    M --> Q[Parking Recommendations]
    M --> R[Occupancy Analytics]

    Q --> S{Validated Navigation Map?}
    S -->|Yes| T[A-Star Route Calculation]
    S -->|No| U[Route Guidance Restricted]

    T --> V[Route Visualization]
```

---

## Proposed Hybrid Model

### MobileNetV2 + Selective HOG-SVM Verification

The proposed architecture combines two complementary classification
approaches.

### 1. MobileNetV2

MobileNetV2 acts as the primary parking occupancy classifier.

It uses lightweight convolutional neural network architecture
to extract visual features from parking-space images.

Reasons for selecting MobileNetV2:

- Computational efficiency.
- Transfer learning support.
- Depthwise separable convolutions.
- Compact model architecture.
- Suitable for resource-constrained inference environments.
- Effective visual feature extraction.

### 2. Histogram of Oriented Gradients

HOG extracts structural information from parking-space images,
including edge orientations and gradient distributions.

Configuration:

- Input image size: 128 × 128.
- HOG feature vector length: 1,764.

### 3. Support Vector Machine

SVM acts as a secondary verification classifier.

Instead of applying both classifiers to every parking space,
the system selectively invokes SVM when MobileNetV2 predicts
that a space is available.

### Hybrid Decision Logic

| MobileNetV2 | SVM Verification | Final Result |
|-------------|------------------|--------------|
| Occupied | Not required | Occupied |
| Available | Available | Available |
| Available | Occupied | Uncertain |

```mermaid
flowchart TD
    A[Parking Space Image] --> B[Resize to 128 x 128]
    B --> C[MobileNetV2]
    C --> D{Occupancy Probability}

    D -->|At least 0.5| E[Occupied]
    D -->|Below 0.5| F[Extract HOG Features]

    F --> G[SVM Classifier]

    G -->|Available| H[Available]
    G -->|Occupied| I[Uncertain]

    E --> J[Final Classification]
    H --> J
    I --> J
```

This approach reduces unnecessary secondary inference while
introducing an additional verification layer for vacant-space
predictions.

---

## Project Novelty

### Selective Hybrid Verification

Instead of running multiple classifiers for every input,
SmartPark AI selectively verifies predicted available spaces.

This balances computational efficiency with reliable
parking availability classification.

### Uncertainty-Aware Classification

The system introduces an Uncertain category when the
primary and secondary classifiers disagree.

This prevents conflicting predictions from being presented
as confidently available parking spaces.

### Availability-Oriented Evaluation

The project evaluates not only classification accuracy,
but also false vacancy predictions.

A false vacancy occurs when an occupied parking space
is incorrectly classified as available.

Reducing such predictions is important because incorrect
availability information can misdirect drivers.

### Unified Multi-Source Parking Intelligence

Parking images, CCTV snapshots and recorded video results
are integrated into a common application architecture.

Drivers and administrators can inspect different parking
sources without requiring separate applications.

### Source-Aware Navigation

The system separates parking occupancy detection from
validated driving-path information.

A* navigation is enabled for the demonstration map.
Unverified real-world routes are intentionally restricted.

---

## Dataset

The project uses the publicly available PKLot dataset.

PKLot contains parking images captured under different
environmental and weather conditions.

### Dataset Locations

- PUCPR
- UFPR04
- UFPR05

### Weather Conditions

- Sunny
- Cloudy
- Rainy

### Dataset Distribution

| Dataset Split | Samples |
|---------------|--------:|
| Training | 7,000 |
| Validation | 1,500 |
| Testing | 1,500 |
| Total | 10,000 |

### Preprocessing

- XML parking-space annotation parsing.
- Parking-space region extraction.
- Image resizing to 128 × 128.
- Model-specific input preprocessing.
- Training data augmentation.
- HOG feature extraction.
- Label preparation.

### Data Augmentation

- Random horizontal flipping.
- Random rotation.
- Random zoom.
- Random contrast adjustment.
- Random brightness adjustment.

Dataset reference:
[PKLot Dataset](https://web.inf.ufpr.br/vri/databases/parking-lot-database/)

---

## Model Performance

### Classification Comparison

The following results were obtained using the project's
1,500-sample held-out PKLot test set.

| Model | Accuracy | Coverage | False Vacancies |
|-------|---------:|---------:|----------------:|
| MobileNetV2 | 99.27% | 100% | 4 |
| HOG + SVM | 99.33% | 100% | 0 |
| Proposed Hybrid Model | 99.53%* | 99.27% | 0 |

\* Hybrid accuracy is calculated over accepted predictions,
excluding uncertain results. It is therefore not directly
equivalent to full-coverage binary classification accuracy.

### Hybrid Model Evaluation

| Performance Metric | Result |
|--------------------|-------:|
| Total test samples | 1,500 |
| Accepted predictions | 1,489 |
| Correct accepted predictions | 1,482 |
| Incorrect accepted predictions | 7 |
| Uncertain predictions | 11 |
| Accepted prediction accuracy | 99.53% |
| Classification coverage | 99.27% |
| Overall correct classification rate | 98.80% |
| Available-space recall | 98.13% |
| Observed false vacancies | 0 |

### Confusion Matrix

| Actual / Predicted | Available | Occupied | Uncertain |
|--------------------|----------:|---------:|----------:|
| Available | 736 | 7 | 7 |
| Occupied | 0 | 746 | 4 |

### Inference Time Comparison

| Model | Average Inference Time per Slot |
|-------|--------------------------------:|
| MobileNetV2 | 0.7952 ms |
| HOG + SVM | 5.6553 ms |
| Proposed Hybrid Model | 3.6185 ms |

The hybrid model was approximately 36% faster than
the full HOG-SVM pipeline in the recorded benchmark.

### Interpretation

The proposed model offers a trade-off between
classification coverage, verification reliability
and computational efficiency.

The hybrid model produced zero observed false vacancies
on the held-out test set. HOG-SVM also achieved zero
false vacancies on that test set.

These results do not guarantee error-free predictions
on unseen parking locations or real-world CCTV images.

---

## Application Modules

### 1. Homepage

Provides access to the main parking management services
through a clean and professional website interface.

### 2. Image Detection

- Parking image selection.
- Parking-space classification.
- Annotated parking visualization.
- Available, occupied and uncertain counts.
- Parking occupancy percentage.
- Available-space recommendations.

### 3. Driver Dashboard

- Multiple parking source selection.
- Available-space identification.
- Parking layout visualization.
- Parking status filtering.
- Parking-space inspection.
- Image-based nearest-space recommendations.
- Source-aware navigation access.

### 4. Admin Dashboard

- Parking occupancy monitoring.
- Multi-camera statistics.
- Parking congestion classification.
- Occupancy history.
- Camera request and recovery history.
- CSV and JSON reports.
- Recorded video analytics.

### 5. Live CCTV Monitoring

The experimental CCTV module supports two configured
camera views of the Golden Spur Parking Lot at the
University of South Carolina.

| Camera | Mapped Spaces |
|--------|--------------:|
| Camera 3 | 13 |
| Camera 4 | 13 |
| Combined | 26 |

Features include:

- Periodic camera snapshot retrieval.
- Manual refresh.
- Optional five-minute automatic refresh.
- Multi-camera occupancy visualization.
- Snapshot change detection.
- Request throttling.
- Error handling and recovery.
- Older-result warnings.

The module processes periodic snapshots rather than
a continuous real-time video stream.

### 6. Video Monitoring

The recorded video module provides frame-level parking
occupancy inspection and historical analytics.

| Video Parameter | Value |
|-----------------|------:|
| Total frames | 60 |
| Frame rate | 2 FPS |
| Duration | 30 seconds |
| Resolution | 1280 × 720 |
| Mapped parking spaces | 100 |
| Slot-level predictions | 6,000 |

Features include:

- Frame selection.
- Annotated parking visualization.
- Individual parking-space status.
- Historical occupancy trends.
- Congestion analysis.
- CSV and JSON exports.

Recorded results are historical observations,
not current parking availability.

### 7. Smart Navigation

Demonstrates shortest-path calculation using A*.

Includes automatic and manual destination selection,
dynamic occupancy updates and route recalculation.

### 8. Model Analytics

Displays model performance, comparison results,
evaluation metrics and research findings.

### 9. System Testing

Presents functional validation and system testing results.

### 10. About Project

Explains the project methodology, technologies,
implementation, limitations and research objectives.

---

## A-Star Navigation

A* is an informed graph-search algorithm used to
calculate the shortest path between a starting point
and a destination.

The algorithm evaluates nodes using:

```text
f(n) = g(n) + h(n)
```

Where:

- g(n): Actual cost from the starting node.
- h(n): Estimated remaining cost to the destination.
- f(n): Estimated total route cost.

SmartPark AI uses Euclidean distance as the heuristic
for its demonstration navigation graph.

### Example Navigation Map

```mermaid
graph LR
    E[Entrance] --- A[Junction A]
    A --- B[Junction B]
    B --- C[Junction C]
    C --- D[Junction D]

    A --- P1[P1]
    A --- P5[P5]

    B --- P2[P2]
    B --- P6[P6]

    C --- P3[P3 Available]
    C --- P7[P7]

    D --- P4[P4]
    D --- P8[P8 Available]

    style P3 fill:#22c55e,color:#ffffff
    style P8 fill:#22c55e,color:#ffffff

    linkStyle 0,1,2,8 stroke:#047857,stroke-width:4px
```

### Example Route

```text
Entrance → Junction A → Junction B → Junction C → Slot 3
```

Route distance: 500 demonstration map units.

The system excludes occupied and uncertain destinations
when calculating available-space recommendations.

Real-world route guidance requires verified driving paths,
entrances, permitted directions and parking-space mapping.

---

## Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Core application development |
| TensorFlow | Deep learning model execution |
| Keras | Neural network development |
| MobileNetV2 | Primary parking occupancy classification |
| Scikit-learn | SVM and Random Forest models |
| Scikit-image | HOG feature extraction |
| OpenCV | Image and video processing |
| NumPy | Numerical computations |
| Pandas | Data processing and analytics |
| Streamlit | Interactive web application |
| Plotly | Interactive data visualization |
| Matplotlib | Navigation and research visualization |
| Graphviz | Architecture visualization |
| Joblib | Machine learning model serialization |
| Requests | Camera snapshot retrieval |
| BeautifulSoup | Camera response parsing |
| Google Colab | Model development and experimentation |
| GitHub | Version control and source hosting |
| Streamlit Cloud | Web application deployment |

---

## Project Structure

```text
SMART_PARKING_DETECTION/
│
├── .streamlit/
│   └── config.toml
│
├── assets/
│   └── favicon.png
│
├── demo_data/
│   └── Parking images and XML annotations
│
├── live_cameras/
│   ├── config/
│   └── snapshots/
│
├── models/
│   ├── mobilenetv2_best.keras
│   ├── mobilenetv2_model.keras
│   ├── svm_model.joblib
│   ├── random_forest_model.joblib
│   ├── model_config.json
│   └── final_hybrid_config.json
│
├── navigation/
│   └── navigation_config.json
│
├── results/
│   ├── video_occupancy_history.csv
│   └── video_recovery/
│       ├── video_slot_predictions.csv
│       ├── video_frame_summary.csv
│       ├── video_layout.json
│       └── video_recovery_metadata.json
│
├── src/
│   ├── parking_engine.py
│   ├── parking_data.py
│   ├── dashboard_data_ui.py
│   ├── homepage.py
│   ├── website_navigation.py
│   ├── design_system.py
│   ├── ui_components.py
│   ├── live_camera.py
│   ├── live_camera_ui.py
│   ├── online_camera_ui.py
│   ├── live_analytics.py
│   ├── camera_events.py
│   ├── video_data.py
│   ├── video_dashboard_ui.py
│   ├── video_monitoring_ui.py
│   ├── recommendation_engine.py
│   ├── recommendation_ui.py
│   ├── source_navigation.py
│   └── source_navigation_ui.py
│
├── videos/
│   ├── parking_demo.mp4
│   ├── smartpark_detected.mp4
│   └── smartpark_final.mp4
│
├── app.py
├── requirements.txt
├── packages.txt
├── .gitignore
└── README.md
```

---

## Installation

### Prerequisites

- Python 3.13
- Git
- pip
- Internet access for optional CCTV monitoring

### Step 1: Clone the Repository

```bash
git clone https://github.com/pallasanjaynishanth/SMART_PARKING_DETECTION.git
```

### Step 2: Open the Project Directory

```bash
cd SMART_PARKING_DETECTION
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

Linux or macOS:

```bash
source venv/bin/activate
```

### Step 4: Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Install any required operating-system dependencies
listed in `packages.txt` where applicable.

### Step 5: Run the Application

```bash
streamlit run app.py
```

### Step 6: Open the Application

```text
http://localhost:8501
```

The repository includes trained model files,
so model retraining is not required for normal
application execution.

---

## System Testing

The final automated validation phase included
1,173 structural, functional and runtime checks.

| Testing Category | Result |
|------------------|-------:|
| Structural checks | 246 / 246 |
| Functional and runtime checks | 927 / 927 |
| Total automated checks | 1,173 / 1,173 |
| Failed checks | 0 |
| Python source files validated | 24 |
| Application pages validated | 10 |
| Protected asset files | 107 |

### Validation Coverage

- AI model initialization.
- Parking image detection.
- Parking-space output validation.
- Unified parking data integration.
- CCTV snapshot inference.
- Camera request throttling.
- Camera failure and recovery handling.
- Recorded video frame integrity.
- Parking recommendation safety.
- A* shortest-path optimality.
- Dynamic route recalculation.
- Dashboard source integration.
- Application page regression testing.
- Protected asset integrity.

The automated validation phase completed successfully
with warnings.

Automated checks do not establish complete browser
compatibility, independent CCTV classification accuracy
or unrestricted production readiness.

---

## Real-World Applications

SmartPark AI can serve as a prototype for camera-based
parking management in:

| Application | Potential Benefit |
|-------------|-------------------|
| Shopping malls | Faster parking-space identification |
| Universities | Campus parking monitoring |
| Hospitals | Improved visitor parking assistance |
| Airports | Centralized parking occupancy information |
| Corporate offices | Employee parking management |
| Railway stations | Parking availability monitoring |
| Residential communities | Shared parking management |
| Smart cities | Integration with intelligent transportation systems |

With appropriate camera permissions, infrastructure,
validation and deployment safeguards, the architecture
could support larger parking management applications.

---

## Limitations

- Requires predefined parking-space layouts.
- Performance may decrease under severe image noise.
- CCTV detection remains experimental.
- Camera snapshots may not represent current occupancy.
- Camera availability depends on external services.
- Recorded video predictions represent historical data.
- Real-world A* guidance requires validated driving maps.
- The system does not guarantee parking availability.
- Parking selection does not reserve a parking space.
- The Admin Dashboard is not a production authentication system.
- Independent field validation and production security
  assessment remain necessary.

---

## Future Scope

- Automatic parking-space layout detection.
- YOLO-based vehicle detection.
- Improved night-time parking classification.
- Independent CCTV dataset collection and fine-tuning.
- Continuous authorized RTSP camera integration.
- Validated real-world driving-path maps.
- GPS-based parking guidance.
- Parking occupancy forecasting.
- Mobile application development.
- Parking reservation and payment integration.
- Secure role-based authentication.
- Persistent database integration.
- Multi-location parking management.
- Edge AI deployment.
- Cloud-based scalable inference.
- Electric vehicle charging-space identification.

---

## Deployment

SmartPark AI is deployed using Streamlit Community Cloud
and maintained through GitHub.

| Deployment Component | Details |
|----------------------|---------|
| Source control | GitHub |
| Production branch | main |
| Application entry point | app.py |
| Hosting platform | Streamlit Community Cloud |
| Python version | 3.13 |

### [Access the Live Application](https://smart-parking-detection.streamlit.app/)

---

## Responsible Use

SmartPark AI is developed for academic research,
demonstration and educational purposes.

Parking predictions are model-generated estimates
and should not be treated as guaranteed availability.

External camera imagery must be accessed, processed
and redistributed only with appropriate authorization
and in accordance with applicable terms and privacy
requirements.

Navigation demonstrations must not be used as
verified real-world driving instructions.

Dataset, pretrained model and third-party software
rights remain subject to their respective licenses.

---

## Acknowledgements

- PKLot dataset researchers and contributors.
- TensorFlow and Keras communities.
- OpenCV community.
- Scikit-learn and Scikit-image communities.
- Streamlit community.
- Open-source developers and computer vision researchers.

---

## Author

### Palla Sanjay Nishanth

**B.Tech - Computer Science and Engineering**

Pragati University

Graduation Year: 2028

Interests:

- Artificial Intelligence
- Machine Learning
- Deep Learning
- Computer Vision
- Intelligent Software Systems

[![GitHub](https://img.shields.io/badge/GitHub-pallasanjaynishanth-181717?style=for-the-badge&logo=github)](https://github.com/pallasanjaynishanth)

---

<div align="center">

## SmartPark AI

**Making parking management smarter through computer vision
and intelligent decision support.**

If you find this project useful, consider starring the repository.

[Live Demo](https://smart-parking-detection.streamlit.app/) |
[Source Code](https://github.com/pallasanjaynishanth/SMART_PARKING_DETECTION)

</div>
