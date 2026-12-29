"""Field-isolated Stage 3.1 attribute parser for multi-task Florence-2 outputs.

Unlike naive sentence-level matching, this parser extracts strictly scoped
atomic phrases per field so:
- Hair descriptions NEVER leak into clothing fields.
- Clothing descriptions NEVER leak into hair fields.
- Missing accessories are explicitly `value: null, visibility: "not_visible"`.
- Confidence scores remain `null` (never fabricated).
- Only observable attributes grounded in actual model output are recorded.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from .attribute_schema import make_attr, validate_attribute_report

COLOUR_TERMS: tuple[str, ...] = (
    "light blue",
    "dark blue",
    "navy blue",
    "light green",
    "dark green",
    "off-white",
    "off white",
    "white",
    "black",
    "blue",
    "navy",
    "red",
    "maroon",
    "crimson",
    "green",
    "olive",
    "yellow",
    "orange",
    "saffron",
    "pink",
    "purple",
    "violet",
    "brown",
    "tan",
    "beige",
    "cream",
    "grey",
    "gray",
    "silver",
    "gold",
    "golden",
    "khaki",
    "teal",
    "cyan",
)

UPPER_GARMENTS: tuple[str, ...] = (
    "button-up shirt",
    "button down shirt",
    "dress shirt",
    "collared shirt",
    "polo shirt",
    "security uniform",
    "police uniform",
    "school uniform",
    "uniform",
    "overalls",
    "jumpsuit",
    "workwear",
    "t-shirt",
    "tee shirt",
    "tshirt",
    "shirt",
    "kurti",
    "kurta",
    "tunic",
    "blouse",
    "jacket",
    "raincoat",
    "coat",
    "blazer",
    "vest",
    "waistcoat",
    "apron",
    "sweater",
    "sweatshirt",
    "hoodie",
    "cardigan",
    "jersey",
    "suit",
    "saree",
    "sari",
    "top",
)

LOWER_GARMENTS: tuple[str, ...] = (
    "jeans",
    "trousers",
    "pants",
    "slacks",
    "shorts",
    "skirt",
    "leggings",
    "salwar",
    "pyjama",
    "pajama",
    "dhoti",
    "lungi",
    "chinos",
)

FOOTWEAR_TERMS: tuple[str, ...] = (
    "sneakers",
    "shoes",
    "boots",
    "sandals",
    "slippers",
    "flip-flops",
    "footwear",
    "heels",
    "loafers",
)

STYLE_TERMS: tuple[str, ...] = (
    "button-up",
    "button-down",
    "collared",
    "polo",
    "crew-neck",
    "v-neck",
    "round-neck",
    "zip-up",
    "hooded",
    "casual",
    "formal",
    "denim",
    "oversized",
    "fitted",
)

SLEEVE_PATTERNS: tuple[str, ...] = (
    r"\bshort[\s-]?sleeves?\b",
    r"\bshort[\s-]?sleeved\b",
    r"\blong[\s-]?sleeves?\b",
    r"\blong[\s-]?sleeved\b",
    r"\bfull[\s-]?sleeves?\b",
    r"\bhalf[\s-]?sleeves?\b",
    r"\bthree[\s-]?quarter[\s-]?sleeves?\b",
    r"\bsleeveless\b",
    r"\brolled[\s-]?up sleeves?\b",
)

PATTERN_TERMS: tuple[str, ...] = (
    "polka dot",
    "polka-dot",
    "floral print",
    "floral",
    "checkered",
    "checked",
    "plaid",
    "striped",
    "stripes",
    "dotted",
    "designs",
    "design",
    "patterned",
    "pattern",
    "printed",
    "print",
    "graphic",
    "embroidered",
    "camouflage",
    "camo",
    "plain",
    "solid",
)

DETAIL_TERMS: tuple[str, ...] = (
    "logo",
    "lettering",
    "text",
    "buttons",
    "button",
    "pocket",
    "pockets",
    "zipper",
    "collar",
    "embroidery",
    "patch",
    "belt",
)

HAIR_LENGTH_TERMS: tuple[str, ...] = (
    "shoulder-length",
    "shoulder length",
    "short",
    "long",
    "medium-length",
    "medium",
    "cropped",
    "buzzed",
)

HAIR_STYLE_TERMS: tuple[str, ...] = (
    "curly",
    "wavy",
    "straight",
    "spiky",
    "combed",
    "parted",
    "slicked back",
    "braided",
    "braid",
    "ponytail",
    "bun",
    "dreadlocks",
    "bald",
    "balding",
    "trimmed",
    "neat",
    "messy",
)

HAIR_COLOUR_EXTRA: tuple[str, ...] = ("dark colored", "dark", "black", "brown", "grey", "gray", "white", "blonde", "red", "auburn")

FACIAL_HAIR_PATTERNS: tuple[str, ...] = (
    r"\b(?:[a-z]+\s+)?(?:mustache|moustache)\b",
    r"\b(?:[a-z]+\s+)?beard(?:ed)?\b",
    r"\bstubble\b",
    r"\bgoatee\b",
    r"\bclean[\s-]?shaven\b",
)

ACCESSORY_GROUPS: dict[str, tuple[str, ...]] = {
    "glasses": ("eyeglasses", "sunglasses", "spectacles", "glasses"),
    "watch": ("wristwatch", "smartwatch", "watch"),
    "backpack": ("backpack strap", "backpack straps", "backpack", "rucksack", "knapsack", "school bag"),
    "bag": ("shoulder bag", "sling bag", "handbag", "messenger bag", "tote bag", "satchel", "purse", "bag"),
    "hat": ("baseball cap", "helmet", "turban", "beanie", "cap", "hat"),
    "jewellery": ("earrings", "earring", "necklace", "chain", "bracelet", "bangle", "ring", "jewelry", "jewellery", "pendant"),
    "other": ("scarf", "necktie", "tie", "lanyard", "id card", "badge", "headphones", "earphones", "mask", "belt", "strap", "straps"),
}

POSE_TERMS: tuple[str, ...] = (
    "standing",
    "sitting",
    "seated",
    "walking",
    "running",
    "leaning",
    "crouching",
    "kneeling",
    "bending",
    "lying",
)

ORIENTATION_PATTERNS: tuple[str, ...] = (
    r"\bfacing (?:the )?(?:camera|viewer|front|forward|left|right|away)\b",
    r"\blooking (?:at|toward|towards) (?:the )?(?:camera|viewer|left|right|away|side)\b",
    r"\bside profile\b",
    r"\bfrom behind\b",
    r"\bback (?:view|turned)\b",
    r"\bfront view\b",
)

# Defensive exclusion guards ensuring zero cross-field contamination.
HAIR_GUARD_RE = re.compile(r"\b(hair|hairstyle|ponytail|braid|curly|wavy|bald|mustache|moustache|beard|stubble|goatee)\b", re.I)
CLOTHING_GUARD_RE = re.compile(r"\b(shirt|t-shirt|kurta|trousers|pants|jeans|shorts|skirt|jacket|coat|sweater|hoodie|vest|blouse|saree|shoes|boots|sandals|sleeve)\b", re.I)


def _uniq(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        clean = " ".join(item.split()).strip(" ,.;:")
        key = clean.lower()
        if clean and key not in seen:
            seen.add(key)
            out.append(clean)
    return out


def _split_clauses(text: str) -> list[str]:
    """Split text into fine clauses so unrelated attributes don't bleed together."""
    cleaned = " ".join((text or "").split()).strip()
    if not cleaned:
        return []
    parts = re.split(r"[.!?;,]+|\b(?:and|while|but)\b", cleaned)
    return [p.strip() for p in parts if p.strip()]


