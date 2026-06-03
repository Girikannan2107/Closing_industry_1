from __future__ import annotations
from dataclasses import dataclass, field
import cv2
import numpy as np

@dataclass
class LineSegment:
    coord: int
    x_start: int = 0
    x_end:   int = 0
    y_start: int = 0
    y_end:   int = 0
    coverage: float = 0.0
    is_full_width: bool = False

@dataclass
class GridStructure:
    image_w: int
    image_h: int
    full_h_lines:    list[int] = field(default_factory=list)
    partial_h_lines: list[LineSegment] = field(default_factory=list)
    v_lines:         list[LineSegment] = field(default_factory=list)

    @property
    def all_h_coords(self) -> list[int]:
        partial_y = [s.coord for s in self.partial_h_lines]
        return sorted(set(self.full_h_lines + partial_y))

    @property
    def table_bbox(self) -> tuple[int, int, int, int]:
        ys = self.all_h_coords
        xs = [s.x_start for s in self.v_lines] + [s.x_end for s in self.v_lines]
        if not ys or not xs:
            return (0, 0, self.image_w, self.image_h)
        return (min(xs), min(ys), max(xs), max(ys))

class GridDetector:
    def __init__(
        self,
        full_h_min_coverage: float = 0.85,
        any_h_min_coverage: float = 0.12,
        h_cluster_gap: int = 10,
        v_border_min_ratio: float = 0.30,
        v_min_score: float = 2.0,
        merge_gap: int = 20,
        min_row_height: int = 20,
        right_panel_x_fraction: float = 0.62,
    ):
        self.full_h_min_coverage    = full_h_min_coverage
        self.any_h_min_coverage     = any_h_min_coverage
        self.h_cluster_gap          = h_cluster_gap
        self.v_border_min_ratio     = v_border_min_ratio
        self.v_min_score            = v_min_score
        self.merge_gap              = merge_gap
        self.min_row_height         = min_row_height
        self.right_panel_x_fraction = right_panel_x_fraction

    def detect(self, image: np.ndarray) -> GridStructure:
        if len(image.shape) == 2:
            image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)

        h_img, w_img = image.shape[:2]
        line_mask = self._build_line_mask(image)

        full_h, partial_h_segs = self._detect_horizontals(line_mask, w_img, h_img)
        v_segs                 = self._detect_verticals(line_mask, full_h, w_img, h_img)

        gs = GridStructure(
            image_w=w_img,
            image_h=h_img,
            full_h_lines=full_h,
            partial_h_lines=partial_h_segs,
            v_lines=v_segs,
        )
        return gs

    def _build_line_mask(self, bgr: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        hsv  = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        green_mask = cv2.inRange(hsv, np.array([35, 30,  50]), np.array([85, 255, 255]))
        _, dark_mask = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY_INV)
        combined = cv2.bitwise_or(green_mask, dark_mask)
        clean_k  = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        combined = cv2.morphologyEx(combined, cv2.MORPH_OPEN, clean_k)
        return combined

    def _detect_horizontals(self, mask: np.ndarray, w: int, h: int) -> tuple[list[int], list[LineSegment]]:
        row_sums = np.sum(mask, axis=1) / 255
        full_rows  = np.where(row_sums > w * self.full_h_min_coverage)[0]
        full_h     = self._cluster_coords(full_rows, row_sums, self.h_cluster_gap) or []

        rp_x     = int(w * self.right_panel_x_fraction)
        rp_panel = mask[:, rp_x:]
        rp_w     = rp_panel.shape[1]
        rp_sums  = np.sum(rp_panel, axis=1) / 255

        partial_rows = np.where(rp_sums > rp_w * self.any_h_min_coverage)[0]
        all_partial  = self._cluster_coords(partial_rows, rp_sums, self.h_cluster_gap) or []

        def is_new(y: int) -> bool:
            return all(abs(y - fy) > self.merge_gap for fy in full_h)

        partial_segs: list[LineSegment] = []
        for y in all_partial:
            if is_new(y):
                cov = float(rp_sums[y] / rp_w)
                partial_segs.append(LineSegment(
                    coord=y,
                    x_start=rp_x, x_end=w,
                    y_start=y,    y_end=y,
                    coverage=cov,
                    is_full_width=False,
                ))

        return full_h, partial_segs

    def _cluster_coords(self, raw: np.ndarray, scores: np.ndarray, gap: int) -> list[int]:
        if raw is None or len(raw) == 0:
            return []
        groups: list[list[int]] = []
        g = [int(raw[0])]
        for v in raw[1:]:
            if v - g[-1] <= gap:
                g.append(int(v))
            else:
                groups.append(g)
                g = [int(v)]
        groups.append(g)
        return [max(grp, key=lambda v: scores[v]) for grp in groups]

    def _detect_verticals(self, mask: np.ndarray, h_lines: list[int], w: int, h: int) -> list[LineSegment]:
        boundaries  = [0] + sorted(h_lines) + [h]
        col_scores  = np.zeros(w, dtype=float)
        band_counts = 0

        for i in range(len(boundaries) - 1):
            y0, y1  = boundaries[i], boundaries[i + 1]
            band_h  = y1 - y0
            if band_h < self.min_row_height:
                continue

            band      = mask[y0:y1, :]
            col_dark  = np.sum(band, axis=0) / 255
            is_border = col_dark >= (band_h * self.v_border_min_ratio)
            col_scores += is_border.astype(float)
            band_counts += 1

        v_cols = np.where(col_scores >= self.v_min_score)[0]
        if not len(v_cols):
            v_cols = np.where(col_scores >= 1)[0]
            if not len(v_cols):
                return []

        groups: list[list[int]] = []
        g = [int(v_cols[0])]
        for x in v_cols[1:]:
            if x - g[-1] <= self.merge_gap:
                g.append(int(x))
            else:
                groups.append(g)
                g = [int(x)]
        groups.append(g)

        segs: list[LineSegment] = []
        for grp in groups:
            x_pos = int(np.mean(grp))
            col = mask[:, max(0, x_pos - 2): x_pos + 3]
            row_has_px = np.any(col > 0, axis=1)

            spans: list[tuple[int, int]] = []
            in_span, s0 = False, 0
            for y_idx, has in enumerate(row_has_px):
                if has and not in_span:
                    s0, in_span = y_idx, True
                elif not has and in_span:
                    if y_idx - s0 > 30:
                        spans.append((s0, y_idx))
                    in_span = False
            if in_span and h - s0 > 30:
                spans.append((s0, h))

            y_start = spans[0][0]  if spans else 0
            y_end   = spans[-1][1] if spans else h
            total   = sum(e - s for s, e in spans)
            cov     = total / h

            segs.append(LineSegment(
                coord=x_pos,
                x_start=x_pos, x_end=x_pos,
                y_start=y_start, y_end=y_end,
                coverage=cov,
                is_full_width=(cov > 0.7),
            ))

        return segs

def draw_grid(image: np.ndarray, grid: GridStructure) -> np.ndarray:
    vis = image.copy()
    h, w = vis.shape[:2]
    for y in grid.full_h_lines:
        cv2.line(vis, (0, y), (w, y), (0, 0, 255), 3)
    for seg in grid.partial_h_lines:
        cv2.line(vis, (seg.x_start, seg.coord), (seg.x_end, seg.coord), (0, 128, 255), 2)
    for seg in grid.v_lines:
        color = (255, 0, 0) if seg.is_full_width else (255, 200, 0)
        thickness = 3 if seg.is_full_width else 2
        cv2.line(vis, (seg.coord, seg.y_start), (seg.coord, seg.y_end), color, thickness)
    return vis

def print_summary(grid: GridStructure) -> None:
    print(f"\n{'='*60}\n GRID DETECTION SUMMARY  ({grid.image_w}x{grid.image_h})\n{'='*60}")