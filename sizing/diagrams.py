"""
Inline SVG diagrams for the measurement guide.

The diagrams are intentionally simple, but the measurement path itself
is accurate and easy to read at small sizes. The body art stays neutral
and lightweight so the tape path remains the visual focus.
"""

# Author: Bongo Seakhoa
# Email: Bongokosa@gmail.com

from __future__ import annotations

ACCENT = "#b8467a"
ACCENT_DARK = "#8f365f"
ACCENT_SOFT = "#f8e7ef"
SURFACE = "#fbfaf8"
FIGURE_FILL = "#f3ede6"
FIGURE_STROKE = "#47413c"
GUIDE_STROKE = "#8d8378"

SVG_DEFS = f"""
  <defs>
    <marker id="arrow" markerWidth="8" markerHeight="8" refX="4" refY="4"
            orient="auto-start-reverse" markerUnits="strokeWidth">
      <path d="M0 0 L8 4 L0 8 Z" fill="{ACCENT}"/>
    </marker>
    <filter id="soft-shadow" x="-20%" y="-20%" width="140%" height="140%">
      <feDropShadow dx="0" dy="1.2" stdDeviation="1.2" flood-color="#000000" flood-opacity="0.12"/>
    </filter>
  </defs>
"""


def _svg(contents: str, w: int = 160, h: int = 220) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
        f'width="100%" height="100%" preserveAspectRatio="xMidYMid meet" '
        f'role="img" aria-hidden="true">{SVG_DEFS}{contents}</svg>'
    )


def _pill_width(text: str) -> int:
    return max(46, len(text) * 6 + 18)


def _callout(
    text: str,
    x: float,
    y: float,
    target_x: float,
    target_y: float,
    anchor: str = "start",
    max_x: float = 160,
) -> str:
    width = _pill_width(text)
    if anchor == "middle":
        left = x - (width / 2)
    elif anchor == "end":
        left = x - width
    else:
        left = x
    left = max(4, min(left, max_x - width - 4))
    top = y
    leader_x = min(max(target_x, left + 10), left + width - 10)
    return f"""
      <rect x="{left:.1f}" y="{top:.1f}" width="{width}" height="20" rx="10"
            fill="{SURFACE}" stroke="{ACCENT}" stroke-width="1.2" filter="url(#soft-shadow)"/>
      <text x="{left + (width / 2):.1f}" y="{top + 13:.1f}" text-anchor="middle"
            font-size="10.5" font-family="-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif"
            font-weight="700" letter-spacing="0.3" fill="{ACCENT_DARK}">{text}</text>
      <path d="M{leader_x:.1f} {top + 20:.1f} L{target_x:.1f} {target_y:.1f}"
            fill="none" stroke="{ACCENT_DARK}" stroke-width="1.4" stroke-linecap="round"/>
    """


def _dots(*points: tuple[float, float]) -> str:
    return "".join(
        f'<circle cx="{x}" cy="{y}" r="3.1" fill="{ACCENT}" stroke="{SURFACE}" stroke-width="1.2"/>'
        for x, y in points
    )


def _measure_path(d: str, arrows: bool = True) -> str:
    arrow_attr = ' marker-start="url(#arrow)" marker-end="url(#arrow)"' if arrows else ""
    return (
        f'<path d="{d}" fill="none" stroke="{ACCENT}" stroke-width="3.1" '
        f'stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="7 5"{arrow_attr}/>'
    )


def _circumference(cx: float, cy: float, rx: float, ry: float) -> str:
    return f"""
      <ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"
               fill="{ACCENT_SOFT}" fill-opacity="0.95"
               stroke="{ACCENT}" stroke-width="2.6" stroke-dasharray="7 5"/>
      {_dots((cx - rx, cy), (cx + rx, cy))}
    """


def _body_front() -> str:
    return f"""
      <circle cx="80" cy="24" r="13.5" fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M72 38 L72 46 L88 46 L88 38" fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.5"/>
      <path d="M55 51
               C49 57 47 68 48 83
               L54 118
               C56 131 56 143 56 152
               L104 152
               C104 143 104 131 106 118
               L112 83
               C113 68 111 57 105 51
               C98 48 90 47 80 47
               C70 47 62 48 55 51 Z"
            fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M48 58 C40 74 37 92 38 118 C39 132 42 146 46 157"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M58 60 C52 77 50 94 50 118 C50 131 52 144 55 155"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M112 58 C120 74 123 92 122 118 C121 132 118 146 114 157"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M102 60 C108 77 110 94 110 118 C110 131 108 144 105 155"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M60 152 C58 176 59 194 60 208 L74 208 C76 184 78 167 78 152 Z"
            fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M82 152 C82 167 84 184 86 208 L100 208 C101 194 102 176 100 152 Z"
            fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M64 66 C69 62 74 60 80 60 C86 60 91 62 96 66"
            fill="none" stroke="{GUIDE_STROKE}" stroke-width="1.1" stroke-linecap="round"/>
    """