def _find_exact_terms(text_lower: str, terms: tuple[str, ...]) -> list[str]:
    found: list[str] = []
    for term in sorted(terms, key=len, reverse=True):
        if re.search(r"\b" + re.escape(term) + r"\b", text_lower):
            if not any(term in prev for prev in found):
                found.append(term)
    return _uniq(found)


def _is_negated(clause_lower: str, term: str) -> bool:
    idx = clause_lower.find(term)
    if idx < 0:
        return False
    prefix = clause_lower[max(0, idx - 22) : idx]
    return bool(re.search(r"\b(no|not|without|lacks?|missing)\s+(?:a\s+|an\s+|any\s+)?$", prefix))


def _sanitize_clothing_phrase(phrase: str | None) -> str | None:
    if not phrase or HAIR_GUARD_RE.search(phrase):
        return None
    return phrase


def _sanitize_hair_phrase(phrase: str | None) -> str | None:
    if not phrase or CLOTHING_GUARD_RE.search(phrase):
        return None
    return phrase


def _extract_garment_clause_colours(clauses: list[str], garment_terms: tuple[str, ...]) -> list[str]:
    """Extract colours appearing in the exact clause describing a garment."""
    colours: list[str] = []
    for cl in clauses:
        cl_l = cl.lower()
        if any(re.search(r"\b" + re.escape(g) + r"\b", cl_l) for g in garment_terms):
            # Ignore eye/hair/background colour words from separate sub-phrases
            if HAIR_GUARD_RE.search(cl_l) or "eye" in cl_l or "rug" in cl_l or "wall" in cl_l:
                continue
            colours.extend(_find_exact_terms(cl_l, COLOUR_TERMS))
    return _uniq(colours)


