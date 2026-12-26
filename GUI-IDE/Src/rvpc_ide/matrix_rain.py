"""Authentic 1999 Matrix digital rain renderer (stationary glyph grid, in-place mutation, radial bloom)."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import List, Optional

from PySide6.QtCore import QObject, QPointF, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QRadialGradient

# Rich half-width Katakana + numerals + classic Matrix symbols (weighted toward Katakana)
_GLYPHS = (
    "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ"
    "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜﾝ"
    "0123456789"
    ":.=*+-<>¦"
)


@dataclass
class _RainStream:
    col: int
    y: float
    speed: float
    trail_len: int
    layer: int  # 0 = distant faint, 1 = foreground crisp
    # Stationary per-row glyph grid & shimmer timer
    glyphs: List[str] = field(default_factory=list)
    shimmer: List[int] = field(default_factory=list)


class MatrixRainEngine(QObject):
    """Lightweight animated Matrix rain engine with zero CPU use when disabled."""

    frameUpdated = Signal()

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._enabled = False
        self._streams: List[_RainStream] = []
        self._width = 0
        self._height = 0
        self._grid_rows = 48
        self._cell_w = 14
        self._cell_h = 17
        self._rng = random.Random()

        self._font_fg = QFont("Consolas", 11)
        self._font_fg.setStyleHint(QFont.StyleHint.Monospace)
        self._font_fg_head = QFont("Consolas", 11, QFont.Weight.Bold)
        self._font_fg_head.setStyleHint(QFont.StyleHint.Monospace)
        self._font_bg = QFont("Consolas", 9)
        self._font_bg.setStyleHint(QFont.StyleHint.Monospace)

        self._timer = QTimer(self)
        self._timer.setInterval(33)  # ~30 FPS
        self._timer.timeout.connect(self._tick)

    def is_enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, enabled: bool) -> None:
        if enabled == self._enabled:
            return
        self._enabled = enabled
        if enabled:
            self._timer.start()
            self.frameUpdated.emit()
        else:
            self._timer.stop()
            self.frameUpdated.emit()

    def _new_stream(self, col: int, grid_rows: int, layer: int, random_y: bool = True) -> _RainStream:
        trail_len = self._rng.randint(10, 26) if layer == 1 else self._rng.randint(7, 17)
        speed = self._rng.uniform(0.28, 0.72) if layer == 1 else self._rng.uniform(0.12, 0.30)
        y = (
            self._rng.uniform(-trail_len * 0.5, grid_rows + trail_len * 0.4)
            if random_y
            else self._rng.uniform(-trail_len, -1)
        )
        glyphs = [self._rng.choice(_GLYPHS) for _ in range(grid_rows)]
        shimmer = [0] * grid_rows
        return _RainStream(
            col=col,
            y=y,
            speed=speed,
            trail_len=trail_len,
            layer=layer,
            glyphs=glyphs,
            shimmer=shimmer,
        )

    def _ensure_size(self, width: int, height: int) -> None:
        if width <= 0 or height <= 0:
            return
        if (
            abs(width - self._width) < self._cell_w
            and abs(height - self._height) < self._cell_h
            and self._streams
        ):
            return
        self._width = width
        self._height = height
        self._grid_rows = max(24, height // self._cell_h + 4)
        cols = max(10, width // self._cell_w + 1)
        self._streams = []
        for col in range(cols):
            # Distant background layer for depth
            if self._rng.random() < 0.72:
                self._streams.append(self._new_stream(col, self._grid_rows, layer=0, random_y=True))
            # Foreground crisp phosphor stream
            if self._rng.random() < 0.65:
                self._streams.append(self._new_stream(col, self._grid_rows, layer=1, random_y=True))

    def step_frames(self, count: int = 1) -> None:
        """Advance simulation (stationary glyphs mutate in place as the phosphor wave passes)."""
        max_rows = self._grid_rows
        for _ in range(count):
            for st in self._streams:
                st.y += st.speed
                n_g = len(st.glyphs)
                if n_g == 0:
                    continue

                # Decay shimmer counters
                for idx, val in enumerate(st.shimmer):
                    if val > 0:
                        st.shimmer[idx] = val - 1

                # Authentic subtle in-place character mutations inside/near the trail
                mut_checks = 2 if st.layer == 1 else 1
                for _m in range(mut_checks):
                    if self._rng.random() < 0.35:
                        cell_idx = self._rng.randrange(n_g)
                        st.glyphs[cell_idx] = self._rng.choice(_GLYPHS)
                        st.shimmer[cell_idx] = 6

                if st.y - st.trail_len > max_rows + 2:
                    fresh = self._new_stream(st.col, max_rows, st.layer, random_y=False)
                    st.y = fresh.y
                    st.speed = fresh.speed
                    st.trail_len = fresh.trail_len
                    st.glyphs = fresh.glyphs
                    st.shimmer = fresh.shimmer

    def _tick(self) -> None:
        if not self._enabled:
            return
        self.step_frames(1)
        self.frameUpdated.emit()

    def paint(self, painter: QPainter, rect: QRect, opacity: float = 0.28) -> None:
        if not self._enabled or rect.width() <= 0 or rect.height() <= 0:
            return
        self._ensure_size(rect.width(), rect.height())

        painter.save()
        painter.setClipRect(rect)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        max_y = rect.bottom() + self._cell_h
        bloom_r_fg = self._cell_w * 1.05
        bloom_r_bg = self._cell_w * 0.72

        for layer in (0, 1):
            base_font = self._font_bg if layer == 0 else self._font_fg
            layer_scale = 0.42 if layer == 0 else 1.0
            bloom_r = bloom_r_bg if layer == 0 else bloom_r_fg

            for st in self._streams:
                if st.layer != layer:
                    continue
                x = rect.left() + st.col * self._cell_w
                if x > rect.right() + self._cell_w:
                    continue
                head_row = int(st.y)
                n_glyphs = len(st.glyphs)
                if n_glyphs == 0:
                    continue

                for k in range(st.trail_len):
                    row = head_row - k
                    y = rect.top() + row * self._cell_h
                    if y < rect.top() - self._cell_h or y > max_y:
                        continue

                    # Stationary per-row indexing -> distinct characters down the entire column
                    g_idx = row % n_glyphs
                    ch = st.glyphs[g_idx]
                    shimmer_boost = 0.25 if st.shimmer[g_idx] > 0 else 0.0

                    # Exponential phosphor decay down the trail
                    fade = math.exp(-k * 3.1 / max(1.0, float(st.trail_len)))
                    intensity = min(1.0, fade + shimmer_boost * fade)
                    alpha = int(max(0, min(255, 255 * opacity * layer_scale * intensity)))
                    if alpha < 4:
                        continue

                    if k == 0:
                        # Soft feathered radial optical bloom (NO boxy rectangle!)
                        cx = x + self._cell_w * 0.42
                        cy = y - self._cell_h * 0.30
                        glow_alpha = int(min(255, alpha * (0.48 if layer == 1 else 0.28)))
                        grad = QRadialGradient(QPointF(cx, cy), bloom_r)
                        grad.setColorAt(0.0, QColor(120, 255, 175, glow_alpha))
                        grad.setColorAt(0.42, QColor(0, 225, 90, int(glow_alpha * 0.40)))
                        grad.setColorAt(1.0, QColor(0, 160, 55, 0))
                        painter.setPen(Qt.PenStyle.NoPen)
                        painter.setBrush(grad)
                        painter.drawEllipse(QPointF(cx, cy), bloom_r, bloom_r)

                        painter.setBrush(Qt.BrushStyle.NoBrush)
                        painter.setFont(self._font_fg_head if layer == 1 else base_font)
                        # Faint green text halo behind white-mint head glyph
                        if layer == 1:
                            painter.setPen(QColor(0, 255, 110, int(alpha * 0.42)))
                            painter.drawText(x + 1, y, ch)
                            painter.drawText(x - 1, y, ch)
                        painter.setPen(QColor(232, 255, 240, min(255, int(alpha * 1.15))))
                        painter.drawText(x, y, ch)
                    elif k == 1:
                        painter.setFont(base_font)
                        painter.setPen(QColor(115, 255, 165, alpha))
                        painter.drawText(x, y, ch)
                    elif k < 4:
                        painter.setFont(base_font)
                        painter.setPen(QColor(0, 242, 98, alpha))
                        painter.drawText(x, y, ch)
                    else:
                        painter.setFont(base_font)
                        if st.shimmer[g_idx] > 0 and layer == 1:
                            painter.setPen(QColor(150, 255, 190, min(255, int(alpha * 1.25))))
                        else:
                            g = int(70 + 165 * intensity)
                            b = int(18 + 52 * intensity)
                            painter.setPen(QColor(0, g, b, alpha))
                        painter.drawText(x, y, ch)

        painter.restore()
