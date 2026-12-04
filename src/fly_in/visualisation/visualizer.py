# """Visualizer for the fly-in using matplotlib."""
# from __future__ import annotations

# from pathlib import Path
# from typing import Optional

# import matplotlib.pyplot as plt
# from matplotlib.colors import is_color_like
# from matplotlib.lines import Line2D

# from fly_in.models import Graph
# from fly_in.models import Zone, ZoneType


# class GraphVisualizer:
#     """Visualize the drone network using Matplotlib."""

#     TYPE_COLORS = {
#         ZoneType.NORMAL: "#60A5FA",
#         ZoneType.RESTRICTED: "#F97316",
#         ZoneType.PRIORITY: "#06B6D4",
#         ZoneType.BLOCKED: "#6B7280",
#     }

#     def __init__(self, graph: Graph) -> None:
#         """Initialize the visualizer with a graph."""
#         self.graph = graph

#     def _get_zone_color(self, zone: Zone) -> Optional[str]:
#         """Get the display color of a zone."""
#         if zone.color and is_color_like(zone.color):
#             return zone.color

#         return self.TYPE_COLORS[zone.zone_type]

#     def _draw_connections(self, ax: plt.Axes) -> None:
#         """Draw all graph connections."""
#         for zone_name, connections in self.graph.adjacency.items():

#             for connection in connections:

#                 if zone_name != connection.zone_a.name:
#                     continue

#                 a = connection.zone_a
#                 b = connection.zone_b

#                 ax.plot(
#                     [a.x, b.x],
#                     [a.y, b.y],
#                     color="#64748B",
#                     linewidth=2,
#                     zorder=1
#                 )

#                 if connection.max_link_capacity > 1:
#                     mid_x = (a.x + b.x) / 2
#                     mid_y = (a.y + b.y) / 2

#                     ax.text(
#                         mid_x,
#                         mid_y,
#                         f"C:{connection.max_link_capacity}",
#                         fontsize=8,
#                         color="#FFFFFF",
#                         ha="center",
#                         va="center",
#                         bbox={
#                             "facecolor": "#334155",
#                             "edgecolor": "none",
#                             "boxstyle": "round,pad=0.3"
#                         },
#                         zorder=3
#                     )

#     def _draw_zones(self, ax: plt.Axes) -> None:
#         """Draw all zones with their attributes."""
#         for zone in self.graph.zones.values():

#             color = self._get_zone_color(zone)

#             if zone.is_start:
#                 marker = "s"
#                 size = 450
#             elif zone.is_end:
#                 marker = "*"
#                 size = 600
#             elif zone.zone_type == ZoneType.BLOCKED:
#                 marker = "X"
#                 size = 350
#             else:
#                 marker = "o"
#                 size = 350

#             ax.scatter(
#                 zone.x,
#                 zone.y,
#                 s=size,
#                 c=color,
#                 marker=marker,
#                 edgecolors="#FFFFFF",
#                 linewidths=1.8,
#                 zorder=4
#             )

#             label = zone.name

#             if not zone.is_start and not zone.is_end:
#                 label += f"\n{zone.zone_type.value}"

#                 if zone.max_drones > 1:
#                     label += f" | cap:{zone.max_drones}"

#             ax.annotate(
#                 label,
#                 (zone.x, zone.y),
#                 xytext=(0, 13),
#                 textcoords="offset points",
#                 ha="center",
#                 fontsize=8,
#                 color="#FFFFFF",
#                 fontweight="bold",
#                 zorder=5
#             )

#     def _draw_legend(self, ax: plt.Axes) -> None:
#         """Display zone type legend."""
#         elements = [
#             Line2D(
#                 [0], [0],
#                 marker="o",
#                 color="none",
#                 markerfacecolor=color,
#                 markeredgecolor="white",
#                 markersize=10,
#                 label=zone_type.value.capitalize()
#             )
#             for zone_type, color in self.TYPE_COLORS.items()
#         ]

#         ax.legend(
#             handles=elements,
#             loc="upper left",
#             facecolor="#1E293B",
#             edgecolor="#475569",
#             labelcolor="white",
#             fontsize=9
#         )

#     def draw(
#         self,
#         save_path: Path | None = None,
#         show: bool = True
#     ) -> None:
#         """
#         Render the graph.

#         Args:
#             save_path: Optional output image path.
#             show: Whether to display the visualization.
#         """
#         fig, ax = plt.subplots(figsize=(14, 9))

#         fig.patch.set_facecolor("#0F172A")
#         ax.set_facecolor("#0F172A")

#         self._draw_connections(ax)
#         self._draw_zones(ax)
#         self._draw_legend(ax)

#         ax.set_title(
#             "FLY-IN | Drone Network",
#             fontsize=18,
#             color="white",
#             fontweight="bold",
#             pad=20
#         )

#         ax.set_xlabel("X coordinate", color="white")
#         ax.set_ylabel("Y coordinate", color="white")

#         ax.tick_params(colors="white")
#         ax.grid(
#             True,
#             linestyle="--",
#             alpha=0.2,
#             color="#94A3B8"
#         )

#         ax.set_aspect("equal", adjustable="datalim")

