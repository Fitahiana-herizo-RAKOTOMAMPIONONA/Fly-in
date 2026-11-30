"""Visualizer for the fly-in using matplotlib."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
from matplotlib.colors import is_color_like
from matplotlib.lines import Line2D

from fly_in.models import Graph
from fly_in.models import Zone, ZoneType


class GraphVisualizer:
    """Visualize the drone network using Matplotlib."""

    TYPE_COLORS = {
        ZoneType.NORMAL: "#60A5FA",
        ZoneType.RESTRICTED: "#F97316",
        ZoneType.PRIORITY: "#06B6D4",
        ZoneType.BLOCKED: "#6B7280",
    }

    def __init__(self, graph: Graph) -> None:
        """Initialize the visualizer with a graph."""
        self.graph = graph

    def _get_zone_color(self, zone: Zone) -> Optional[str]:
        """Get the display color of a zone."""
        if zone.color and is_color_like(zone.color):
            return zone.color

        return self.TYPE_COLORS[zone.zone_type]

    def _draw_connections(self, ax: plt.Axes) -> None:
        """Draw all graph connections."""
        for zone_name, connections in self.graph.adjacency.items():

            for connection in connections:

                # Avoid drawing the same edge twice.
                if zone_name != connection.zone_a.name:
                    continue

                a = connection.zone_a
                b = connection.zone_b

                ax.plot(
                    [a.x, b.x],
                    [a.y, b.y],
                    color="#64748B",
                    linewidth=2,
                    zorder=1
                )

                # Display capacity only when different from default.
                if connection.max_link_capacity > 1:
                    mid_x = (a.x + b.x) / 2
                    mid_y = (a.y + b.y) / 2

                    ax.text(
                        mid_x,
                        mid_y,
                        f"C:{connection.max_link_capacity}",
                        fontsize=8,
                        color="#FFFFFF",
                        ha="center",
                        va="center",
                        bbox={
                            "facecolor": "#334155",
                            "edgecolor": "none",
                            "boxstyle": "round,pad=0.3"
                        },
                        zorder=3
                    )

    def _draw_zones(self, ax: plt.Axes) -> None:
        """Draw all zones with their attributes."""
        for zone in self.graph.zones.values():

            color = self._get_zone_color(zone)

            if zone.is_start:
                marker = "s"
                size = 450
            elif zone.is_end:
                marker = "*"
                size = 600
            elif zone.zone_type == ZoneType.BLOCKED:
                marker = "X"
                size = 350
            else:
                marker = "o"
                size = 350

            ax.scatter(
                zone.x,
                zone.y,
                s=size,
                c=color,
                marker=marker,
                edgecolors="#FFFFFF",
                linewidths=1.8,
                zorder=4
            )

            # Build zone information.
            label = zone.name

            if not zone.is_start and not zone.is_end:
                label += f"\n{zone.zone_type.value}"

                if zone.max_drones > 1:
                    label += f" | cap:{zone.max_drones}"

            ax.annotate(
                label,
                (zone.x, zone.y),
                xytext=(0, 13),
                textcoords="offset points",
                ha="center",
                fontsize=8,
                color="#FFFFFF",
                fontweight="bold",
                zorder=5
            )

    def _draw_legend(self, ax: plt.Axes) -> None:
        """Display zone type legend."""
        elements = [
            Line2D(
                [0], [0],
                marker="o",
                color="none",
                markerfacecolor=color,
                markeredgecolor="white",
                markersize=10,
                label=zone_type.value.capitalize()
            )
            for zone_type, color in self.TYPE_COLORS.items()
        ]

        ax.legend(
            handles=elements,
            loc="upper left",
            facecolor="#1E293B",
            edgecolor="#475569",
            labelcolor="white",
            fontsize=9
        )

    def draw(
        self,
        save_path: Path | None = None,
        show: bool = True
    ) -> None:
        """
        Render the graph.

        Args:
            save_path: Optional output image path.
            show: Whether to display the visualization.
        """
        fig, ax = plt.subplots(figsize=(14, 9))

        fig.patch.set_facecolor("#0F172A")
        ax.set_facecolor("#0F172A")

        self._draw_connections(ax)
        self._draw_zones(ax)
        self._draw_legend(ax)

        ax.set_title(
            "FLY-IN | Drone Network",
            fontsize=18,
            color="white",
            fontweight="bold",
            pad=20
        )

        ax.set_xlabel("X coordinate", color="white")
        ax.set_ylabel("Y coordinate", color="white")

        ax.tick_params(colors="white")
        ax.grid(
            True,
            linestyle="--",
            alpha=0.2,
            color="#94A3B8"
        )

        ax.set_aspect("equal", adjustable="datalim")

        for spine in ax.spines.values():
            spine.set_color("#475569")

        fig.tight_layout()

        if save_path is not None:
            fig.savefig(
                save_path,
                dpi=150,
                facecolor=fig.get_facecolor(),
                bbox_inches="tight"
            )

        if show:
            plt.show()

        plt.close(fig)