def _body_back() -> str:
    return f"""
      <circle cx="80" cy="24" r="13.5" fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M72 38 L72 46 L88 46 L88 38" fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.5"/>
      <path d="M57 51
               C50 56 48 68 49 83
               L56 118
               C58 131 57 143 57 152
               L103 152
               C103 143 102 131 104 118
               L111 83
               C112 68 110 56 103 51
               C96 49 89 48 80 48
               C71 48 64 49 57 51 Z"
            fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M49 58 C40 74 37 92 38 118 C39 132 42 146 46 157"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M59 60 C53 77 51 94 51 118 C51 131 53 144 56 155"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M111 58 C120 74 123 92 122 118 C121 132 118 146 114 157"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M101 60 C107 77 109 94 109 118 C109 131 107 144 104 155"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M60 152 C58 176 59 194 60 208 L74 208 C76 184 78 167 78 152 Z"
            fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M82 152 C82 167 84 184 86 208 L100 208 C101 194 102 176 100 152 Z"
            fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M80 46 L80 151" fill="none" stroke="{GUIDE_STROKE}" stroke-width="1.1" stroke-dasharray="3 4"/>
    """


def _body_bent_arm() -> str:
    return f"""
      <circle cx="80" cy="24" r="13.5" fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M72 38 L72 46 L88 46 L88 38" fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.5"/>
      <path d="M55 51
               C49 57 47 68 48 83
               L54 118
               C56 131 56 143 56 152
               L104 152
               C104 143 104 131 106 118
               L112 83
               C113 68 111 57 105 51
               C98 48 90 47 80 47
               C70 47 62 48 55 51 Z"
            fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M48 58 C40 74 37 92 38 118 C39 132 42 146 46 157"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M58 60 C52 77 50 94 50 118 C50 131 52 144 55 155"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M112 58 C121 69 124 82 121 95 C118 107 112 116 106 124 C111 133 117 144 120 155"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M102 60 C109 71 111 83 109 95 C107 107 102 116 96 123 C101 132 106 142 110 153"
            fill="none" stroke="{FIGURE_STROKE}" stroke-width="1.7" stroke-linecap="round"/>
      <path d="M60 152 C58 176 59 194 60 208 L74 208 C76 184 78 167 78 152 Z"
            fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M82 152 C82 167 84 184 86 208 L100 208 C101 194 102 176 100 152 Z"
            fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
    """


def _foot_base() -> str:
    return f"""
      <path d="M89 12
               C87 7 80 6 75 10
               C71 13 68 15 64 14
               C60 10 54 10 50 14
               C47 17 44 20 40 19
               C35 18 30 21 28 26
               C25 31 22 35 20 41
               C16 52 16 65 17 81
               C18 98 23 113 31 124
               C39 135 51 140 66 140
               C82 140 95 134 105 123
               C115 111 120 95 122 78
               C123 61 121 44 116 30
               C112 20 104 13 96 13
               C94 13 92 14 89 12 Z"
            fill="{FIGURE_FILL}" stroke="{FIGURE_STROKE}" stroke-width="1.7"/>
      <path d="M74 12 C73 16 71 19 67 22" fill="none" stroke="{GUIDE_STROKE}" stroke-width="1" stroke-linecap="round"/>
      <path d="M61 15 C60 19 57 22 53 25" fill="none" stroke="{GUIDE_STROKE}" stroke-width="1" stroke-linecap="round"/>
      <path d="M47 18 C46 22 43 25 40 29" fill="none" stroke="{GUIDE_STROKE}" stroke-width="1" stroke-linecap="round"/>
      <path d="M91 13 C94 16 97 20 99 24" fill="none" stroke="{GUIDE_STROKE}" stroke-width="1" stroke-linecap="round"/>
    """


def _bust() -> str:
    return _svg(
        _body_front()
        + _circumference(80, 75, 35, 6)
        + _callout("FULL BUST", 108, 18, 113, 70)
    )


def _underbust() -> str:
    return _svg(
        _body_front()
        + _circumference(80, 88, 33, 5)
        + _callout("UNDERBUST", 103, 28, 112, 84)
    )


def _waist() -> str:
    return _svg(
        _body_front()
        + _circumference(80, 111, 28, 4.6)
        + _callout("WAIST", 116, 68, 108, 108)
    )


def _hip() -> str:
    return _svg(
        _body_front()
        + _circumference(80, 138, 35, 6)
        + _callout("FULLEST HIP", 102, 158, 111, 138)
    )


