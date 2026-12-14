"""Visualizer for the fly-in using Pygame."""

from __future__ import annotations

import math
from pathlib import Path
from typing import TYPE_CHECKING

import pygame

from fly_in.models import Graph, Zone, ZoneType

if TYPE_CHECKING:
    from fly_in.simulation.engine import (
        DroneSnapshot,
        SimulationResult,
        TurnRecord,
    )


class GraphVisualizer:
    """Visualize the drone network and simulation using Pygame."""

    WIDTH = 1440
    HEIGHT = 900

    HEADER_HEIGHT = 64
    FOOTER_HEIGHT = 76
    MARGIN = 20

    BACKGROUND = "#0F172A"
    PANEL_BG = "#1E293B"
    PANEL_BORDER = "#334155"
    GRID_COLOR = "#1E293B"
    CONNECTION_COLOR = "#475569"
    RESTRICTED_EDGE_COLOR = "#B45309"
    TEXT_COLOR = "#F8FAFC"
    MUTED_TEXT = "#94A3B8"

    TYPE_COLORS: dict[ZoneType, str] = {
        ZoneType.NORMAL: "#60A5FA",
        ZoneType.RESTRICTED: "#F97316",
        ZoneType.PRIORITY: "#06B6D4",
        ZoneType.BLOCKED: "#6B7280",
    }

    DRONE_PALETTE: tuple[str, ...] = (
        "#FACC15",
        "#38BDF8",
        "#34D399",
        "#F472B6",
        "#FB923C",
        "#A78BFA",
        "#A3E635",
        "#2DD4BF",
        "#F87171",
        "#FBBF24",
        "#60A5FA",
        "#E879F9",
    )

    LABEL_MODES: tuple[str, ...] = ("Smart", "Full", "Minimal")

    def __init__(self, graph: Graph) -> None:
        """Initialize the visualizer with a graph."""
        self.graph = graph
        self.font: pygame.font.Font | None = None
        self.medium_font: pygame.font.Font | None = None
        self.small_font: pygame.font.Font | None = None
        self.tiny_font: pygame.font.Font | None = None
        self.screen: pygame.Surface | None = None

        self.canvas_rect = pygame.Rect(
            self.MARGIN,
            self.HEADER_HEIGHT + 12,
            self.WIDTH - self.MARGIN * 2,
            self.HEIGHT - self.HEADER_HEIGHT - self.FOOTER_HEIGHT - 24,
        )
        self.reset_button_rect = pygame.Rect(
            self.WIDTH - 144,
            self.HEIGHT - self.FOOTER_HEIGHT + 18,
            120,
            40,
        )

        self.base_scale_x = 1.0
        self.base_scale_y = 1.0
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.center_x = 0.0
        self.center_y = 0.0

        self.label_mode_idx = 0
        self.selected_drone_id: int | None = None
        self.drone_hitboxes: list[tuple[pygame.Rect, int]] = []
        self.label_cache_key: tuple[int, float, float, float, float] | None = (
            None
        )
        self.cached_labels: list[tuple[Zone, str, pygame.Rect]] = []
        self.cached_cap_badges: list[tuple[pygame.Surface, pygame.Rect]] = []

    @property
    def _scale_x(self) -> float:
        """Return effective horizontal pixels-per-unit scale."""
        return self.base_scale_x * self.zoom

    @property
    def _scale_y(self) -> float:
        """Return effective vertical pixels-per-unit scale."""
        return self.base_scale_y * self.zoom

    def _drone_color(self, drone_id: int) -> str:
        """Return a deterministic high-contrast color for a drone."""
        return self.DRONE_PALETTE[(drone_id - 1) % len(self.DRONE_PALETTE)]

    def _get_zone_color(self, zone: Zone) -> pygame.Color:
        """Get the display color of a zone."""
        if zone.color is not None:
            return pygame.Color(*zone.color.rgb)
        return pygame.Color(zone.zone_type.default_color)

    def _calculate_transform(self) -> None:
        """Center and scale the graph inside the canvas area."""
        if not self.graph.zones:
            return

        xs = [zone.x for zone in self.graph.zones.values()]
        ys = [zone.y for zone in self.graph.zones.values()]

        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        self.center_x = (min_x + max_x) / 2
        self.center_y = (min_y + max_y) / 2

        graph_width = max(max_x - min_x, 1)
        graph_height = max(max_y - min_y, 1)

        padding = 85
        avail_w = max(self.canvas_rect.width - 2 * padding, 100)
        avail_h = max(self.canvas_rect.height - 2 * padding, 100)

        uniform = min(avail_w / graph_width, avail_h / graph_height)
        self.base_scale_x = uniform
        self.base_scale_y = min(avail_h / graph_height, uniform * 1.85)
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.label_cache_key = None

    def _to_screen(self, x: float, y: float) -> tuple[int, int]:
        """Convert graph coordinates to canvas screen coordinates."""
        sx = (
            self.canvas_rect.centerx
            + (x - self.center_x) * self._scale_x
            + self.pan_x
        )
        sy = (
            self.canvas_rect.centery
            - (y - self.center_y) * self._scale_y
            + self.pan_y
        )
        return int(sx), int(sy)

    def _node_radius(self) -> int:
        """Compute node radius adapted to current zoom/scale."""
        return max(10, min(16, int(min(self._scale_x, self._scale_y) * 0.2)))

    def _draw_pill(
        self,
        surface: pygame.Surface,
        text_surf: pygame.Surface,
        rect: pygame.Rect,
        bg_color: str,
        border_color: str | None = None,
        alpha: int = 230,
        radius: int = 6,
    ) -> None:
        """Draw a rounded pill box with centered text."""
        pill = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        bg = pygame.Color(bg_color)
        bg.a = alpha
        pygame.draw.rect(
            pill, bg, pygame.Rect(0, 0, rect.width, rect.height),
            border_radius=radius,
        )
        if border_color is not None:
            pygame.draw.rect(
                pill,
                pygame.Color(border_color),
                pygame.Rect(0, 0, rect.width, rect.height),
                width=1,
                border_radius=radius,
            )
        surface.blit(pill, rect.topleft)
        text_rect = text_surf.get_rect(center=rect.center)
        surface.blit(text_surf, text_rect)

    def _draw_grid(self, surface: pygame.Surface) -> None:
        """Draw the subtle background grid inside the canvas."""
        pygame.draw.rect(
            surface, "#0B1120", self.canvas_rect, border_radius=10
        )
        step = 50
        for x in range(self.canvas_rect.left, self.canvas_rect.right, step):
            pygame.draw.line(
                surface,
                self.GRID_COLOR,
                (x, self.canvas_rect.top),
                (x, self.canvas_rect.bottom),
                1,
            )
        for y in range(self.canvas_rect.top, self.canvas_rect.bottom, step):
            pygame.draw.line(
                surface,
                self.GRID_COLOR,
                (self.canvas_rect.left, y),
                (self.canvas_rect.right, y),
                1,
            )

    def _draw_connections(
        self,
        surface: pygame.Surface,
        selected_location: str | None = None,
    ) -> None:
        """Draw all graph connections cleanly behind zones and labels."""
        node_r = self._node_radius()
        zone_rects = [
            pygame.Rect(
                pos[0] - node_r - 8,
                pos[1] - node_r - 8,
                (node_r + 8) * 2,
                (node_r + 8) * 2,
            )
            for pos in (
                self._to_screen(z.x, z.y) for z in self.graph.zones.values()
            )
        ]

        cap_badges: list[tuple[pygame.Surface, pygame.Rect]] = []
        for zone_name, connections in self.graph.adjacency.items():
            for connection in connections:
                if zone_name != connection.zone_a.name:
                    continue

                a = connection.zone_a
                b = connection.zone_b
                start = self._to_screen(a.x, a.y)
                end = self._to_screen(b.x, b.y)

                is_restricted = (
                    a.zone_type == ZoneType.RESTRICTED
                    or b.zone_type == ZoneType.RESTRICTED
                )
                is_highlighted = (
                    selected_location is not None
                    and selected_location == connection.name
                )

                color = self.CONNECTION_COLOR
                width = 2
                if is_restricted:
                    color = self.RESTRICTED_EDGE_COLOR
                if connection.max_link_capacity > 1:
                    width = 3
                if is_highlighted:
                    color = "#FACC15"
                    width = 4

                pygame.draw.line(surface, color, start, end, width)

                if (
                    connection.max_link_capacity > 1
                    and self.tiny_font is not None
                ):
                    mid_x = (start[0] + end[0]) // 2
                    mid_y = (start[1] + end[1]) // 2
                    badge = self.tiny_font.render(
                        f"×{connection.max_link_capacity}",
                        True,
                        "#E2E8F0",
                    )
                    rect = badge.get_rect(center=(mid_x, mid_y)).inflate(10, 4)
                    if not any(rect.colliderect(zr) for zr in zone_rects):
                        cap_badges.append((badge, rect))

        self.cached_cap_badges = cap_badges
        for badge, rect in cap_badges:
            self._draw_pill(
                surface, badge, rect, self.PANEL_BG, self.PANEL_BORDER, 225, 4
            )

    def _zone_label_text(self, zone: Zone) -> str:
        """Build concise label text based on active label mode."""
        mode = self.LABEL_MODES[self.label_mode_idx]
        if mode == "Minimal":
            if zone.is_start or zone.is_end:
                return zone.name
            return ""

        text = zone.name
        if not zone.is_start and not zone.is_end:
            if zone.max_drones > 1:
                text += f" ×{zone.max_drones}"
            if mode == "Full":
                if zone.zone_type != ZoneType.NORMAL:
                    text += f" ({zone.zone_type.value})"
            elif zone.zone_type == ZoneType.RESTRICTED:
                text += " (2t)"
        return text

    def _compute_label_rects(self) -> list[tuple[Zone, str, pygame.Rect]]:
        """Place zone labels without overlapping nodes or other labels."""
        key = (
            self.label_mode_idx,
            round(self._scale_x, 4),
            round(self._scale_y, 4),
            round(self.pan_x, 2),
            round(self.pan_y, 2),
        )
        if self.label_cache_key == key:
            return self.cached_labels

        if self.tiny_font is None:
            return []

        node_r = self._node_radius()
        obstacles: list[pygame.Rect] = []
        for zone in self.graph.zones.values():
            px, py = self._to_screen(zone.x, zone.y)
            pad = (
                node_r + 24
                if (zone.is_start or zone.is_end or zone.max_drones > 1)
                else node_r + 6
            )
            obstacles.append(
                pygame.Rect(px - pad, py - pad, pad * 2, pad * 2)
            )
        for _, cap_rect in self.cached_cap_badges:
            obstacles.append(cap_rect.inflate(4, 4))

        ordered_zones = sorted(
            self.graph.zones.values(),
            key=lambda z: (
                0 if (z.is_start or z.is_end) else 1,
                z.y,
                z.x,
            ),
        )

        placed: list[tuple[Zone, str, pygame.Rect]] = []
        placed_rects: list[pygame.Rect] = []
        inner_canvas = self.canvas_rect.inflate(-8, -8)

        for zone in ordered_zones:
            label = self._zone_label_text(zone)
            if not label:
                continue

            px, py = self._to_screen(zone.x, zone.y)
            text_w, text_h = self.tiny_font.size(label)
            box_w = text_w + 10
            box_h = text_h + 4
            is_multi = zone.is_start or zone.is_end or zone.max_drones > 1
            gap = node_r + (26 if is_multi else 7)

            candidates = [
                (px - box_w // 2, py - gap - box_h),
                (px - box_w // 2, py + gap),
                (px + gap, py - box_h // 2),
                (px - gap - box_w, py - box_h // 2),
                (px + gap // 2, py - gap - box_h),
                (px - gap // 2 - box_w, py - gap - box_h),
                (px + gap // 2, py + gap),
                (px - gap // 2 - box_w, py + gap),
                (px - box_w // 2, py - gap - box_h - 18),
                (px - box_w // 2, py + gap + 18),
            ]

            best_rect: pygame.Rect | None = None
            best_score = float("inf")

            for cx, cy in candidates:
                cand = pygame.Rect(cx, cy, box_w, box_h)
                score = 0.0
                if not inner_canvas.contains(cand):
                    score += 5000.0
                for obs in obstacles:
                    if cand.colliderect(obs):
                        inter = cand.clip(obs)
                        score += float(inter.width * inter.height) * 4.0
                for prev in placed_rects:
                    if cand.colliderect(prev):
                        inter = cand.clip(prev)
                        score += float(inter.width * inter.height) * 2.0
                if score == 0.0:
                    best_rect = cand
                    break
                if score < best_score:
                    best_score = score
                    best_rect = cand

            if best_rect is not None:
                placed.append((zone, label, best_rect))
                placed_rects.append(best_rect)

        self.label_cache_key = key
        self.cached_labels = placed
        return placed

    def _draw_zones(
        self,
        surface: pygame.Surface,
        zone_occupancy: dict[str, int] | None = None,
    ) -> None:
        """Draw zone nodes with distinct shapes and occupancy badges."""
        radius = self._node_radius()
        for zone in self.graph.zones.values():
            pos = self._to_screen(zone.x, zone.y)
            color = self._get_zone_color(zone)

            if zone.is_start:
                rect = pygame.Rect(
                    pos[0] - radius,
                    pos[1] - radius,
                    radius * 2,
                    radius * 2,
                )
                pygame.draw.rect(surface, color, rect, border_radius=4)
                pygame.draw.rect(
                    surface, self.TEXT_COLOR, rect, 2, border_radius=4
                )
            elif zone.is_end:
                s = radius + 4
                points = [
                    (pos[0], pos[1] - s),
                    (pos[0] + s // 2, pos[1] - s // 3),
                    (pos[0] + s, pos[1]),
                    (pos[0] + s // 2, pos[1] + s // 3),
                    (pos[0], pos[1] + s),
                    (pos[0] - s // 2, pos[1] + s // 3),
                    (pos[0] - s, pos[1]),
                    (pos[0] - s // 2, pos[1] - s // 3),
                ]
                pygame.draw.polygon(surface, color, points)
                pygame.draw.polygon(surface, self.TEXT_COLOR, points, 2)
            elif zone.zone_type == ZoneType.BLOCKED:
                pygame.draw.circle(surface, "#1E293B", pos, radius)
                pygame.draw.circle(surface, color, pos, radius, 2)
                off = radius - 4
                pygame.draw.line(
                    surface,
                    color,
                    (pos[0] - off, pos[1] - off),
                    (pos[0] + off, pos[1] + off),
                    3,
                )
                pygame.draw.line(
                    surface,
                    color,
                    (pos[0] + off, pos[1] - off),
                    (pos[0] - off, pos[1] + off),
                    3,
                )
            else:
                pygame.draw.circle(surface, color, pos, radius)
                ring_color = self.TEXT_COLOR
                if zone.zone_type == ZoneType.RESTRICTED:
                    ring_color = "#F97316"
                elif zone.zone_type == ZoneType.PRIORITY:
                    ring_color = "#22D3EE"
                pygame.draw.circle(surface, ring_color, pos, radius + 2, 2)

            if (
                zone_occupancy is not None
                and self.tiny_font is not None
                and not zone.is_start
                and not zone.is_end
                and zone.zone_type != ZoneType.BLOCKED
            ):
                count = zone_occupancy.get(zone.name, 0)
                if count > 0 and zone.max_drones > 1:
                    occ = f"{count}/{zone.max_drones}"
                    occ_bg = (
                        "#DC2626" if count >= zone.max_drones else "#0F172A"
                    )
                    occ_surf = self.tiny_font.render(
                        occ, True, self.TEXT_COLOR
                    )
                    occ_rect = occ_surf.get_rect(
                        center=(pos[0] + radius + 4, pos[1] + radius)
                    ).inflate(6, 2)
                    self._draw_pill(
                        surface, occ_surf, occ_rect, occ_bg, "#475569", 240, 4
                    )

    def _draw_zone_labels(self, surface: pygame.Surface) -> None:
        """Render non-overlapping zone name pills."""
        if self.tiny_font is None:
            return
        for zone, label, rect in self._compute_label_rects():
            border = self.PANEL_BORDER
            if zone.is_start:
                border = "#22C55E"
            elif zone.is_end:
                border = "#FACC15"
            text_surf = self.tiny_font.render(label, True, self.TEXT_COLOR)
            self._draw_pill(
                surface, text_surf, rect, "#0F172A", border, 225, 5
            )

    def _draw_drones(
        self,
        surface: pygame.Surface,
        drone_coords: dict[int, tuple[float, float]],
        drone_statuses: dict[int, str],
        progress: float,
    ) -> None:
        """Draw all active drones on top with unique colors and badges."""
        self.drone_hitboxes = []
        if self.tiny_font is None:
            return

        grouped: dict[tuple[int, int], list[int]] = {}
        for drone_id, coords in sorted(drone_coords.items()):
            sx, sy = self._to_screen(coords[0], coords[1])
            grouped.setdefault((sx, sy), []).append(drone_id)

        for (bx, by), drone_ids in grouped.items():
            total = len(drone_ids)
            visible_ids = drone_ids if total <= 6 else drone_ids[:5]
            ring_r = 22 if total > 1 else 0

            items: list[tuple[int, str, str, bool]] = []
            for did in visible_ids:
                items.append(
                    (
                        did,
                        f"D{did}",
                        self._drone_color(did),
                        drone_statuses.get(did) == "in_transit",
                    )
                )
            if total > 6:
                items.append((-1, f"+{total - 5}", "#475569", False))

            count = len(items)
            for idx, (did, tag, color_hex, in_transit) in enumerate(items):
                if count == 1:
                    px, py = bx, by
                else:
                    angle = (2 * math.pi * idx / count) - math.pi / 2
                    px = int(bx + math.cos(angle) * ring_r)
                    py = int(by + math.sin(angle) * ring_r)

                text_color = "#0F172A" if did != -1 else "#FFFFFF"
                tag_surf = self.tiny_font.render(tag, True, text_color)
                pill_w = max(24, tag_surf.get_width() + 10)
                pill_h = 18
                pill_rect = pygame.Rect(0, 0, pill_w, pill_h)
                pill_rect.center = (px, py)

                if did != -1 and did == self.selected_drone_id:
                    halo = pill_rect.inflate(8, 8)
                    pygame.draw.rect(
                        surface, "#FFFFFF", halo, width=2, border_radius=10
                    )
                elif in_transit:
                    pulse = int(4 + 2 * math.sin(progress * math.pi * 2))
                    halo = pill_rect.inflate(pulse, pulse)
                    pygame.draw.rect(
                        surface, "#F97316", halo, width=2, border_radius=9
                    )

                pygame.draw.rect(
                    surface, color_hex, pill_rect, border_radius=9
                )
                pygame.draw.rect(
                    surface, "#0F172A", pill_rect, width=2, border_radius=9
                )
                tag_rect = tag_surf.get_rect(center=pill_rect.center)
                surface.blit(tag_surf, tag_rect)

                if did != -1:
                    self.drone_hitboxes.append((pill_rect, did))

    def _draw_header(
        self,
        surface: pygame.Surface,
        turn: int,
        total_turns: int,
        delivered: int,
        total_drones: int,
    ) -> None:
        """Draw the top header bar with title, turn counter, and legend."""
        header = pygame.Rect(0, 0, self.WIDTH, self.HEADER_HEIGHT)
        pygame.draw.rect(surface, self.PANEL_BG, header)
        pygame.draw.line(
            surface,
            self.PANEL_BORDER,
            (0, self.HEADER_HEIGHT),
            (self.WIDTH, self.HEADER_HEIGHT),
            2,
        )

        if self.font is not None:
            title = self.font.render("FLY-IN", True, self.TEXT_COLOR)
            surface.blit(title, (24, 15))

        if self.medium_font is not None:
            counter = (
                f"Turn {turn}/{total_turns}   •   "
                f"Delivered {delivered}/{total_drones}"
            )
            c_surf = self.medium_font.render(counter, True, "#38BDF8")
            surface.blit(c_surf, (150, 21))

        if self.tiny_font is not None:
            legend_items = [
                ("Start", "#22C55E"),
                ("Goal", "#FACC15"),
                ("Normal", self.TYPE_COLORS[ZoneType.NORMAL]),
                ("Restricted (2t)", self.TYPE_COLORS[ZoneType.RESTRICTED]),
                ("Priority", self.TYPE_COLORS[ZoneType.PRIORITY]),
                ("Blocked", self.TYPE_COLORS[ZoneType.BLOCKED]),
            ]
            x = self.WIDTH - 24
            for text, col in reversed(legend_items):
                t_surf = self.tiny_font.render(text, True, self.TEXT_COLOR)
                x -= t_surf.get_width()
                surface.blit(t_surf, (x, 24))
                x -= 16
                pygame.draw.circle(surface, col, (x + 4, 31), 6)
                x -= 18

    def _draw_footer(
        self,
        surface: pygame.Surface,
        turn_record: TurnRecord | None,
        paused: bool,
        mouse_pos: tuple[int, int],
    ) -> None:
        """Draw the bottom bar with turn moves, controls, and reset button."""
        footer = pygame.Rect(
            0, self.HEIGHT - self.FOOTER_HEIGHT, self.WIDTH, self.FOOTER_HEIGHT
        )
        pygame.draw.rect(surface, self.PANEL_BG, footer)
        pygame.draw.line(
            surface,
            self.PANEL_BORDER,
            (0, footer.top),
            (self.WIDTH, footer.top),
            2,
        )

        if self.small_font is None or self.tiny_font is None:
            return

        if turn_record is None:
            moves_text = "Turn 0: All drones ready at start_hub"
        else:
            line = turn_record.format_line() or "No movements"
            moves_text = f"Turn {turn_record.turn} moves:  {line}"
            if len(moves_text) > 155:
                moves_text = moves_text[:152] + "..."

        m_surf = self.small_font.render(moves_text, True, self.TEXT_COLOR)
        surface.blit(m_surf, (24, footer.top + 12))

        state_lbl = "PAUSED" if paused else "PLAYING"
        mode_lbl = self.LABEL_MODES[self.label_mode_idx]
        controls = (
            f"[{state_lbl}]  SPACE: Play/Pause  |  LEFT/RIGHT: Step  |  "
            f"L: Labels ({mode_lbl})  |  Wheel/Drag: Zoom/Pan  |  "
            "V: Reset View  |  R: Reset Turns  |  ESC: Quit"
        )
        c_surf = self.tiny_font.render(controls, True, self.MUTED_TEXT)
        surface.blit(c_surf, (24, footer.top + 44))

        is_hover = self.reset_button_rect.collidepoint(mouse_pos)
        btn_bg = "#3B82F6" if is_hover else "#2563EB"
        pygame.draw.rect(
            surface, btn_bg, self.reset_button_rect, border_radius=8
        )
        pygame.draw.rect(
            surface, "#93C5FD", self.reset_button_rect, 1, border_radius=8
        )
        btn_surf = self.small_font.render("Reset (R)", True, "#FFFFFF")
        surface.blit(
            btn_surf, btn_surf.get_rect(center=self.reset_button_rect.center)
        )

    def _draw_hover_tooltip(
        self,
        surface: pygame.Surface,
        mouse_pos: tuple[int, int],
        states: dict[int, DroneSnapshot],
    ) -> None:
        """Show detailed zone info when hovering over a zone."""
        if (
            self.tiny_font is None
            or not self.canvas_rect.collidepoint(mouse_pos)
        ):
            return

        hit_r = self._node_radius() + 6
        hovered: Zone | None = None
        for zone in self.graph.zones.values():
            zx, zy = self._to_screen(zone.x, zone.y)
            if math.hypot(mouse_pos[0] - zx, mouse_pos[1] - zy) <= hit_r:
                hovered = zone
                break

        if hovered is None:
            return

        here = [
            f"D{did}"
            for did, snap in sorted(states.items())
            if snap.location == hovered.name and snap.status != "in_transit"
        ]
        cap_str = (
            "inf"
            if (hovered.is_start or hovered.is_end)
            else str(hovered.max_drones)
        )
        lines = [
            f"{hovered.name} ({hovered.zone_type.value})",
            f"Coords: ({hovered.x}, {hovered.y})  |  Cap: {cap_str}",
            f"Drones: {', '.join(here) if here else 'none'}",
        ]

        widths = [self.tiny_font.size(line)[0] for line in lines]
        box_w = max(widths) + 20
        box_h = len(lines) * 18 + 14
        tx = min(mouse_pos[0] + 16, self.canvas_rect.right - box_w - 8)
        ty = min(mouse_pos[1] + 16, self.canvas_rect.bottom - box_h - 8)
        box = pygame.Rect(tx, ty, box_w, box_h)

        pygame.draw.rect(surface, "#020617", box, border_radius=8)
        pygame.draw.rect(surface, "#38BDF8", box, 1, border_radius=8)
        for idx, line in enumerate(lines):
            t_surf = self.tiny_font.render(line, True, self.TEXT_COLOR)
            surface.blit(t_surf, (box.x + 10, box.y + 8 + idx * 18))

    def _init_fonts(self) -> None:
        """Initialize Pygame fonts."""
        self.font = pygame.font.SysFont("Arial", 24, bold=True)
        self.medium_font = pygame.font.SysFont("Arial", 17, bold=True)
        self.small_font = pygame.font.SysFont("Arial", 14)
        self.tiny_font = pygame.font.SysFont("Arial", 12, bold=True)

    def _build_frames(
        self,
        result: SimulationResult,
    ) -> list[tuple[TurnRecord | None, dict[int, DroneSnapshot]]]:
        """Build frame 0 (initial state) followed by each simulation turn."""
        from fly_in.simulation.engine import DroneSnapshot

        start = self.graph.start_zone
        if start is None or not result.turns:
            return []

        first_states = result.turns[0].drone_states
        drone_ids = sorted(first_states.keys())
        frame0_states = {
            did: DroneSnapshot(
                x=float(start.x),
                y=float(start.y),
                status="waiting",
                location=start.name,
            )
            for did in drone_ids
        }
        frames: list[tuple[TurnRecord | None, dict[int, DroneSnapshot]]] = [
            (None, frame0_states)
        ]
        for record in result.turns:
            frames.append((record, record.drone_states))
        return frames

    def draw(
        self,
        save_path: Path | None = None,
        show: bool = True,
    ) -> None:
        """Render the static graph and optionally display or save it."""
        pygame.init()
        self._init_fonts()
        self._calculate_transform()

        surface = pygame.Surface((self.WIDTH, self.HEIGHT))
        surface.fill(self.BACKGROUND)
        self._draw_header(surface, 0, 0, 0, 0)
        surface.set_clip(self.canvas_rect)
        self._draw_grid(surface)
        self._draw_connections(surface)
        self._draw_zones(surface)
        self._draw_zone_labels(surface)
        surface.set_clip(None)

        if save_path is not None:
            save_path.parent.mkdir(parents=True, exist_ok=True)
            pygame.image.save(surface, str(save_path))

        if show:
            self.screen = pygame.display.set_mode((self.WIDTH, self.HEIGHT))
            pygame.display.set_caption("FLY-IN | Drone Network")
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

    def animate(self, result: SimulationResult) -> None:
        """Animate drone movements turn by turn with smooth transitions."""
        pygame.init()
        self._init_fonts()
        self._calculate_transform()

        frames = self._build_frames(result)
        if not frames:
            pygame.quit()
            return

        self.screen = pygame.display.set_mode((self.WIDTH, self.HEIGHT))
        pygame.display.set_caption("FLY-IN | Simulation Viewer")

        clock = pygame.time.Clock()
        frame_idx = 0
        anim_progress = 1.0
        paused = False
        hold_ms = 0.0
        dragging = False
        drag_start = (0, 0)
        running = True

        while running:
            dt = float(clock.tick(60))

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        paused = not paused
                    elif event.key == pygame.K_RIGHT:
                        if frame_idx < len(frames) - 1:
                            frame_idx += 1
                            anim_progress = 0.0
                            hold_ms = 0.0
                    elif event.key == pygame.K_LEFT:
                        if frame_idx > 0:
                            frame_idx -= 1
                            anim_progress = 1.0
                            hold_ms = 0.0
                    elif event.key == pygame.K_l:
                        self.label_mode_idx = (
                            self.label_mode_idx + 1
                        ) % len(self.LABEL_MODES)
                        self.label_cache_key = None
                    elif event.key == pygame.K_r:
                        frame_idx = 0
                        anim_progress = 1.0
                        hold_ms = 0.0
                        paused = False
                    elif event.key == pygame.K_v:
                        self._calculate_transform()
                elif event.type == pygame.MOUSEWHEEL:
                    factor = 1.12 if event.y > 0 else 0.89
                    self.zoom = max(0.5, min(4.0, self.zoom * factor))
                    self.label_cache_key = None
                elif (
                    event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                ):
                    if self.reset_button_rect.collidepoint(event.pos):
                        frame_idx = 0
                        anim_progress = 1.0
                        hold_ms = 0.0
                        paused = False
                        continue

                    clicked_id: int | None = None
                    for rect, did in self.drone_hitboxes:
                        if rect.collidepoint(event.pos):
                            clicked_id = did
                            break
                    if clicked_id is not None:
                        self.selected_drone_id = (
                            None
                            if self.selected_drone_id == clicked_id
                            else clicked_id
                        )
                    elif self.canvas_rect.collidepoint(event.pos):
                        dragging = True
                        drag_start = event.pos
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    dragging = False
                elif event.type == pygame.MOUSEMOTION and dragging:
                    dx = event.pos[0] - drag_start[0]
                    dy = event.pos[1] - drag_start[1]
                    self.pan_x += dx
                    self.pan_y += dy
                    drag_start = event.pos
                    self.label_cache_key = None

            if anim_progress < 1.0:
                anim_progress = min(1.0, anim_progress + dt / 420.0)
            elif not paused and frame_idx < len(frames) - 1:
                hold_ms += dt
                if hold_ms >= 300.0:
                    hold_ms = 0.0
                    frame_idx += 1
                    anim_progress = 0.0

            turn_rec, curr_states = frames[frame_idx]
            prev_states = frames[max(0, frame_idx - 1)][1]
            ease = anim_progress * anim_progress * (3.0 - 2.0 * anim_progress)

            interp_coords: dict[int, tuple[float, float]] = {}
            statuses: dict[int, str] = {}
            zone_occ: dict[str, int] = {}
            for did, snap in curr_states.items():
                p_snap = prev_states.get(did, snap)
                ix = p_snap.x + (snap.x - p_snap.x) * ease
                iy = p_snap.y + (snap.y - p_snap.y) * ease
                interp_coords[did] = (ix, iy)
                statuses[did] = snap.status
                if snap.status not in ("in_transit", "delivered"):
                    zone_occ[snap.location] = (
                        zone_occ.get(snap.location, 0) + 1
                    )

            delivered = sum(
                1 for s in curr_states.values() if s.status == "delivered"
            )
            turn_num = turn_rec.turn if turn_rec is not None else 0
            selected_loc = (
                curr_states[self.selected_drone_id].location
                if self.selected_drone_id in curr_states
                else None
            )
            mouse_pos = pygame.mouse.get_pos()

            self.screen.fill(self.BACKGROUND)
            self._draw_header(
                self.screen,
                turn_num,
                result.total_turns,
                delivered,
                len(curr_states),
            )
            self._draw_footer(self.screen, turn_rec, paused, mouse_pos)

            self.screen.set_clip(self.canvas_rect)
            self._draw_grid(self.screen)
            self._draw_connections(self.screen, selected_loc)
            self._draw_zones(self.screen, zone_occ)
            self._draw_zone_labels(self.screen)
            self._draw_drones(
                self.screen, interp_coords, statuses, anim_progress
            )
            self._draw_hover_tooltip(self.screen, mouse_pos, curr_states)
            self.screen.set_clip(None)
            pygame.draw.rect(
                self.screen,
                self.PANEL_BORDER,
                self.canvas_rect,
                1,
                border_radius=10,
            )

            pygame.display.flip()

        pygame.quit()