def _extract_hair_atomic(clauses: list[str]) -> tuple[str | None, str | None, str | None]:
    """Extract colour, hairstyle, and length strictly from hair-only clauses."""
    hair_colour: list[str] = []
    hair_style: list[str] = []
    hair_length: list[str] = []

    for cl in clauses:
        cl_l = cl.lower()
        if not re.search(r"\b(hair|hairstyle|ponytail|braid|bald|balding)\b", cl_l):
            continue
        # Isolate only the segment touching 'hair' / hair-style nouns (never clothing!)
        if CLOTHING_GUARD_RE.search(cl_l):
            m = re.search(
                r"\b((?:[a-z-]+\s+){0,4}(?:hair|ponytail|braid|bald(?:ing)?))\b",
                cl_l,
            )
            seg = m.group(1) if m else ""
        else:
            seg = cl_l
        if not seg or CLOTHING_GUARD_RE.search(seg):
            continue

        # Colours: match only against hair-specific adjectives immediately referencing hair
        for c in sorted(HAIR_COLOUR_EXTRA, key=len, reverse=True):
            if re.search(r"\b" + re.escape(c) + r"\b", seg):
                # Avoid overlapping "dark" when "dark colored" already matched
                if not any(c in prev for prev in hair_colour):
                    hair_colour.append(c)
        hair_style.extend(_find_exact_terms(seg, HAIR_STYLE_TERMS))
        hair_length.extend(_find_exact_terms(seg, HAIR_LENGTH_TERMS))

    return (
        _sanitize_hair_phrase(", ".join(_uniq(hair_colour)) or None),
        _sanitize_hair_phrase(", ".join(_uniq(hair_style)) or None),
        _sanitize_hair_phrase(", ".join(_uniq(hair_length)) or None),
    )


def _extract_facial_hair(clauses: list[str]) -> str | None:
    hits: list[str] = []
    stop_adjs = {"a", "an", "the", "his", "her", "and", "with", "has", "have", "thin", "thick", "small", "short"}
    for cl in clauses:
        cl_l = cl.lower()
        if not re.search(r"\b(mustache|moustache|beard|bearded|stubble|goatee|clean[\s-]?shaven)\b", cl_l):
            continue
        for pat in FACIAL_HAIR_PATTERNS:
            for m in re.finditer(pat, cl_l):
                phrase = m.group(0).strip()
                if CLOTHING_GUARD_RE.search(phrase):
                    continue
                if _is_negated(cl_l, phrase):
                    continue
                # Keep noun + legitimate descriptor (drop leading articles like "a mustache" -> "mustache")
                words = phrase.split()
                while len(words) > 1 and words[0] in {"a", "an", "the", "his", "her", "has", "have", "and", "with"}:
                    words.pop(0)
                if words and words[0] in stop_adjs and len(words) > 1 and words[0] == "and":
                    words.pop(0)
                hits.append(" ".join(words))
    return ", ".join(_uniq(hits)) or None


