from __future__ import annotations

import random
from typing import Any

RATING_OPTIONS = [
    {"value": 0, "label": "Did not apply to me at all"},
    {"value": 1, "label": "Applied to me to some degree, or some of the time"},
    {"value": 2, "label": "Applied to me to a considerable degree, or a good part of time"},
    {"value": 3, "label": "Applied to me very much, or most of the time"},
]

DASS42_ITEMS: list[dict[str, Any]] = [
    {"id": 1, "subscale": "stress", "text": "I found myself getting upset by quite trivial things"},
    {"id": 2, "subscale": "anxiety", "text": "I was aware of dryness of my mouth"},
    {"id": 3, "subscale": "depression", "text": "I couldn't seem to experience any positive feeling at all"},
    {"id": 4, "subscale": "anxiety", "text": "I experienced breathing difficulty (e.g., excessively rapid breathing, breathlessness in the absence of physical exertion)"},
    {"id": 5, "subscale": "depression", "text": "I just couldn't seem to get going"},
    {"id": 6, "subscale": "stress", "text": "I tended to over-react to situations"},
    {"id": 7, "subscale": "anxiety", "text": "I had a feeling of shakiness (e.g., legs going to give way)"},
    {"id": 8, "subscale": "stress", "text": "I found it difficult to relax"},
    {"id": 9, "subscale": "anxiety", "text": "I found myself in situations that made me so anxious I was most relieved when they ended"},
    {"id": 10, "subscale": "depression", "text": "I felt that I had nothing to look forward to"},
    {"id": 11, "subscale": "stress", "text": "I found myself getting upset rather easily"},
    {"id": 12, "subscale": "stress", "text": "I felt that I was using a lot of nervous energy"},
    {"id": 13, "subscale": "depression", "text": "I felt sad and depressed"},
    {"id": 14, "subscale": "stress", "text": "I found myself getting impatient when I was delayed in any way (e.g., elevators, traffic lights, being kept waiting)"},
    {"id": 15, "subscale": "anxiety", "text": "I had a feeling of faintness"},
    {"id": 16, "subscale": "depression", "text": "I felt that I had lost interest in just about everything"},
    {"id": 17, "subscale": "depression", "text": "I felt I wasn't worth much as a person"},
    {"id": 18, "subscale": "stress", "text": "I felt that I was rather touchy"},
    {"id": 19, "subscale": "anxiety", "text": "I perspired noticeably (e.g., hands sweaty) in the absence of high temperatures or physical exertion"},
    {"id": 20, "subscale": "anxiety", "text": "I felt scared without any good reason"},
    {"id": 21, "subscale": "depression", "text": "I felt that life wasn't worthwhile"},
    {"id": 22, "subscale": "stress", "text": "I found it hard to wind down"},
    {"id": 23, "subscale": "anxiety", "text": "I had difficulty in swallowing"},
    {"id": 24, "subscale": "depression", "text": "I couldn't seem to get any enjoyment out of the things I did"},
    {"id": 25, "subscale": "anxiety", "text": "I was aware of the action of my heart in the absence of physical exertion (e.g., sense of heart rate increase, heart missing a beat)"},
    {"id": 26, "subscale": "depression", "text": "I felt down-hearted and blue"},
    {"id": 27, "subscale": "stress", "text": "I found that I was very irritable"},
    {"id": 28, "subscale": "anxiety", "text": "I felt I was close to panic"},
    {"id": 29, "subscale": "stress", "text": "I found it hard to calm down after something upset me"},
    {"id": 30, "subscale": "anxiety", "text": "I feared that I would be \"thrown\" by some trivial but unfamiliar task"},
    {"id": 31, "subscale": "depression", "text": "I was unable to become enthusiastic about anything"},
    {"id": 32, "subscale": "stress", "text": "I found it difficult to tolerate interruptions to what I was doing"},
    {"id": 33, "subscale": "stress", "text": "I was in a state of nervous tension"},
    {"id": 34, "subscale": "depression", "text": "I felt I was pretty worthless"},
    {"id": 35, "subscale": "stress", "text": "I was intolerant of anything that kept me from getting on with what I was doing"},
    {"id": 36, "subscale": "anxiety", "text": "I felt terrified"},
    {"id": 37, "subscale": "depression", "text": "I could see nothing in the future to be hopeful about"},
    {"id": 38, "subscale": "depression", "text": "I felt that life was meaningless"},
    {"id": 39, "subscale": "stress", "text": "I found myself getting agitated"},
    {"id": 40, "subscale": "anxiety", "text": "I was worried about situations in which I might panic and make a fool of myself"},
    {"id": 41, "subscale": "anxiety", "text": "I experienced trembling (e.g., in the hands)"},
    {"id": 42, "subscale": "depression", "text": "I found it difficult to work up the initiative to do things"},
]

