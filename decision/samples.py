"""Sample applications: fictional applicants for trying the model (not real people).

They are chosen so that every rule of the decision table fires at least once.
"""

from __future__ import annotations

from decision.model import Applicant

# id, name, salary, obligations, amount, term, score, default, service months, retired
_SAMPLES: tuple[tuple[str, str, float, float, float, int, int, bool, int, bool], ...] = (
    ("APP-001", "خالد (موظف حكومي)", 15_000, 1_500, 100_000, 60, 720, False, 48, False),
    ("APP-002", "سارة (مهندسة)", 22_000, 2_000, 200_000, 60, 760, False, 70, False),
    ("APP-003", "فهد (موظف قطاع خاص)", 9_000, 1_200, 120_000, 60, 680, False, 30, False),
    ("APP-004", "نورة (طبيبة)", 18_000, 2_500, 250_000, 60, 790, False, 40, False),
    ("APP-005", "عبدالله (موظف جديد)", 12_000, 0, 60_000, 48, 650, False, 6, False),
    ("APP-006", "ريم (موظفة جديدة)", 7_000, 1_500, 80_000, 60, 640, False, 8, False),
    ("APP-007", "ماجد (درجة ائتمانية منخفضة)", 20_000, 1_000, 100_000, 60, 540, False, 90, False),
    ("APP-008", "هند (لديها تعثر قائم)", 16_000, 800, 70_000, 60, 710, True, 55, False),
    ("APP-009", "سليمان (متقاعد)", 10_000, 500, 80_000, 60, 700, False, 0, True),
    ("APP-010", "منيرة (متقاعدة)", 8_000, 600, 90_000, 60, 730, False, 0, True),
    ("APP-011", "تركي (التزامات مرتفعة)", 6_000, 1_950, 50_000, 60, 610, False, 24, False),
    ("APP-012", "لمى (مديرة، خدمة قصيرة)", 30_000, 3_000, 300_000, 60, 800, False, 5, False),
)


def sample_applicants() -> dict[str, Applicant]:
    """Id -> application for every sample applicant."""
    return {row[0]: Applicant(*row[1:]) for row in _SAMPLES}
