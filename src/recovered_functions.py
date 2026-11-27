def read_parking_layout(xml_path):

    root = ET.parse(xml_path).getroot()

    parking_spaces = []

    for space in root.findall("space"):

        slot_id = space.get("id")

        contour = space.find("contour")

        if contour is None:
            continue

        points = []

        for point in contour.findall("point"):

            x = int(point.get("x"))
            y = int(point.get("y"))

            points.append([x, y])

        if len(points) < 3:
            continue

        parking_spaces.append({
            "slot_id": slot_id,
            "polygon": np.array(
                points,
                dtype=np.int32
            )
        })

    return parking_spaces


def detect_parking_spaces(image_bgr, parking_spaces):

    if image_bgr is None or image_bgr.size == 0:
        raise ValueError("Invalid parking image")

    if image_bgr.ndim != 3 or image_bgr.shape[2] != 3:
        raise ValueError("Expected a three-channel image")

    image_rgb = cv2.cvtColor(
        image_bgr,
        cv2.COLOR_BGR2RGB
    )

    crops = []
    valid_spaces = []
    invalid_spaces = []

    for space in parking_spaces:

        crop = extract_parking_crop(
            image_rgb,
            space["polygon"]
        )

        if crop is not None:

            crops.append(crop)
            valid_spaces.append(space)

        else:
            invalid_spaces.append(space)

    results = []

    if crops:

        crops = np.array(
            crops,
            dtype=np.uint8
        )

        predictions = predict_hybrid(crops)

        status_names = {
            0: "Available",
            1: "Occupied",
            -1: "Uncertain"
        }

        for space, prediction in zip(
            valid_spaces,
            predictions
        ):

            results.append({
                "slot_id": space["slot_id"],
                "polygon": space["polygon"],
                "prediction": int(prediction),
                "status": status_names[int(prediction)]
            })

    for space in invalid_spaces:

        results.append({
            "slot_id": space["slot_id"],
            "polygon": space["polygon"],
            "prediction": -1,
            "status": "Uncertain"
        })

    return results


def extract_parking_crop(image_rgb, polygon):

    height, width = image_rgb.shape[:2]

    polygon = np.asarray(
        polygon,
        dtype=np.int32
    )

    if polygon.ndim != 2 or polygon.shape[1] != 2:
        return None

    if len(polygon) < 3:
        return None

    if (
        np.any(polygon[:, 0] < 0)
        or np.any(polygon[:, 0] >= width)
        or np.any(polygon[:, 1] < 0)
        or np.any(polygon[:, 1] >= height)
    ):
        return None

    if cv2.contourArea(polygon) <= 0:
        return None

    x, y, w, h = cv2.boundingRect(polygon)

    crop = image_rgb[y:y+h, x:x+w].copy()

    if crop.size == 0:
        return None

    local_polygon = polygon - np.array(
        [x, y], dtype=np.int32
    )

    mask = np.zeros(
        crop.shape[:2],
        dtype=np.uint8
    )

    cv2.fillPoly(
        mask,
        [local_polygon],
        255
    )

    masked_crop = cv2.bitwise_and(
        crop,
        crop,
        mask=mask
    )

    resized = cv2.resize(
        masked_crop,
        (128, 128)
    )

    return resized


def predict_hybrid(images):

    images = np.asarray(images)

    if len(images) == 0:
        return np.array([], dtype=np.int32)

    probabilities = mobilenet_model.predict(
        images,
        batch_size=32,
        verbose=0
    ).ravel()

    mobile_predictions = (
        probabilities >= 0.5
    ).astype(np.int32)

    predictions = np.ones(
        len(images),
        dtype=np.int32
    )

    # Only verify available candidates
    available_indices = np.where(
        mobile_predictions == 0
    )[0]

    if len(available_indices) > 0:

        candidate_images = images[
            available_indices
        ]

        features = np.array([

            extract_hog_features(image)

            for image in candidate_images

        ])

        verified_predictions = svm_model.predict(
            features
        )

        predictions[available_indices] = np.where(
            verified_predictions == 0,
            0,
            -1
        )

    return predictions


def extract_hog_features(image):

    if image is None or image.size == 0:
        raise ValueError("Invalid input image")

    if image.shape[:2] != (128, 128):
        image = cv2.resize(image, (128, 128))

    if image.ndim == 3:
        gray = cv2.cvtColor(
            image, cv2.COLOR_RGB2GRAY
        )
    else:
        gray = image

    features = hog(
        gray,
        orientations=9,
        pixels_per_cell=(16, 16),
        cells_per_block=(2, 2),
        block_norm="L2-Hys",
        visualize=False,
        feature_vector=True
    )

    return features.astype(np.float32)


