
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


def draw_navigation_map(
    nodes,
    edges,
    results,
    recommendation=None
):

    fig, ax = plt.subplots(figsize=(12, 6))

    fig.patch.set_facecolor("#111827")
    ax.set_facecolor("#1f2937")

    colors = {
        0: "#22C55E",
        1: "#EF4444",
        -1: "#EAB308"
    }

    labels = {
        0: "Available",
        1: "Occupied",
        -1: "Uncertain"
    }

    # Draw road network
    for start, end in edges:

        x1, y1 = nodes[start]
        x2, y2 = nodes[end]

        ax.plot(
            [x1, x2],
            [y1, y2],
            color="#64748B",
            linewidth=10,
            zorder=1
        )

    # Draw parking spaces
    for result in results:

        slot_id = str(result["slot_id"])
        node = f"Slot_{slot_id}"

        if node not in nodes:
            continue

        x, y = nodes[node]

        prediction = result["prediction"]
        color = colors[prediction]

        is_recommended = (
            recommendation is not None
            and str(recommendation["slot_id"]) == slot_id
        )

        rectangle = Rectangle(
            (x - 45, y - 35),
            90,
            70,
            facecolor=color,
            edgecolor=(
                "#0284C7" if is_recommended else color
            ),
            alpha=0.65,
            linewidth=4 if is_recommended else 2,
            zorder=2
        )

        ax.add_patch(rectangle)

        ax.text(
            x,
            y,
            f"P{slot_id}\n{labels[prediction]}",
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
        ex,
        ey,
        color="#0284C7",
        s=130,
        zorder=6
    )

    ax.text(
        ex,
        ey - 25,
        "ENTRANCE",
        color="white",
        ha="center",
        fontsize=10
    )

    # Draw navigation route
    if recommendation:

        route = recommendation["path"]

        for start, end in zip(route[:-1], route[1:]):

            x1, y1 = nodes[start]
            x2, y2 = nodes[end]

            ax.annotate(
                "",
                xy=(x2, y2),
                xytext=(x1, y1),
                arrowprops={
                    "arrowstyle": "->",
                    "color": "#0284C7",
                    "lw": 3
                },
                zorder=4
            )

        title = (
            "Navigation Route to P"
            + str(recommendation["slot_id"])
        )

    else:

        title = "No Reachable Available Parking Slot"

    ax.set_title(
        title,
        color="white",
        fontsize=17,
        pad=20
    )

    ax.set_xlim(-20, 680)
    ax.set_ylim(420, 80)
    ax.set_aspect("equal")
    ax.axis("off")

    fig.tight_layout()

    return fig
