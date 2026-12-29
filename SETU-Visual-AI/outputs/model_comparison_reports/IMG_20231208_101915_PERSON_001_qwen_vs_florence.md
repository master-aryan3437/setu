# SETU Model Comparison — IMG_20231208_101915_PERSON_001.jpg

> **Verification Notice:** AI-generated visual descriptions (Qwen2.5-VL 3B / Florence-2) are assistive observations only and REQUIRE human verification before any investigative use. No identity, ethnicity, religion, or biometric matching is performed.

## Side-by-Side Observations

| Dimension | Qwen2.5-VL 3B | Florence-2 |
|---|---|---|
| Scene | {
  "scene": {
    "environment": "indoor",
    "description": "A person is holding a piece of cake and smiling.",
    "buildings_and_surroundings": [],
    "roads_and_locations": [],
    "vehicles": [],
    "furniture_and_objects": [],
    "evidence_category": "directly_visible | partially_visible | uncertain_interpretation",
    "uncertainty_notes": null
  },
  "people": [
    {
      "person_label": "Person 1",
      "description": "A person wearing a blue uniform with 'ANSEC H.R. SERVICES LTD.' on the chest and shoulder, holding a piece of cake.",
      "apparent_age_range": null,
      "clothing": "",
      "clothing_colours": [],
      "clothing_patterns": [],
      "accessories": ["lanyard", "ID card"],
      "hairstyle": "",
      "posture": "standing",
      "activity": "holding a piece of cake and smiling",
      "evidence_category": "directly_visible | partially_visible | uncertain_interpretation",
      "uncertainty_notes": null
    }
  ],
  "objects": [
    {
      "name": "cake",
      "description": "a piece of cake with white frosting and chocolate shavings.",
      "colour": "white, brown",
      "shape": "round",
      "position": "in the person's hand",
      "relationships": ["held by Person 1"],
      "evidence_category": "directly_visible | partially_visible | uncertain_interpretation",
      "uncertainty_notes": null
    }
  ],
  "visible_text": [
    {
      "text": "ANSEC H.R. SERVICES LTD.",
      "source_type": "badge",
      "evidence_category": "directly_visible | partially_visible | uncertain_interpretation",
      "uncertainty_notes": "partially visible"
    },
    {
      "text": "ANSEC",
      "source_type": "label",
      "evidence_category": "directly_visible | partially_visible | uncertain_interpretation",
      "uncertainty_notes": "partially visible"
    }
  ],
  "spatial_relationships": [
    {
      "subject": "Person 1",
      "relation": "holding a piece of cake",
      "object": "cake",
      "description": "",
      "evidence_category": "directly_visible | partially_visible | uncertain | A man is wearing a blue uniform. He is holding a small cake in his hand. There is a window behind the man. |
| People | None | upper_body_type: uniform; accessory.hat: hat |
| Objects | None | small cake |
| Colours | None | blue |
| Visible Text | None | Visible text: ANSECTogetherDECEMBER12 12 13 14 15 16 17 18 19 20 21 22 23 2425 26 27 28 29 30 31AnSECunder TheAbstractof GrayAnSEC1948H.R. SERVICES LTD.AN… |
| Spatial Relations | None | Not structured |

## Performance & Memory
- **Qwen2.5-VL 3B:** 92.284s | device: `gpu_cpu_hybrid` | VRAM: `1441.4` MB | RAM: `1887.1` MB
- **Florence-2:** 23.149s | device: `cuda:0` | Peak VRAM: `619.9` MB

## Observations Requiring Human Review
- Colour descriptions differ: Qwen=['none'] vs Florence-2=['blue'].
- Visible text/OCR readings require manual verification against the original photograph.
- Qwen2.5-VL flagged 1 uncertain observation(s).