def visualize_parking_predictions(image, results):

    output = image.copy()

    colors = {
        "Available": (0, 255, 0),
        "Occupied": (0, 0, 255),
        "Uncertain": (0, 255, 255)
    }

    counts = {
        "Available": 0,
        "Occupied": 0,
        "Uncertain": 0
    }

    for result in results:

        polygon = result["polygon"]
        status = result["status"]

        color = colors[status]

        counts[status] += 1

        cv2.polylines(
            output,
            [polygon],
            True,
            color,
            2
        )

        center = np.mean(
            polygon,
            axis=0
        ).astype(int)

        cv2.putText(
            output,
            str(result["slot_id"]),
            tuple(center),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            color,
            1,
            cv2.LINE_AA
        )

    total = len(results)

    cv2.rectangle(
        output,
        (10, 10),
        (320, 145),
        (0, 0, 0),
        -1
    )

    summary = [
        (f"Total Slots: {total}", (255,255,255)),
        (f"Available: {counts['Available']}", (0,255,0)),
        (f"Occupied: {counts['Occupied']}", (0,0,255)),
        (f"Uncertain: {counts['Uncertain']}", (0,255,255))
    ]

    for index, (text, color) in enumerate(summary):

        cv2.putText(
            output,
            text,
            (20, 38 + index * 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2
        )

    return output, counts


def get_parking_summary(results):

    total = len(results)

    available = [
        r["slot_id"]
        for r in results
        if r["prediction"] == 0
    ]

    occupied = [
        r["slot_id"]
        for r in results
        if r["prediction"] == 1
    ]

    uncertain = [
        r["slot_id"]
        for r in results
        if r["prediction"] == -1
    ]

    return {
        "total_slots": total,

        "available_count": len(available),

        "occupied_count": len(occupied),

        "uncertain_count": len(uncertain),

        "available_slots": available,

        "occupied_slots": occupied,

        "uncertain_slots": uncertain,

        "occupancy_rate": round(
            len(occupied) / total * 100, 2
        ) if total else 0,

        "availability_rate": round(
            len(available) / total * 100, 2
        ) if total else 0
    }


def recommend_parking_slot(results, entrance):

    candidates = []

    entrance = np.asarray(
        entrance,
        dtype=np.float32
    )

    for result in results:

        # Recommend only verified available slots
        if result["prediction"] != 0:
            continue

        center = np.mean(
            result["polygon"],
            axis=0
        )

        distance = np.linalg.norm(
            center - entrance
        )

        candidates.append({
            "slot_id": result["slot_id"],
            "center": center.astype(int).tolist(),
            "distance_pixels": round(
                float(distance), 2
            ),
            "status": "Available"
        })

    candidates.sort(
        key=lambda slot: slot["distance_pixels"]
    )

    return candidates


def visualize_recommendation(
    image,
    results,
    entrance
):

    output, counts = visualize_parking_predictions(
        image,
        results
    )

    recommendations = recommend_parking_slot(
        results,
        entrance
    )

    cv2.circle(
        output,
        tuple(entrance),
        10,
        (255, 255, 0),
        -1
    )

    cv2.putText(
        output,
        "ENTRY",
        (entrance[0] + 15, entrance[1]),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 0),
        2
    )

    if recommendations:

        best_slot = recommendations[0]

        for result in results:

            if result["slot_id"] == best_slot["slot_id"]:

                cv2.polylines(
                    output,
                    [result["polygon"]],
                    True,
                    (255, 255, 0),
                    4
                )

                break

        message = (
            f"Recommended Slot: "
            f"{best_slot['slot_id']}"
        )

    else:

        message = "No verified slots available"

    cv2.rectangle(
        output,
        (0, output.shape[0] - 45),
        (output.shape[1], output.shape[0]),
        (0, 0, 0),
        -1
    )

    cv2.putText(
        output,
        message,
        (15, output.shape[0] - 15),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (255, 255, 0),
        2
    )

    return output


def create_navigation_graph(nodes, edges):

    graph = {
        node: [] for node in nodes
    }

    for start, end in edges:

        distance = calculate_distance(
            nodes[start],
            nodes[end]
        )

        graph[start].append((end, distance))
        graph[end].append((start, distance))

    return graph