def assess_crop_quality(
    crop_path: str | Path,
    upper_present: bool,
    lower_present: bool,
    footwear_present: bool,
) -> dict[str, Any]:
    """Compute objective pixel-based blur, brightness, and visibility summary."""
    limitations: list[str] = []
    blur_label = "unknown"
    lighting_label = "unknown"
    dims = None

    path = Path(crop_path)
    if path.is_file():
        raw = np.fromfile(str(path), dtype=np.uint8)
        bgr = cv2.imdecode(raw, cv2.IMREAD_COLOR)
        if bgr is not None and bgr.size > 0:
            h, w = bgr.shape[:2]
            dims = {"width": int(w), "height": int(h)}
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            mean_lum = float(np.mean(gray))

            if lap_var < 60.0:
                blur_label = f"blurry (sharpness score {lap_var:.1f})"
                limitations.append("Image blur may reduce fine pattern, logo, or accessory visibility.")
            elif lap_var < 140.0:
                blur_label = f"slightly soft (sharpness score {lap_var:.1f})"
            else:
                blur_label = f"clear (sharpness score {lap_var:.1f})"

            if mean_lum < 65.0:
                lighting_label = f"low light / dark (mean brightness {mean_lum:.1f}/255)"
                limitations.append("Low lighting may affect colour accuracy.")
            elif mean_lum > 205.0:
                lighting_label = f"bright / overexposed (mean brightness {mean_lum:.1f}/255)"
                limitations.append("High brightness may wash out light colours.")
            else:
                lighting_label = f"adequate (mean brightness {mean_lum:.1f}/255)"

            if min(h, w) < 120:
                limitations.append(f"Low crop resolution ({w}x{h} px) limits small-detail extraction.")

    if upper_present and lower_present and footwear_present:
        visibility_label = "full_body (upper, lower clothing, and footwear described)"
    elif upper_present and lower_present:
        visibility_label = "mostly_visible (upper and lower clothing described; footwear not described)"
        limitations.append("Footwear not visible or not described.")
    elif upper_present and not lower_present:
        visibility_label = "partial (upper body visible; lower body and footwear not visible/described)"
        limitations.append("Lower-body clothing and footwear are not clearly visible or not described.")
    else:
        visibility_label = "partial or unclear"
        limitations.append("Limited clothing details were described by the model.")

    return {
        "visibility": visibility_label,
        "blur": blur_label,
        "lighting": lighting_label,
        "crop_dimensions": dims,
        "limitations": _uniq(limitations),
    }


def _visibility_for(value: str | None, supported_by_multiple: bool = False, soft_image: bool = False) -> str:
    if not value:
        return "not_visible"
    if soft_image and not supported_by_multiple:
        return "partially_visible"
    return "clearly_visible"