#         for spine in ax.spines.values():
#             spine.set_color("#475569")

#         fig.tight_layout()

#         if save_path is not None:
#             fig.savefig(
#                 save_path,
#                 dpi=150,
#                 facecolor=fig.get_facecolor(),
#                 bbox_inches="tight"
#             )

#         if show:
#             plt.show()

#         plt.close(fig)




"""Visualizer for the fly-in using Pygame."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import pygame

from fly_in.models import Graph, Zone, ZoneType


class GraphVisualizer:
    """Visualize the drone network using Pygame."""

    WIDTH = 1400
    HEIGHT = 900

    BACKGROUND = "#0F172A"
    GRID_COLOR = "#334155"
    CONNECTION_COLOR = "#64748B"
    TEXT_COLOR = "#FFFFFF"

    TYPE_COLORS = {
        ZoneType.NORMAL: "#60A5FA",
        ZoneType.RESTRICTED: "#F97316",
        ZoneType.PRIORITY: "#06B6D4",
        ZoneType.BLOCKED: "#6B7280",
    }

    def __init__(self, graph: Graph) -> None:
        """Initialize the visualizer with a graph."""
        self.graph = graph
        self.font: pygame.font.Font | None = None
        self.small_font: pygame.font.Font | None = None

        self.screen: pygame.Surface | None = None

        self.scale = 1.0
        self.offset_x = 0.0
        self.offset_y = 0.0

    def _get_zone_color(self, zone: Zone) -> pygame.Color:
        """Get the display color of a zone."""
        if zone.color:
            try:
                return pygame.Color(zone.color)
            except ValueError:
                pass

        return pygame.Color(self.TYPE_COLORS[zone.zone_type])

    def _calculate_transform(self) -> None:
        """Center and scale the graph inside the available screen."""
        if not self.graph.zones:
            return

        xs = [zone.x for zone in self.graph.zones.values()]
        ys = [zone.y for zone in self.graph.zones.values()]

        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        center_x = (min_x + max_x) / 2
        center_y = (min_y + max_y) / 2

        graph_width = max(max_x - min_x, 1)
        graph_height = max(max_y - min_y, 1)

        padding = 120

        available_width = self.WIDTH - 2 * padding
        available_height = self.HEIGHT - 2 * padding

        self.scale = min(
            available_width / graph_width,
            available_height / graph_height,
        )

        self.offset_x = self.WIDTH / 2 - center_x * self.scale
        self.offset_y = self.HEIGHT / 2 + center_y * self.scale

    def _to_screen(self, x: float, y: float) -> tuple[int, int]:
        """Convert graph coordinates to centered screen coordinates."""
        screen_x = int(self.offset_x + x * self.scale)
        screen_y = int(self.offset_y - y * self.scale)

        return screen_x, screen_y

    def _draw_grid(self, surface: pygame.Surface) -> None:
        """Draw the background grid."""
        grid_spacing = 50

        for x in range(0, self.WIDTH, grid_spacing):
            pygame.draw.line(
                surface,
                self.GRID_COLOR,
                (x, 0),
                (x, self.HEIGHT),
                1,
            )

        for y in range(0, self.HEIGHT, grid_spacing):
            pygame.draw.line(
                surface,
                self.GRID_COLOR,
                (0, y),
                (self.WIDTH, y),
                1,
            )

    def _draw_connections(self, surface: pygame.Surface) -> None:
        """Draw all graph connections."""
        for zone_name, connections in self.graph.adjacency.items():
            for connection in connections:
                if zone_name != connection.zone_a.name:
                    continue

                a = connection.zone_a
                b = connection.zone_b

                start = self._to_screen(a.x, a.y)
                end = self._to_screen(b.x, b.y)

                pygame.draw.line(
                    surface,
                    self.CONNECTION_COLOR,
                    start,
                    end,
                    2,
                )

                if connection.max_link_capacity > 1:
                    mid_x = (start[0] + end[0]) // 2
                    mid_y = (start[1] + end[1]) // 2

                    label = self.small_font.render(
                        f"C:{connection.max_link_capacity}",
                        True,
                        self.TEXT_COLOR,
                    )

                    label_rect = label.get_rect(
                        center=(mid_x, mid_y)
                    )

                    background_rect = label_rect.inflate(12, 8)

                    pygame.draw.rect(
                        surface,
                        "#334155",
                        background_rect,
                        border_radius=5,
                    )

                    surface.blit(label, label_rect)

    def _draw_zones(self, surface: pygame.Surface) -> None:
        """Draw all zones with their attributes."""
        for zone in self.graph.zones.values():
            position = self._to_screen(zone.x, zone.y)
            color = self._get_zone_color(zone)

            if zone.is_start:
                size = 14
                pygame.draw.rect(
                    surface,
                    color,
                    pygame.Rect(
                        position[0] - size,
                        position[1] - size,
                        size * 2,
                        size * 2,
                    ),
                    border_radius=3,
                )

            elif zone.is_end:
                size = 18
                points = [
                    (position[0], position[1] - size),
                    (position[0] + size // 2, position[1] - size // 3),
                    (position[0] + size, position[1]),
                    (position[0] + size // 2, position[1] + size // 3),
                    (position[0], position[1] + size),
                    (position[0] - size // 2, position[1] + size // 3),
                    (position[0] - size, position[1]),
                    (position[0] - size // 2, position[1] - size // 3),
                ]

                pygame.draw.polygon(surface, color, points)

            elif zone.zone_type == ZoneType.BLOCKED:
                size = 13

                pygame.draw.line(
                    surface,
                    color,
                    (position[0] - size, position[1] - size),
                    (position[0] + size, position[1] + size),
                    5,
                )

                pygame.draw.line(
                    surface,
                    color,
                    (position[0] + size, position[1] - size),
                    (position[0] - size, position[1] + size),
                    5,
                )

            else:
                pygame.draw.circle(
                    surface,
                    color,
                    position,
                    13,
                )

            pygame.draw.circle(
                surface,
                self.TEXT_COLOR,
                position,
                16,
                2,
            )

            label = zone.name

            if not zone.is_start and not zone.is_end:
                label += f" ({zone.zone_type.value})"

                if zone.max_drones > 1:
                    label += f" | cap:{zone.max_drones}"

            text = self.small_font.render(
                label,
                True,
                self.TEXT_COLOR,
            )

            text_rect = text.get_rect(
                center=(position[0], position[1] - 30)
            )

            surface.blit(text, text_rect)

    def _draw_legend(self, surface: pygame.Surface) -> None:
        """Display zone type legend."""
        x, y = 25, 25

        pygame.draw.rect(
            surface,
            "#1E293B",
            pygame.Rect(x, y, 190, 150),
            border_radius=8,
        )

        for index, (zone_type, color) in enumerate(
            self.TYPE_COLORS.items()
        ):
            item_y = y + 15 + index * 32

            pygame.draw.circle(
                surface,
                color,
                (x + 20, item_y + 8),
                7,
            )

            label = self.small_font.render(
                zone_type.value.capitalize(),
                True,
                self.TEXT_COLOR,
            )

            surface.blit(label, (x + 40, item_y))

    def _render(self, surface: pygame.Surface) -> None:
        """Render the complete graph."""
        surface.fill(self.BACKGROUND)

        self._draw_grid(surface)
        self._draw_connections(surface)
        self._draw_zones(surface)
        self._draw_legend(surface)

        title = self.font.render(
            "FLY-IN | Drone Network",
            True,
            self.TEXT_COLOR,
        )

        title_rect = title.get_rect(
            center=(self.WIDTH // 2, 35)
        )

        surface.blit(title, title_rect)

    def draw(
        self,
        save_path: Path | None = None,
        show: bool = True,
    ) -> None:
        """
        Render the graph.

        Args:
            save_path: Optional output image path.
            show: Whether to display the visualization.
        """
        pygame.init()

        self.font = pygame.font.SysFont("Arial", 28, bold=True)
        self.small_font = pygame.font.SysFont("Arial", 14)

        self._calculate_transform()

        surface = pygame.Surface(
            (self.WIDTH, self.HEIGHT)
        )

        self._render(surface)

        if save_path is not None:
            save_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            pygame.image.save(surface, str(save_path))

        if show:
            self.screen = pygame.display.set_mode(
                (self.WIDTH, self.HEIGHT)
            )

            pygame.display.set_caption(
                "FLY-IN | Drone Network"
            )

            clock = pygame.time.Clock()
            running = True

            while running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False

                    elif (
                        event.type == pygame.KEYDOWN
                        and event.key == pygame.K_ESCAPE
                    ):
                        running = False

                self.screen.blit(surface, (0, 0))
                pygame.display.flip()

                clock.tick(60)

        pygame.quit()

    # def draw(
    #     self,
    #     save_path: Path | None = None,
    #     show: bool = True,
    # ) -> None:
    #     """Render the graph in mandatory fullscreen mode."""
    #     pygame.init()

    #     self.screen = pygame.display.set_mode(
    #         (0, 0),
    #         pygame.FULLSCREEN,
    #     )

    #     self.WIDTH, self.HEIGHT = self.screen.get_size()

    #     pygame.display.set_caption("FLY-IN | Drone Network")

    #     self.font = pygame.font.SysFont("Arial", 28, bold=True)
    #     self.small_font = pygame.font.SysFont("Arial", 14)

    #     self._calculate_transform()

    #     surface = pygame.Surface((self.WIDTH, self.HEIGHT))
    #     self._render(surface)

    #     if save_path is not None:
    #         save_path.parent.mkdir(parents=True, exist_ok=True)
    #         pygame.image.save(surface, str(save_path))

    #     if show:
    #         clock = pygame.time.Clock()
    #         running = True

    #         while running:
    #             for event in pygame.event.get():
    #                 if event.type == pygame.QUIT:
    #                     running = False

    #                 elif event.type == pygame.KEYDOWN:
    #                     if event.key == pygame.K_ESCAPE:
    #                         running = False

    #             self.screen.blit(surface, (0, 0))
    #             pygame.display.flip()

    #             clock.tick(60)

    #     pygame.quit()