ITEM_MAP: dict[int, dict[str, Any]] = {item["id"]: item for item in DASS42_ITEMS}

DASS42_EXPLANATIONS: dict[int, str] = {
    1: "Did small, everyday things bother or upset you quickly? (लहानसहान गोष्टींवरूनही पटकन राग किंवा वाईट वाटले का?)",
    2: "Did your mouth feel dry even when you were not thirsty? (तहान नसतानाही तोंड कोरडे पडल्यासारखे वाटले का?)",
    3: "Did you feel like you couldn't feel happy or positive at all? (मनात कोणतीही सकारात्मक किंवा आनंदाची भावना उरली नाही असे वाटले का?)",
    4: "Did you feel short of breath or breathe fast even without heavy exercise? (कोणतेही कष्टाचे काम न करता दम लागल्यासारखे किंवा श्वास वेगाने चालल्यासारखे वाटले का?)",
    5: "Was it hard to gather energy or motivation to start your daily work? (रोजची कामे सुरू करण्यासाठी अंगात उत्साह किंवा इच्छाशक्तीच उरली नाही असे वाटले का?)",
    6: "Did you react much more strongly than a situation actually needed? (एखाद्या सामान्य परिस्थितीवर गरजेपेक्षा जास्त तीव्र प्रतिक्रिया दिली का?)",
    7: "Did your legs or body feel shaky or weak? (पाय थरथरत आहेत किंवा अंग गळून गेल्यासारखे वाटले का?)",
    8: "Was it hard for you to relax and feel comfortable? (मनाला आणि शरीराला आराम देणे किंवा शांत बसणे कठीण वाटले का?)",
    9: "Were you in situations that made you so nervous that you felt huge relief when they ended? (एखाद्या प्रसंगी इतकी भीती किंवा दडपण आले का की तो प्रसंग संपल्यावर मोठा श्वास सोडला?)",
    10: "Did you feel there was nothing good or exciting waiting for you ahead? (पुढच्या आयुष्यात काहीच चांगले घडणार नाही असे वाटले का?)",
    11: "Did you get upset, hurt, or irritated very easily? (तुम्हाला खूप लवकर मनस्ताप किंवा चिडचिड झाली का?)",
    12: "Did you feel tense inside, as if you were spending too much nervous energy? (मन सतत अस्वस्थ राहून खूप मानसिक ताण खर्च होतोय असे वाटले का?)",
    13: "Did you feel sad, heavy-hearted, or low? (मन उदास, खिन्न किंवा नाराज वाटले का?)",
    14: "Did you lose patience quickly when stuck in traffic, a lift, or waiting for someone? (ट्रॅफिक, लिफ्ट किंवा कोणाची वाट पाहताना लगेच संयम सुटला का?)",
    15: "Did you feel dizzy or like you might faint? (चक्कर आल्यासारखे किंवा भोवळ येण्यासारखे वाटले का?)",
    16: "Did you lose interest in almost everything around you? (आजूबाजूच्या जवळपास सर्वच गोष्टींमधला रस कमी झाला असे वाटले का?)",
    17: "Did you feel that you don't have much value as a person? (आपली स्वतःची किंमत किंवा महत्त्व कमी आहे असे वाटले का?)",
    18: "Did you feel overly sensitive or easily offended by what others said? (इतरांच्या बोलण्यावरून लगेच राग येणे किंवा मन दुखावले जाणे असे झाले का?)",
    19: "Did your palms or body sweat noticeably even in cool weather without exercise? (उष्णता किंवा व्यायाम नसतानाही हातांना किंवा शरीराला घाम आला का?)",
    20: "Did you feel scared or fearful even when there was no clear reason? (कोणतेही ठोस कारण नसतानाही मनात भीती वाटली का?)",
    21: "Did you feel like life wasn't worth the effort? (आयुष्य जगण्यात काहीच अर्थ नाही असे वाटले का?)",
    22: "Was it hard to calm down and switch off after a busy or stressful day? (दिवसभराच्या कामानंतर किंवा ताणानंतर मन शांत करणे कठीण गेले का?)",
    23: "Did you feel tightness in your throat or difficulty swallowing? (घशात आवळल्यासारखे वाटणे किंवा गिळायला त्रास होणे असे झाले का?)",
    24: "Did things you normally like stop giving you any enjoyment? (नेहमी आवडणाऱ्या गोष्टी करूनही काहीच आनंद मिळाला नाही का?)",
    25: "Could you feel your heart beating fast or pounding even while resting? (शांत बसलेले असतानाही हृदयाचे ठोके वेगाने पडत आहेत असे जाणवले का?)",
    26: "Did you feel low, gloomy, or down-hearted? (मन खूप खचलेले किंवा उदास वाटले का?)",
    27: "Did you feel easily annoyed or irritable with people around you? (आजूबाजूच्या लोकांवर विनाकारण चिडचिड झाली का?)",
    28: "Did you feel like you were about to panic or lose control? (अचानक खूप घाबरल्यासारखे किंवा गोंधळून गेल्यासारखे वाटले का?)",
    29: "Did it take you a long time to calm down after something upset you? (एखाद्या गोष्टीचा राग किंवा त्रास झाल्यावर स्वतःला शांत करायला खूप वेळ लागला का?)",
    30: "Were you worried that even a small, unfamiliar task would confuse or overwhelm you? (एखादे छोटे पण नवीन काम करताना आपण गोंधळून जाऊ अशी भीती वाटली का?)",
    31: "Did you feel unable to get excited or enthusiastic about anything? (कोणत्याच गोष्टीबद्दल उत्साह किंवा उमेद वाटत नव्हती का?)",
    32: "Did you get annoyed when someone or something interrupted what you were doing? (तुम्ही काम करत असताना कोणी अडथळा आणला तर खूप राग आला का?)",
    33: "Did you feel continuously tense, restless, or on edge? (मन आणि शरीर सतत तणावाखाली किंवा अस्वस्थ आहे असे वाटले का?)",
    34: "Did you feel useless or worthless? (आपण काहीच कामाचे नाही असे वाटले का?)",
    35: "Did you feel very impatient with anything that slowed down your work? (तुमच्या कामात अडथळा आणणाऱ्या कोणत्याही गोष्टीचा तुम्हाला तिटकारा वाटला का?)",
    36: "Did you feel deeply terrified or extremely frightened? (खूप जास्त भीती किंवा दहशत वाटल्यासारखे झाले का?)",
    37: "Did you feel there is no hope or positive future ahead? (भविष्यात काहीच चांगले दिसेनासे झाले आहे असे वाटले का?)",
    38: "Did life feel empty or meaningless? (आयुष्य निरर्थक किंवा रिकामे वाटले का?)",
    39: "Did you feel restless, agitated, or unable to sit calmly? (मनात खूप अस्वस्थता आणि घालमेल होत आहे असे वाटले का?)",
    40: "Were you worried about panicking or looking foolish in front of others? (लोकांसमोर आपली फजिती होईल किंवा आपण घाबरून जाऊ अशी काळजी वाटली का?)",
    41: "Did your hands or fingers shake or tremble? (तुमचे हात किंवा बोटे थरथर कापत होते का?)",
    42: "Was it hard to start doing tasks even when you knew you should? (काम करायचे आहे हे माहीत असूनही ते सुरू करायला खूप जड गेले का?)",
}

