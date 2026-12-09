"""Sample products: the fictional Qassim food distributor from the Midrar (472MIS) project.

Stock levels, reorder min/max, average demand and demand trend are the 472MIS seed data.
Lead time and unit price are those of the main supplier of each category in that data.
Incoming orders start at 0 (as in the seed).
"""

from __future__ import annotations

from decision.model import ProductInput

# code, Arabic name, category, cost, stock, min, max, demand per day, trend (fraction over 28 days)
_SEED: tuple[tuple[str, str, str, float, float, float, float, float, float], ...] = (
    ("QFD-001", "تمر سكري 3 كجم", "تمور", 42.00, 240, 80, 400, 9, 0.0),
    ("QFD-002", "تمر خلاص 1 كجم", "تمور", 18.00, 310, 100, 500, 14, 0.1),
    ("QFD-003", "تمر عجوة 1 كجم", "تمور", 55.00, 45, 60, 250, 6, 0.2),
    ("QFD-004", "تمر مجدول 1 كجم", "تمور", 48.00, 150, 50, 250, 5, 0.0),
    ("QFD-005", "معجون تمر 900 جم", "تمور", 9.50, 420, 120, 600, 16, -0.1),
    ("QFD-006", "لبن طازج 1 لتر", "ألبان", 3.20, 85, 200, 800, 55, 0.3),
    ("QFD-007", "حليب كامل الدسم 2 لتر", "ألبان", 7.80, 520, 250, 1000, 45, 0.0),
    ("QFD-008", "زبادي 1 كجم", "ألبان", 6.50, 360, 150, 600, 22, 0.0),
    ("QFD-009", "جبنة عكاوي 400 جم", "ألبان", 13.00, 140, 60, 300, 7, 0.1),
    ("QFD-010", "قشطة 200 مل", "ألبان", 3.40, 410, 120, 500, 15, 0.0),
    ("QFD-011", "أرز بسمتي 10 كجم", "أرز وحبوب", 52.00, 180, 70, 350, 8, 0.0),
    ("QFD-012", "أرز بسمتي سيلا 5 كجم", "أرز وحبوب", 31.00, 75, 70, 300, 3, -0.5),
    ("QFD-013", "أرز كالروز 5 كجم", "أرز وحبوب", 22.00, 160, 60, 300, 6, 0.0),
    ("QFD-014", "برغل 1 كجم", "أرز وحبوب", 5.00, 230, 80, 400, 9, 0.1),
    ("QFD-015", "عدس أحمر 1 كجم", "أرز وحبوب", 6.20, 260, 90, 400, 10, 0.0),
    ("QFD-016", "مياه معدنية 330 مل (40 حبة)", "مشروبات", 11.00, 600, 200, 1000, 35, 0.2),
    ("QFD-017", "عصير برتقال 1 لتر", "مشروبات", 6.00, 140, 150, 600, 30, 0.6),
    ("QFD-018", "نكتار مانجو 1 لتر", "مشروبات", 5.50, 300, 120, 500, 14, 0.2),
    ("QFD-019", "شراب توت 710 مل", "مشروبات", 8.00, 380, 150, 700, 12, 0.0),
    ("QFD-020", "مياه غازية 500 مل (24 حبة)", "مشروبات", 18.00, 95, 50, 200, 5, 0.1),
    ("QFD-021", "قهوة عربية 500 جم", "قهوة وبهارات", 28.00, 210, 60, 300, 8, 0.0),
    ("QFD-022", "هيل أخضر 250 جم", "قهوة وبهارات", 32.00, 18, 40, 160, 4, 0.0),
    ("QFD-023", "زعفران 1 جم", "قهوة وبهارات", 9.00, 300, 100, 500, 6, -0.1),
    ("QFD-024", "شاي أسود 100 كيس", "قهوة وبهارات", 10.00, 270, 80, 400, 9, 0.0),
    ("QFD-025", "بهارات كبسة 200 جم", "قهوة وبهارات", 7.00, 190, 70, 350, 7, 0.0),
    ("QFD-026", "زيت دوار الشمس 1.5 لتر", "زيوت ومعلبات", 12.50, 66, 60, 300, 1.5, -0.4),
    ("QFD-027", "سمن 800 جم", "زيوت ومعلبات", 24.00, 150, 50, 250, 5, 0.0),
    ("QFD-028", "معجون طماطم 135 جم (8 حبات)", "زيوت ومعلبات", 7.50, 330, 100, 500, 12, 0.0),
    ("QFD-029", "حمص معلب 400 جم", "زيوت ومعلبات", 2.40, 540, 200, 900, 20, 0.0),
    ("QFD-030", "طحينة 450 جم", "زيوت ومعلبات", 11.00, 120, 40, 200, 4, 0.0),
)

# category -> (supplier ref, supplier number, lead time days, price factor), from the 472MIS seed
_MAIN_SUPPLIER: dict[str, tuple[str, int, float, float]] = {
    "تمور": ("SUP-01", 1, 2, 1.00),
    "ألبان": ("SUP-02", 2, 1, 1.03),
    "مشروبات": ("SUP-02", 2, 1, 1.03),
    "أرز وحبوب": ("SUP-03", 3, 5, 0.96),
    "قهوة وبهارات": ("SUP-03", 3, 5, 0.96),
    "زيوت ومعلبات": ("SUP-03", 3, 5, 0.96),
}


def _price(code: str, cost: float, supplier_no: int, factor: float) -> float:
    """Same formula as the 472MIS seed: supplier factor plus a fixed -2%..+2% spread."""
    product_no = int(code.split("-")[1])
    spread = ((product_no * 7 + supplier_no * 3) % 5 - 2) / 100
    return round(cost * (factor + spread), 2)


def sample_products() -> dict[str, ProductInput]:
    """Code -> product input for every sample product."""
    out: dict[str, ProductInput] = {}
    for code, name, cat, cost, stock, lo, hi, demand, trend in _SEED:
        _, sup_no, lead, factor = _MAIN_SUPPLIER[cat]
        out[code] = ProductInput(name=name, on_hand=stock, incoming=0, reorder_min=lo, reorder_max=hi,
                                 daily_demand=demand, trend_pct=round(trend * 100, 1),
                                 lead_time_days=lead, unit_price=_price(code, cost, sup_no, factor))
    return out


def category_of(code: str) -> str:
    return next(row[2] for row in _SEED if row[0] == code)


def supplier_of(code: str) -> str:
    return _MAIN_SUPPLIER[category_of(code)][0]