def _low_waist() -> str:
    # Iliac-crest line, sits below the natural waist (~111) and above
    # the fullest hip (~138). We draw a faint reference ring at the
    # natural waist so the user can see the offset clearly.
    return _svg(
        _body_front()
        + f'<ellipse cx="80" cy="111" rx="28" ry="4.6" fill="none" '
          f'stroke="{GUIDE_STROKE}" stroke-width="1.2" stroke-dasharray="3 4"/>'
        + _circumference(80, 124, 31, 5)
        + _callout("TOP OF HIP BONES", 100, 152, 110, 124)
    )


def _shoulder() -> str:
    return _svg(
        _body_back()
        + _measure_path("M48 56 L112 56")
        + _dots((48, 56), (112, 56))
        + _callout("SHOULDER TIP TO TIP", 80, 12, 80, 56, anchor="middle")
    )


def _arm_length() -> str:
    return _svg(
        _body_bent_arm()
        + _measure_path("M111 58 C118 71 120 84 117 96 C114 108 108 117 102 125 C107 133 112 143 116 154")
        + _dots((111, 58), (116, 154))
        + _callout("SHOULDER TO WRIST", 18, 150, 100, 126)
    )


def _neck() -> str:
    return _svg(
        _body_front()
        + _circumference(80, 45, 12, 3.3)
        + _callout("BASE OF NECK", 96, 10, 92, 44)
    )


def _inseam() -> str:
    return _svg(
        _body_front()
        + _measure_path("M79 150 L79 208")
        + _dots((79, 150), (79, 208))
        + _callout("CROTCH TO ANKLE", 92, 170, 82, 178)
    )


def _outseam() -> str:
    return _svg(
        _body_front()
        + _measure_path("M105 110 L100 208")
        + _dots((105, 110), (100, 208))
        + _callout("WAIST TO ANKLE", 18, 154, 102, 154)
    )


def _thigh() -> str:
    return _svg(
        _body_front()
        + _circumference(69, 162, 13, 4.2)
        + _callout("FULLEST THIGH", 86, 176, 82, 163)
    )


def _height() -> str:
    return _svg(
        _body_front()
        + f'<line x1="18" y1="10" x2="18" y2="210" stroke="{ACCENT}" stroke-width="2.8" '
          'stroke-linecap="round" marker-start="url(#arrow)" marker-end="url(#arrow)"/>'
        + f'<line x1="8" y1="210" x2="112" y2="210" stroke="{GUIDE_STROKE}" stroke-width="1.2"/>'
        + _callout("NO SHOES", 26, 101, 18, 110)
        + _dots((18, 10), (18, 210))
    )


def _weight() -> str:
    return _svg(
        _body_front()
        + f"""
          <rect x="24" y="188" width="34" height="20" rx="5" fill="{ACCENT_SOFT}"
                stroke="{ACCENT_DARK}" stroke-width="1.5"/>
          <path d="M31 198 A10 10 0 0 1 51 198" fill="none" stroke="{ACCENT_DARK}" stroke-width="1.2"/>
          <line x1="41" y1="198" x2="47" y2="193" stroke="{ACCENT_DARK}" stroke-width="1.4" stroke-linecap="round"/>
        """
        + _callout("USE A SCALE", 66, 188, 58, 198)
    )


def _foot_length() -> str:
    return _svg(
        _foot_base()
        + f'<path d="M94 12 L146 12" fill="none" stroke="{GUIDE_STROKE}" stroke-width="1.2" stroke-dasharray="4 4"/>'
        + f'<path d="M66 140 L146 140" fill="none" stroke="{GUIDE_STROKE}" stroke-width="1.2" stroke-dasharray="4 4"/>'
        + _measure_path("M146 12 L146 140")
        + _dots((146, 12), (146, 140))
        + _callout("HEEL TO LONGEST TOE", 90, 118, 146, 78, anchor="middle", max_x=180),
        w=180,
        h=150,
    )


def _foot_width() -> str:
    return _svg(
        _foot_base()
        + f'<path d="M27 48 C38 42 51 39 67 39 C84 39 98 42 111 48" '
          f'fill="{ACCENT_SOFT}" fill-opacity="0.95" stroke="none"/>'
        + _measure_path("M24 48 L112 48")
        + _dots((24, 48), (112, 48))
        + _callout("WIDEST PART OF BALL", 90, 116, 68, 48, anchor="middle", max_x=180),
        w=180,
        h=150,
    )


DIAGRAMS = {
    "bust": _bust(),
    "underbust": _underbust(),
    "waist": _waist(),
    "low_waist": _low_waist(),
    "hip": _hip(),
    "shoulder": _shoulder(),
    "arm_length": _arm_length(),
    "neck": _neck(),
    "inseam": _inseam(),
    "outseam": _outseam(),
    "thigh": _thigh(),
    "height": _height(),
    "weight": _weight(),
    "foot_length": _foot_length(),
    "foot_width": _foot_width(),
}