def process_florence_output(
    image_id: str,
    person_id: str,
    source_crop_path: str | Path,
    checkpoint: str,
    detailed_caption: str,
    short_caption: str = "",
    dense_region_labels: list[str] | None = None,
    od_labels: list[str] | None = None,
    ovd_labels: list[str] | None = None,
    ocr_text: str = "",
    device: str | None = None,
    peak_vram_mb: float | None = None,
    tasks_executed: list[str] | None = None,
    raw_output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Process multi-task Florence-2 outputs into strictly separated attributes."""
    general_desc = " ".join((detailed_caption or "").split()).strip()
    short_desc = " ".join((short_caption or "").split()).strip()

    # Combine all textual evidence cleanly for attribute extraction (keeping general_description pure!)
    all_sources: list[str] = [general_desc]
    if short_desc:
        all_sources.append(short_desc)
    if dense_region_labels:
        all_sources.extend(str(x) for x in dense_region_labels if str(x).strip())

    clauses: list[str] = []
    for src in all_sources:
        clauses.extend(_split_clauses(src))

    # Add object-level labels separately (defensively ignore echoed multi-prompt strings!)
    extra_object_labels = _uniq(
        [str(x).strip().lower() for x in (od_labels or []) if str(x).strip() and " . " not in str(x)]
        + [str(x).strip().lower() for x in (ovd_labels or []) if str(x).strip() and " . " not in str(x)]
    )

    # --- 1. CLOTHING (strictly isolated from hair!) ---
    upper_hits: list[str] = []
    lower_hits: list[str] = []
    footwear_hits: list[str] = []
    sleeve_hits: list[str] = []
    style_hits: list[str] = []
    pattern_hits: list[str] = []
    detail_hits: list[str] = []

    for cl in clauses:
        cl_l = cl.lower()
        upper_hits.extend(_find_exact_terms(cl_l, UPPER_GARMENTS))
        lower_hits.extend(_find_exact_terms(cl_l, LOWER_GARMENTS))
        footwear_hits.extend(_find_exact_terms(cl_l, FOOTWEAR_TERMS))
        for pat in SLEEVE_PATTERNS:
            for m in re.finditer(pat, cl_l):
                sleeve_hits.append(m.group(0))
        if any(g in cl_l for g in UPPER_GARMENTS + LOWER_GARMENTS):
            style_hits.extend(_find_exact_terms(cl_l, STYLE_TERMS))
            # Avoid picking background words like "red rug"
            if "rug" not in cl_l and "wall" not in cl_l and "window" not in cl_l:
                pattern_hits.extend(_find_exact_terms(cl_l, PATTERN_TERMS))
                detail_hits.extend(_find_exact_terms(cl_l, DETAIL_TERMS))

    for lbl in extra_object_labels:
        upper_hits.extend(_find_exact_terms(lbl, UPPER_GARMENTS))
        lower_hits.extend(_find_exact_terms(lbl, LOWER_GARMENTS))
        footwear_hits.extend(_find_exact_terms(lbl, FOOTWEAR_TERMS))

    # Colours strictly scoped to garment clauses (upper prioritised for primary/secondary)
    garment_colours = _extract_garment_clause_colours(clauses, UPPER_GARMENTS)
    if not garment_colours:
        garment_colours = _extract_garment_clause_colours(clauses, LOWER_GARMENTS)
    primary_colour = garment_colours[0] if len(garment_colours) >= 1 else None
    secondary_colour = garment_colours[1] if len(garment_colours) >= 2 else None

    upper_type_val = _sanitize_clothing_phrase(", ".join(_uniq(upper_hits)) or None)
    lower_type_val = _sanitize_clothing_phrase(", ".join(_uniq(lower_hits)) or None)
    footwear_val = _sanitize_clothing_phrase(", ".join(_uniq(footwear_hits)) or None)
    sleeve_val = _sanitize_clothing_phrase(", ".join(_uniq(sleeve_hits)) or None)
    style_val = _sanitize_clothing_phrase(", ".join(_uniq(style_hits)) or None)
    pattern_val = _sanitize_clothing_phrase(", ".join(_uniq(pattern_hits)) or None)
    detail_val = _sanitize_clothing_phrase(", ".join(_uniq(detail_hits)) or None)

    # --- 2. HAIR (strictly isolated from clothing!) ---
    hair_colour_val, hair_style_val, hair_length_val = _extract_hair_atomic(clauses)

    # --- 3. ACCESSORIES (each checked individually across clauses + OD/OVD labels!) ---
    acc_values: dict[str, str | None] = {}
    acc_support: dict[str, bool] = {}
    for acc_key, acc_terms in ACCESSORY_GROUPS.items():
        found_text: list[str] = []
        found_obj: list[str] = []
        for cl in clauses:
            cl_l = cl.lower()
            for term in _find_exact_terms(cl_l, acc_terms):
                if not _is_negated(cl_l, term):
                    found_text.append(term)
        for lbl in extra_object_labels:
            found_obj.extend(_find_exact_terms(lbl, acc_terms))
        combined = _uniq(found_text + found_obj)
        # Avoid falsely counting "strap" under "other" when already captured as "backpack strap"
        if acc_key == "other" and acc_values.get("backpack"):
            combined = [x for x in combined if x not in {"strap", "straps"}]
        acc_values[acc_key] = ", ".join(combined) or None
        acc_support[acc_key] = bool(found_text and found_obj)

    # --- 4. POSTURE & CARRIED OBJECTS ---
    pose_hits: list[str] = []
    orientation_hits: list[str] = []
    for cl in clauses:
        cl_l = cl.lower()
        pose_hits.extend(_find_exact_terms(cl_l, POSE_TERMS))
        for pat in ORIENTATION_PATTERNS:
            for m in re.finditer(pat, cl_l):
                orientation_hits.append(m.group(0))

    # Also extract held/carried objects from "holding <obj>" / "carrying <obj>" phrases!
    held_hits: list[str] = []
    for cl in clauses:
        cl_l = cl.lower()
        for m in re.finditer(
            r"\b(?:holding|carrying)\s+(?:a\s+|an\s+|the\s+|his\s+|her\s+)?([a-z0-9][a-z0-9\s-]{1,28}?)(?=\s+(?:in|on|with|near|at|by|under|over)\b|$)",
            cl_l,
        ):
            obj = m.group(1).strip()
            if obj and obj not in {"it", "him", "her", "them", "hand", "hands"}:
                held_hits.append(obj)

    held_unique = _uniq(held_hits)
    # Collapse redundant shorter substrings (e.g., keep "small cake" over "cake")
    held_dedup = [
        item for item in held_unique
        if not any(item.lower() != other.lower() and item.lower() in other.lower() for other in held_unique)
    ]

    carried_items = _uniq(
        [
            val
            for k in ("backpack", "bag")
            for val in ([acc_values[k]] if acc_values.get(k) else [])
        ]
        + held_dedup
    )
    pose_val = ", ".join(_uniq(pose_hits)) or None
    orientation_val = ", ".join(_uniq(orientation_hits)) or None
    carried_val = ", ".join(carried_items) or None

    # --- 5. OTHER OBSERVABLE FEATURES (including readable OCR text / badges!) ---
    facial_hair_val = _extract_facial_hair(clauses)
    distinguishing: list[str] = []
    other_appearance: list[str] = []
    for cl in clauses:
        cl_l = cl.lower()
        if re.search(r"\b(scar|tattoo|birthmark|mole|limp|bandage|cast)\b", cl_l):
            distinguishing.append(cl)
        elif re.search(r"\b(brown eyes|blue eyes|green eyes|dark eyes|black eyes)\b", cl_l):
            for m in re.finditer(r"\b(?:brown|blue|green|dark|black|hazel)\s+eyes\b", cl_l):
                other_appearance.append(m.group(0))

    # Surface readable OCR text cleanly (e.g. uniform badges, cap lettering)
    clean_ocr = " ".join((ocr_text or "").replace("\n", " ").split()).strip()
    if clean_ocr:
        # Keep readable snippet capped so long background posters don't flood the card
        ocr_snippet = clean_ocr[:140] + ("…" if len(clean_ocr) > 140 else "")
        distinguishing.append(f"Visible text: {ocr_snippet}")
        if not detail_hits and any("uniform" in h or "shirt" in h for h in upper_hits):
            detail_hits.append(f"Readable text: {ocr_snippet}")

    # Recompute detail_val now that OCR text may have contributed
    detail_val = _sanitize_clothing_phrase(", ".join(_uniq(detail_hits)) or None)

    distinguishing_val = "; ".join(_uniq(distinguishing)) or None
    other_app_val = ", ".join(_uniq(other_appearance)) or None

    # --- 6. IMAGE QUALITY & UNCERTAINTY ---
    image_quality = assess_crop_quality(
        crop_path=source_crop_path,
        upper_present=bool(upper_type_val),
        lower_present=bool(lower_type_val),
        footwear_present=bool(footwear_val),
    )
    is_soft = "soft" in str(image_quality["blur"]) or "blurry" in str(image_quality["blur"])

    # Determine whether clothing colours appear in multiple sources (consistency boost)
    upper_multi = bool(upper_type_val and (short_desc and any(g in short_desc.lower() for g in UPPER_GARMENTS) or any(g in extra_object_labels for g in UPPER_GARMENTS)))

    clothing = {
        "upper_body_type": make_attr(upper_type_val, _visibility_for(upper_type_val, upper_multi, is_soft)),
        "style": make_attr(style_val, _visibility_for(style_val, False, is_soft)),
        "primary_colour": make_attr(primary_colour, _visibility_for(primary_colour, upper_multi, is_soft)),
        "secondary_colour": make_attr(secondary_colour, _visibility_for(secondary_colour, False, is_soft)),
        "patterns_and_designs": make_attr(pattern_val, _visibility_for(pattern_val, False, is_soft)),
        "sleeve_characteristics": make_attr(sleeve_val, _visibility_for(sleeve_val, False, is_soft)),
        "lower_body_type": make_attr(lower_type_val, _visibility_for(lower_type_val, False, is_soft)),
        "footwear": make_attr(footwear_val, _visibility_for(footwear_val, False, is_soft)),
        "distinctive_details": make_attr(detail_val, _visibility_for(detail_val, False, is_soft)),
    }

    hair = {
        "colour": make_attr(hair_colour_val, _visibility_for(hair_colour_val, False, is_soft)),
        "hairstyle": make_attr(hair_style_val, _visibility_for(hair_style_val, False, is_soft)),
        "approximate_length": make_attr(hair_length_val, _visibility_for(hair_length_val, False, is_soft)),
    }

    accessories = {
        k: make_attr(
            acc_values[k],
            "clearly_visible" if acc_support[k] else ("partially_visible" if acc_values[k] else "not_visible"),
        )
        for k in ACCESSORY_GROUPS
    }

    posture = {
        "pose": make_attr(pose_val, _visibility_for(pose_val, False, is_soft)),
        "body_orientation": make_attr(orientation_val, _visibility_for(orientation_val, False, is_soft)),
        "objects_being_carried": make_attr(carried_val, "partially_visible" if carried_val else "not_visible"),
    }

    other_features = {
        "facial_hair": make_attr(facial_hair_val, _visibility_for(facial_hair_val, False, is_soft)),
        "distinguishing_details": make_attr(distinguishing_val, _visibility_for(distinguishing_val, False, is_soft)),
        "other_appearance_details": make_attr(other_app_val, _visibility_for(other_app_val, False, is_soft)),
    }

    uncertain: list[str] = []
    for sec_name, sec_dict in (
        ("clothing", clothing),
        ("hair", hair),
        ("accessories", accessories),
        ("posture", posture),
        ("other_observable_features", other_features),
    ):
        for attr_name, entry in sec_dict.items():
            if entry["value"] is None or entry["visibility"] in {"not_visible", "unclear"}:
                uncertain.append(f"{sec_name}.{attr_name}")

    report: dict[str, Any] = {
        "image_id": str(image_id),
        "person_id": str(person_id),
        "source_crop": str(Path(source_crop_path).expanduser().resolve()),
        "model": {
            "name": "Florence-2",
            "checkpoint": str(checkpoint),
        },
        "general_description": general_desc or None,
        "clothing": clothing,
        "hair": hair,
        "accessories": accessories,
        "posture": posture,
        "other_observable_features": other_features,
        "image_quality": image_quality,
        "uncertain_or_unobservable_attributes": uncertain,
        "analysis_status": "completed" if general_desc else "completed_empty_caption",
    }

    if short_desc:
        report["short_caption"] = short_desc
    if tasks_executed:
        report["tasks_executed"] = list(tasks_executed)
    if device is not None:
        report["device"] = str(device)
    if peak_vram_mb is not None:
        report["peak_vram_mb"] = round(float(peak_vram_mb), 1)
    if raw_output_path is not None:
        report["raw_output_path"] = str(Path(raw_output_path).expanduser().resolve())

    return validate_attribute_report(report)