FORM_A_IDS: list[int] = [
    22, 2, 3, 4, 42, 6, 41, 12, 40, 10, 39, 8, 26, 35, 28, 31, 17, 18, 25, 20, 38
]

FORM_B_IDS: list[int] = [
    1, 7, 5, 9, 13, 11, 15, 14, 19, 16, 27, 29, 21, 32, 23, 24, 34, 33, 30, 37, 36
]

SEVERITY_BANDS: dict[str, list[tuple[int, int, str]]] = {
    "depression": [
        (0, 9, "Normal"),
        (10, 13, "Mild"),
        (14, 20, "Moderate"),
        (21, 27, "Severe"),
        (28, 100, "Extremely Severe"),
    ],
    "anxiety": [
        (0, 7, "Normal"),
        (8, 9, "Mild"),
        (10, 14, "Moderate"),
        (15, 19, "Severe"),
        (20, 100, "Extremely Severe"),
    ],
    "stress": [
        (0, 14, "Normal"),
        (15, 18, "Mild"),
        (19, 25, "Moderate"),
        (26, 33, "Severe"),
        (34, 100, "Extremely Severe"),
    ],
}


def classify_severity(subscale: str, score: int) -> str:
    for low, high, label in SEVERITY_BANDS[subscale]:
        if low <= score <= high:
            return label
    return "Extremely Severe"