def calculate_distance(point1, point2):

    return math.dist(point1, point2)


def astar_navigation(nodes, graph, start, goal):

    if start not in nodes or goal not in nodes:
        return None, float("inf")

    queue = [(0, 0, start, [start])]

    best_cost = {start: 0}

    while queue:

        _, cost, current, path = heapq.heappop(
            queue
        )

        if cost > best_cost.get(
            current, float("inf")
        ):
            continue

        if current == goal:
            return path, cost

        for neighbor, distance in graph.get(
            current, []
        ):

            new_cost = cost + distance

            if new_cost < best_cost.get(
                neighbor, float("inf")
            ):

                best_cost[neighbor] = new_cost

                heuristic = calculate_distance(
                    nodes[neighbor],
                    nodes[goal]
                )

                priority = new_cost + heuristic

                heapq.heappush(
                    queue,
                    (
                        priority,
                        new_cost,
                        neighbor,
                        path + [neighbor]
                    )
                )

    return None, float("inf")


def recommend_with_navigation(
    results,
    nodes,
    graph,
    entrance="Entrance"
):

    candidates = []

    for result in results:

        # Exclude occupied and uncertain slots
        if result["prediction"] != 0:
            continue

        slot_id = str(result["slot_id"])

        goal = f"Slot_{slot_id}"

        path, distance = astar_navigation(
            nodes,
            graph,
            entrance,
            goal
        )

        # Exclude unreachable slots
        if path is None:
            continue

        candidates.append({

            "slot_id": slot_id,

            "path": path,

            "distance": round(distance, 2),

            "status": "Available"
        })

    candidates.sort(
        key=lambda item: (
            item["distance"],
            item["slot_id"]
        )
    )

    return candidates


def visualize_navigation(
    nodes,
    edges,
    results,
    recommendation=None
):

    fig, ax = plt.subplots(
        figsize=(14, 8)
    )

    fig.patch.set_facecolor("#111827")
    ax.set_facecolor("#1f2937")

    # Draw driving lanes
    for start, end in edges:

        x1, y1 = nodes[start]
        x2, y2 = nodes[end]

        ax.plot(
            [x1, x2],
            [y1, y2],
            color="#64748b",
            linewidth=12,
            zorder=1
        )

    colors = {
        0: "#22c55e",
        1: "#ef4444",
        -1: "#eab308"
    }

    labels = {
        0: "Available",
        1: "Occupied",
        -1: "Uncertain"
    }

    for result in results:

        slot_id = str(result["slot_id"])
        node = f"Slot_{slot_id}"

        if node not in nodes:
            continue

        x, y = nodes[node]

        status = result["prediction"]
        color = colors[status]

        rectangle = Rectangle(
            (x - 45, y - 35),
            90,
            70,
            facecolor=color,
            edgecolor=color,
            alpha=0.35,
            linewidth=3,
            zorder=2
        )

        ax.add_patch(rectangle)

        ax.text(
            x, y,
            f"P{slot_id}\n{labels[status]}",
            color="white",
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            zorder=5
        )

    # Draw entrance
    ex, ey = nodes["Entrance"]

    ax.scatter(
        ex, ey,
        color="#38bdf8",
        s=150,
        zorder=5
    )

    ax.text(
        ex, ey - 25,
        "ENTRANCE",
        color="white",
        ha="center",
        fontsize=10
    )

    # Draw recommended navigation path
    if recommendation:

        route = recommendation["path"]

        for start, end in zip(
            route[:-1], route[1:]
        ):

            x1, y1 = nodes[start]
            x2, y2 = nodes[end]

            ax.annotate(
                "",
                xy=(x2, y2),
                xytext=(x1, y1),
                arrowprops={
                    "arrowstyle": "->",
                    "color": "#22d3ee",
                    "lw": 3
                },
                zorder=4
            )

        title = (
            "SmartPark AI | Recommended Slot: "
            + recommendation["slot_id"]
        )

    else:

        title = "SmartPark AI | No reachable slot"

    ax.set_title(
        title,
        color="white",
        fontsize=18,
        pad=20
    )

    ax.set_xlim(-20, 680)
    ax.set_ylim(420, 80)
    ax.set_aspect("equal")
    ax.axis("off")

    plt.tight_layout()

    plt.savefig(
        RESULTS_DIR / "astar_navigation.png",
        dpi=300,
        facecolor=fig.get_facecolor(),
        bbox_inches="tight"
    )

    plt.show()