def select_dass_questions(
    previous_item_ids: list[int] | None = None,
    visit_number: int = 1,
    seed: int | None = None,
) -> dict[str, Any]:
    """Select 21 balanced DASS-42 items (7 per subscale) avoiding consecutive repeats."""
    prev_set = set(previous_item_ids or [])
    rng = random.Random(seed)

    if not prev_set or visit_number <= 1:
        selected_ids = list(FORM_A_IDS)
        form_variant = "Form A (Standard DASS-21)"
    elif prev_set == set(FORM_A_IDS):
        selected_ids = list(FORM_B_IDS)
        form_variant = "Form B (Complementary DASS-42 Split)"
    elif prev_set == set(FORM_B_IDS) and visit_number == 3:
        selected_ids = []
        for subscale in ("depression", "anxiety", "stress"):
            pool = [item["id"] for item in DASS42_ITEMS if item["subscale"] == subscale]
            rng.shuffle(pool)
            selected_ids.extend(pool[:7])
        rng.shuffle(selected_ids)
        form_variant = "Rotated Stratified DASS-42 (21-Item)"
    else:
        selected_ids = []
        for subscale in ("depression", "anxiety", "stress"):
            pool = [item["id"] for item in DASS42_ITEMS if item["subscale"] == subscale]
            unseen = [i for i in pool if i not in prev_set]
            seen = [i for i in pool if i in prev_set]
            rng.shuffle(unseen)
            rng.shuffle(seen)
            selected_ids.extend((unseen + seen)[:7])
        rng.shuffle(selected_ids)
        form_variant = "Rotated Stratified DASS-42 (21-Item)"

    questions = [
        {**ITEM_MAP[item_id], "help": DASS42_EXPLANATIONS.get(item_id, "")}
        for item_id in selected_ids
    ]
    return {
        "form_variant": form_variant,
        "item_ids": selected_ids,
        "questions": questions,
        "rating_options": RATING_OPTIONS,
        "clinical_note": (
            "Form A matches the standard DASS-21 item set. Subsequent check-ins rotate across the "
            "42-item DASS-42 bank (7 items per subscale, doubled by 2) to minimize item-memory bias "
            "while preserving the standard 0-42 clinical cutoff scale."
        ),
    }


def score_dass_responses(responses: dict[int | str, int]) -> dict[str, Any]:
    """Score submitted DASS answers (21 items or full 42 items) on the 0-42 clinical scale."""
    normalized: dict[int, int] = {}
    for raw_id, raw_val in responses.items():
        item_id = int(raw_id)
        if item_id not in ITEM_MAP:
            raise ValueError(f"Unknown DASS item id: {item_id}")
        val = int(raw_val)
        if val < 0 or val > 3:
            raise ValueError(f"Invalid rating {val} for item {item_id}; expected 0-3")
        normalized[item_id] = val

    counts = {"depression": 0, "anxiety": 0, "stress": 0}
    raw_sums = {"depression": 0, "anxiety": 0, "stress": 0}

    for item_id, val in normalized.items():
        subscale = ITEM_MAP[item_id]["subscale"]
        counts[subscale] += 1
        raw_sums[subscale] += val

    if all(c == 7 for c in counts.values()):
        multiplier = 2
    elif all(c == 14 for c in counts.values()):
        multiplier = 1
    else:
        raise ValueError(
            f"Incomplete DASS submission: expected 7 or 14 items per subscale, got {counts}"
        )

    scores = {k: raw_sums[k] * multiplier for k in raw_sums}
    severity = {k: classify_severity(k, scores[k]) for k in scores}
    overall_severity = max(
        severity.values(),
        key=lambda label: ["Normal", "Mild", "Moderate", "Severe", "Extremely Severe"].index(label),
    )

    return {
        "item_ids": sorted(normalized.keys()),
        "raw_scores": raw_sums,
        "multiplier": multiplier,
        "depression_score": scores["depression"],
        "anxiety_score": scores["anxiety"],
        "stress_score": scores["stress"],
        "severity": severity,
        "overall_dass_severity": overall_severity,
    }
