"""Palm rules, taken directly from the client's own palmistry documents.

PROVENANCE
----------
Every rule below cites the file it came from under `Resource Documents/Plam Reading/`:
  [FT]  Fingers in general and Thumb (1).docx   - finger & thumb proportions, spread, lean, flanges
  [JF]  Jupiter finger.docx                     - index finger, leadership, ethics, authority
  [HL]  Heart line.docx                         - termination zones, curvature, emotional depth
  [EL]  Earth line.docx                         - life line reach, vitality, roots, expansion
  [NP]  Nature through palm.docx                - composite temperament, hand types, intellect
  [ML]  Mercury line.docx                       - pinky finger, commerce, eloquence, nervous system
  [HP]  Health palmistry.docx                   - health indicators, skin vitality, constitution
  [RS]  Palmistry_Notes_Astro_Rahul_Sharma.docx - Vedic study guide, Mounts, major/secondary lines
"""

from __future__ import annotations

from typing import Any

from app.data.palm_rules_extra import SEED as EXTRA_RULES
from app.models.palm_reading import PalmFeature, Requirement

GEOMETRY = [Requirement.GEOMETRY.value]
HEART = [Requirement.GEOMETRY.value, Requirement.HEART_LINE.value]
HEAD = [Requirement.GEOMETRY.value, Requirement.HEAD_LINE.value]
LIFE = [Requirement.GEOMETRY.value, Requirement.LIFE_LINE.value]
FATE = [Requirement.GEOMETRY.value, Requirement.FATE_LINE.value]
HEART_HEAD = [Requirement.GEOMETRY.value, Requirement.HEART_LINE.value, Requirement.HEAD_LINE.value]

PALM_RULES_SEED: list[dict[str, Any]] = [
    # ======================================================================
    # 1. Hand type - Elemental constitution [FT], [NP], [RS]
    # ======================================================================
    {
        "feature": PalmFeature.HAND_TYPE.value, "option": "earth", "label": "Earth Hand (Practical & Grounded)",
        "conditions": [{"metric": "hand_type", "equals": "Earth"}], "requires": GEOMETRY,
        "area": "Temperament", "source": "Fingers in general and Thumb; Nature through palm",
        "priority": 10,
        "meaning": (
            "A square palm with shorter fingers. The client's material reads this hand as practical, "
            "reliable, and grounded: sociable, assertive, honest, with a strong work ethic and an affinity "
            "for what can be tested and built in the physical world. Moves methodically and resists impulsive trends."
        ),
    },
    {
        "feature": PalmFeature.HAND_TYPE.value, "option": "air", "label": "Air Hand (Intellectual & Communicative)",
        "conditions": [{"metric": "hand_type", "equals": "Air"}], "requires": GEOMETRY,
        "area": "Temperament", "source": "Nature through palm; Palmistry Notes Astro Rahul Sharma",
        "priority": 10,
        "meaning": (
            "A square palm with longer fingers. Read as the thinking hand: swift with concepts and language, "
            "analytical, diplomatic, and drawn to reasoning, research, and explaining. Possesses natural curiosity "
            "and thrives in stimulating intellectual environments."
        ),
    },
    {
        "feature": PalmFeature.HAND_TYPE.value, "option": "fire", "label": "Fire Hand (Dynamic & Passionate)",
        "conditions": [{"metric": "hand_type", "equals": "Fire"}], "requires": GEOMETRY,
        "area": "Temperament", "source": "Nature through palm; Palmistry Notes Astro Rahul Sharma",
        "priority": 10,
        "meaning": (
            "An elongated palm with shorter fingers. The client's notes link this hand to charisma, restlessness, "
            "and drive: natural ambition, strong willpower, decisive instincts, and quick action. Energy arrives "
            "in intense creative bursts that motivate others."
        ),
    },
    {
        "feature": PalmFeature.HAND_TYPE.value, "option": "water", "label": "Water Hand (Intuitive & Receptive)",
        "conditions": [{"metric": "hand_type", "equals": "Water"}], "requires": GEOMETRY,
        "area": "Temperament", "source": "Nature through palm; Palmistry Notes Astro Rahul Sharma",
        "priority": 10,
        "meaning": (
            "An elongated palm with long, slender fingers. Read as the intuitive hand: receptive, emotionally "
            "sensitive, diplomatic, and perceptive to subtleties that go unsaid. Gifted in creative, healing, "
            "counseling, and artistic vocations."
        ),
    },

    # ======================================================================
    # 2. Palm Shape - Foundation & Proportions [FT], [RS]
    # ======================================================================
    {
        "feature": PalmFeature.PALM_SHAPE.value, "option": "square_palm",
        "label": "Square Palm Foundation",
        "conditions": [{"metric": "is_square_palm", "min": 0.5}], "requires": GEOMETRY,
        "area": "Disposition", "source": "Fingers in general and Thumb", "priority": 6,
        "meaning": (
            "The palm width is nearly equal to its length, establishing a square foundation. Palmistry notes read "
            "this as strong domestic stability, practical common sense, perseverance, and a preference for order."
        ),
    },
    {
        "feature": PalmFeature.PALM_SHAPE.value, "option": "elongated_palm",
        "label": "Elongated Palm Foundation",
        "conditions": [{"metric": "is_square_palm", "max": 0.5}], "requires": GEOMETRY,
        "area": "Disposition", "source": "Fingers in general and Thumb", "priority": 6,
        "meaning": (
            "The palm is visibly longer than wide. This elongated framework signifies rich imagination, philosophical "
            "sensitivity, high emotional resonance, and an instinctive approach to solving problems."
        ),
    },
    {
        "feature": PalmFeature.PALM_SHAPE.value, "option": "balanced_palm",
        "label": "Harmonious Palm Proportion", "requires": GEOMETRY, "is_default": True,
        "area": "Disposition", "source": "Fingers in general and Thumb",
        "meaning": (
            "Palm proportions sit in harmonious equilibrium between square and rectangular dimensions, uniting practical "
            "industry with intuitive adaptability."
        ),
    },

    # ======================================================================
    # 3. Finger Length - Mental Processing Pace [FT]
    # ======================================================================
    {
        "feature": PalmFeature.FINGER_LENGTH.value, "option": "long_fingers",
        "label": "Long Fingers (Investigative & Thorough)",
        "conditions": [{"metric": "finger_palm_ratio", "min": 0.98}], "requires": GEOMETRY,
        "area": "Thinking", "source": "Fingers in general and Thumb", "priority": 7,
        "meaning": (
            "Fingers exceeding palm proportions denote an investigative, analytical turn of mind. The client's notes "
            "state such a person examines information thoroughly before accepting it, values precision, and avoids hasty conclusions."
        ),
    },
    {
        "feature": PalmFeature.FINGER_LENGTH.value, "option": "short_fingers",
        "label": "Short Fingers (Quick & Decisive)",
        "conditions": [{"metric": "finger_palm_ratio", "max": 0.90}], "requires": GEOMETRY,
        "area": "Thinking", "source": "Fingers in general and Thumb", "priority": 7,
        "meaning": (
            "Fingers shorter than palm proportions signify rapid mental processing and executive action. Quick to grasp the "
            "big picture, prompt to act, and prefers practical momentum over protracted deliberations."
        ),
    },
    {
        "feature": PalmFeature.FINGER_LENGTH.value, "option": "balanced_finger_length",
        "label": "Balanced Finger Proportion", "requires": GEOMETRY, "is_default": True,
        "area": "Thinking", "source": "Fingers in general and Thumb",
        "meaning": (
            "Finger length sits in balanced proportion with palm length, representing an ideal blend of thoughtful analysis "
            "and timely executive execution."
        ),
    },

    # ======================================================================
    # 4. Finger Dynamics - Temperament & Stance [FT]
    # ======================================================================
    {
        "feature": PalmFeature.FINGER_DYNAMICS.value, "option": "spread_fingers",
        "label": "Spread Fingers (Bold & Uninhibited)",
        "conditions": [{"metric": "finger_spread", "min": 14.0}], "requires": GEOMETRY,
        "area": "Disposition", "source": "Fingers in general and Thumb", "priority": 8,
        "meaning": (
            "Fingers naturally held well apart denote independence, bold candor, and openness. The client's notes observe "
            "that such individuals are afraid of nothing, speak their truth freely, and approach life without artificial defenses."
        ),
    },
    {
        "feature": PalmFeature.FINGER_DYNAMICS.value, "option": "closed_fingers",
        "label": "Held Close (Cautious & Discerning)",
        "conditions": [{"metric": "finger_spread", "max": 7.0}], "requires": GEOMETRY,
        "area": "Disposition", "source": "Fingers in general and Thumb", "priority": 8,
        "meaning": (
            "Fingers held close together reflect prudence, modesty, and emotional reserve (sankoch). The native guards their "
            "inner feelings carefully, exercises natural thrift, and deliberates before committing."
        ),
    },
    {
        "feature": PalmFeature.FINGER_DYNAMICS.value, "option": "lean_to_thumb",
        "label": "Fingers Leaning Towards Thumb (Collaborative)",
        "conditions": [{"metric": "finger_lean_to_thumb", "min": 0.08}], "requires": GEOMETRY,
        "area": "Relationships", "source": "Fingers in general and Thumb", "priority": 6,
        "meaning": (
            "Fingers inclining towards the thumb indicate devotion to family, cooperative loyalty, and a collaborative mindset. "
            "The client's notes link this to supportive partners, counselors, and those who thrive in strong alliances."
        ),
    },
    {
        "feature": PalmFeature.FINGER_DYNAMICS.value, "option": "lean_from_thumb",
        "label": "Fingers Leaning Away (Independent & Autonomous)",
        "conditions": [{"metric": "finger_lean_to_thumb", "max": -0.08}], "requires": GEOMETRY,
        "area": "Relationships", "source": "Fingers in general and Thumb", "priority": 6,
        "meaning": (
            "Fingers leaning towards the outer palm signify self-reliance, individuality, and a reflective detachment from "
            "societal pressures. They find contentment in their own space and self-guided pursuits."
        ),
    },
    {
        "feature": PalmFeature.FINGER_DYNAMICS.value, "option": "thick_fingers",
        "label": "Substantial Fingers (Field-Work & Execution)",
        "conditions": [{"metric": "finger_thickness", "min": 0.28}], "requires": GEOMETRY,
        "area": "Work", "source": "Fingers in general and Thumb", "priority": 5,
        "meaning": (
            "Sturdy, well-built fingers denote an earthy, practical disposition suited for tangible accomplishment, real-world "
            "construction, commerce, and managing physical resources."
        ),
    },
    {
        "feature": PalmFeature.FINGER_DYNAMICS.value, "option": "slender_fingers",
        "label": "Slender Fingers (Intellectual & Refined)",
        "conditions": [{"metric": "finger_thickness", "max": 0.22}], "requires": GEOMETRY,
        "area": "Work", "source": "Fingers in general and Thumb", "priority": 5,
        "meaning": (
            "Slender, graceful fingers signify affinity for conceptual, aesthetic, or advisory work. Deeply intuitive and "
            "more energized by ideas, strategy, and aesthetics than by raw physical labor."
        ),
    },
    {
        "feature": PalmFeature.FINGER_DYNAMICS.value, "option": "balanced_dynamics",
        "label": "Harmonious Finger Dynamics", "requires": GEOMETRY, "is_default": True,
        "area": "Disposition", "source": "Fingers in general and Thumb",
        "meaning": (
            "Finger posture is well-balanced, exhibiting healthy social warmth, moderate caution, and versatile communication."
        ),
    },

    # ======================================================================
    # 5. Thumb - Willpower, Logic & Direction [FT]
    # ======================================================================
    {
        "feature": PalmFeature.THUMB.value, "option": "long_thumb",
        "label": "Prominent Thumb (Leader's Will)",
        "conditions": [{"metric": "thumb_length_ratio", "min": 1.12}], "requires": GEOMETRY,
        "area": "Will", "source": "Fingers in general and Thumb", "priority": 9,
        "meaning": (
            "The client's notes treat the thumb as the primary engine of destiny. A long thumb is the leader's thumb: "
            "fearless, commanding, highly self-motivated, and capable of carving a path through any obstacle."
        ),
    },
    {
        "feature": PalmFeature.THUMB.value, "option": "short_thumb",
        "label": "Compact Thumb (Adaptive & Cooperative)",
        "conditions": [{"metric": "thumb_length_ratio", "max": 0.98}], "requires": GEOMETRY,
        "area": "Will", "source": "Fingers in general and Thumb", "priority": 9,
        "meaning": (
            "A shorter thumb denotes an adaptable, cooperative disposition that works well within established systems, "
            "valuing teamwork, empathy, and harmony over solitary confrontation."
        ),
    },
    {
        "feature": PalmFeature.THUMB.value, "option": "will_over_logic",
        "label": "Upper Flange Dominant (Decisive Resolve)",
        "conditions": [{"metric": "thumb_flange_ratio", "min": 1.20}], "requires": GEOMETRY,
        "area": "Will", "source": "Fingers in general and Thumb", "priority": 7,
        "meaning": (
            "Upper flange represents will and lower flange represents logic. A dominant upper flange gives resolute determination: "
            "instinctive conviction acts promptly, turning vision into concrete action without getting paralyzed by overthinking."
        ),
    },
    {
        "feature": PalmFeature.THUMB.value, "option": "logic_over_will",
        "label": "Lower Flange Dominant (Analytical Reason)",
        "conditions": [{"metric": "thumb_flange_ratio", "max": 0.95}], "requires": GEOMETRY,
        "area": "Will", "source": "Fingers in general and Thumb", "priority": 7,
        "meaning": (
            "A dominant lower flange puts analytical scrutiny ahead of hasty impulse. The native carefully assesses causes, "
            "weighs contingencies, and seeks solid rationale before committing energy."
        ),
    },
    {
        "feature": PalmFeature.THUMB.value, "option": "wide_thumb_gap",
        "label": "Wide Opening Angle (Generous & Outspoken)",
        "conditions": [{"metric": "thumb_index_angle", "min": 45.0}], "requires": GEOMETRY,
        "area": "Disposition", "source": "Fingers in general and Thumb", "priority": 6,
        "meaning": (
            "A wide opening between thumb and index finger reflects generosity of spirit, philanthropic inclinations, and "
            "candid, outspoken sincerity."
        ),
    },
    {
        "feature": PalmFeature.THUMB.value, "option": "narrow_thumb_gap",
        "label": "Narrow Opening Angle (Discreet & Prudent)",
        "conditions": [{"metric": "thumb_index_angle", "max": 32.0}], "requires": GEOMETRY,
        "area": "Disposition", "source": "Fingers in general and Thumb", "priority": 6,
        "meaning": (
            "A narrower opening angle reflects self-containment, confidentiality, careful resource management, and emotional discretion."
        ),
    },
    {
        "feature": PalmFeature.THUMB.value, "option": "medium_thumb",
        "label": "Balanced Executive Thumb", "requires": GEOMETRY, "is_default": True,
        "area": "Will", "source": "Fingers in general and Thumb",
        "meaning": (
            "Thumb length and flanges sit in harmonious balance, providing reliable executive capability, steady willpower, "
            "and sound practical judgment."
        ),
    },

    # ======================================================================
    # 6. Jupiter Finger - Authority, Ethics & Ambition [JF]
    # ======================================================================
    {
        "feature": PalmFeature.JUPITER_FINGER.value, "option": "long_jupiter",
        "label": "Long Jupiter Finger (Command & High Ethics)",
        "conditions": [{"metric": "index_ring_ratio", "min": 1.0}], "requires": GEOMETRY,
        "area": "Authority", "source": "Jupiter finger", "priority": 9,
        "meaning": (
            "Index finger exceeding the ring finger signifies natural authority, dignified self-respect, and strict adherence "
            "to ethical principles. Exercises leadership without compromising personal values. The Jupiter finger also governs "
            "immigration and long journeys, so a strong one supports plans to study or work abroad."
        ),
    },
    {
        "feature": PalmFeature.JUPITER_FINGER.value, "option": "short_jupiter",
        "label": "Sun Finger Dominant (Charismatic Risk-Taker)",
        "conditions": [{"metric": "index_ring_ratio", "max": 0.96}], "requires": GEOMETRY,
        "area": "Authority", "source": "Jupiter finger", "priority": 9,
        "meaning": (
            "Ring finger longer than the index finger shows high commercial drive, charisma, competitive spirit, and an appetite "
            "for creative and financial risks. Thrives in high-stakes ventures."
        ),
    },
    {
        "feature": PalmFeature.JUPITER_FINGER.value, "option": "jupiter_bends_thumb",
        "label": "Jupiter Leaning to Thumb (Pioneering Drive)",
        "conditions": [{"metric": "jupiter_bend", "min": 10.0}], "requires": GEOMETRY,
        "area": "Authority", "source": "Jupiter finger", "priority": 7,
        "meaning": (
            "An index finger inclining towards the thumb indicates an innate urge to lead, initiate, and take direct control "
            "over one's destiny. Naturally commands respect and inspires followers."
        ),
    },
    {
        "feature": PalmFeature.JUPITER_FINGER.value, "option": "balanced_jupiter",
        "label": "Harmonious Jupiter Finger (Diplomatic Authority)", "requires": GEOMETRY,
        "is_default": True, "area": "Authority", "source": "Jupiter finger",
        "meaning": (
            "The index and ring fingers match evenly, reflecting a balanced personality: empathetic, accommodating, exercising "
            "quiet authority without arrogance, and earning broad social goodwill."
        ),
    },

    # ======================================================================
    # 7. Mercury Finger - Eloquence & Commerce [ML], [RS]
    # ======================================================================
    {
        "feature": PalmFeature.MERCURY_FINGER.value, "option": "long_mercury",
        "label": "Prominent Mercury Finger (Business Acumen & Eloquence)",
        "conditions": [{"metric": "mercury_reach_ratio", "min": 0.86}], "requires": GEOMETRY,
        "area": "Work", "source": "Mercury line; Palmistry Notes Astro Rahul Sharma", "priority": 8,
        "meaning": (
            "A well-extended pinky finger reaching past the top joint of the ring finger signifies sharp commercial intelligence, "
            "eloquent communication, quick wit, and persuasive capability in business and negotiation."
        ),
    },
    {
        "feature": PalmFeature.MERCURY_FINGER.value, "option": "expressive_mercury",
        "label": "Direct Mercury Finger (Sincere & Heartfelt)",
        "conditions": [{"metric": "mercury_reach_ratio", "max": 0.80}], "requires": GEOMETRY,
        "area": "Work", "source": "Mercury line", "priority": 8,
        "meaning": (
            "A shorter Mercury finger signifies emotional sincerity, straightforward honesty in communication, and a distaste "
            "for complicated corporate politics. Communicates from the heart."
        ),
    },
    {
        "feature": PalmFeature.MERCURY_FINGER.value, "option": "balanced_mercury",
        "label": "Balanced Mercury Proportion", "requires": GEOMETRY, "is_default": True,
        "area": "Work", "source": "Mercury line",
        "meaning": (
            "The Mercury finger sits in harmonious balance, supporting clear interpersonal communication and practical business discernment."
        ),
    },

    # ======================================================================
    # 8. Phalanges - Three Spheres of Energy [FT], [JF]
    # ======================================================================
    {
        "feature": PalmFeature.PHALANGES.value, "option": "first_dominant",
        "label": "Top Phalange Dominant (Spiritual & Idealistic)",
        "conditions": [{"metric": "index_phalange_first", "min": 0.34}], "requires": GEOMETRY,
        "area": "Orientation", "source": "Fingers in general and Thumb; Jupiter finger", "priority": 6,
        "meaning": (
            "The top fingertip phalange leads, signifying that philosophical ideas, intellectual curiosity, ethics, and "
            "higher principles guide life choices over purely commercial motives."
        ),
    },
    {
        "feature": PalmFeature.PHALANGES.value, "option": "second_dominant",
        "label": "Middle Phalange Dominant (Organization & Execution)",
        "conditions": [{"metric": "index_phalange_second", "min": 0.35}], "requires": GEOMETRY,
        "area": "Orientation", "source": "Fingers in general and Thumb; Jupiter finger", "priority": 6,
        "meaning": (
            "The middle phalange leads, conferring gifts for structured planning, tactical execution, administration, and "
            "turning conceptual ideas into organized, repeatable reality."
        ),
    },
    {
        "feature": PalmFeature.PHALANGES.value, "option": "third_dominant",
        "label": "Base Phalange Dominant (Material Grounding & Stability)",
        "conditions": [{"metric": "index_phalange_third", "min": 0.40}], "requires": GEOMETRY,
        "area": "Orientation", "source": "Fingers in general and Thumb; Jupiter finger", "priority": 6,
        "meaning": (
            "The base phalange leads, grounding energy in material security, tangible possessions, physical comfort, and "
            "practical achievements that produce lasting real-world security."
        ),
    },
    {
        "feature": PalmFeature.PHALANGES.value, "option": "balanced_phalanges",
        "label": "Harmonious Phalangeal Balance", "requires": GEOMETRY, "is_default": True,
        "area": "Orientation", "source": "Fingers in general and Thumb",
        "meaning": (
            "Phalanges exhibit proportional balance, effortlessly uniting conceptual vision, organized planning, and concrete delivery."
        ),
    },

    # ======================================================================
    # 9. Heart Line (Water Line) - Emotional Realm [HL], [RS]
    # ======================================================================
    {
        "feature": PalmFeature.HEART_LINE.value, "option": "ends_top_jupiter",
        "label": "Caring Water Line (Devoted & Family-First)",
        "conditions": [{"metric": "heart_line.termination_zone", "contains": "upper Jupiter"}],
        "requires": HEART, "area": "Relationships", "source": "Heart line", "priority": 10,
        "meaning": (
            "The Water Line sweeps high onto the Jupiter mount. The client's notes celebrate this as the Caring Line: "
            "unconditional affection, putting family and loved ones first, immense empathy, and an inability to see someone suffer, "
            "with a slight vulnerability of finding it difficult to say no."
        ),
    },
    {
        "feature": PalmFeature.HEART_LINE.value, "option": "ends_lower_jupiter",
        "label": "Idealistic Water Line (Romantic & Expressive)",
        "conditions": [{"metric": "heart_line.termination_zone", "contains": "lower Jupiter"}],
        "requires": HEART, "area": "Relationships", "source": "Heart line", "priority": 10,
        "meaning": (
            "Terminating on the lower Jupiter mount, this is the Idealistic Line: warmly romantic, verbally expressive, "
            "appreciates beauty and arts, gives wholehearted love, and values open communication and mutual devotion."
        ),
    },
    {
        "feature": PalmFeature.HEART_LINE.value, "option": "ends_between_jupiter_saturn",
        "label": "Harmonious Water Line (Balanced & Enduring)",
        "conditions": [{"metric": "heart_line.curvature", "min": 0.04}],
        "requires": HEART, "area": "Relationships", "source": "Heart line", "priority": 9,
        "meaning": (
            "Curving gracefully between the Jupiter and Saturn mounts, this marks emotional maturity: warm and loving yet "
            "sensible, possessing healthy relationship boundaries, and capable of enduring partnership."
        ),
    },
    {
        "feature": PalmFeature.HEART_LINE.value, "option": "ends_below_saturn",
        "label": "Hermit Water Line (Independent & Analytical)",
        "conditions": [{"metric": "heart_line.termination_zone", "contains": "Saturn"}],
        "requires": HEART, "area": "Relationships", "source": "Heart line", "priority": 10,
        "meaning": (
            "A straight Water Line ending beneath Saturn is classical palmistry's Independent Hermit Line: emotionally self-contained, "
            "dislikes dependency, highly objective in relationships, and content in their own sovereign space."
        ),
    },
    {
        "feature": PalmFeature.HEART_LINE.value, "option": "suwon_crease_active",
        "label": "Suwon Crease (Passionate & Outspoken Extrovert)",
        "conditions": [{"metric": "suwon_crease", "min": 0.5}],
        "requires": HEART, "area": "Relationships", "source": "Heart line.docx", "priority": 12,
        "meaning": (
            "Client's Heart line notes call this the Suwon Crease: outspoken, fearless risk-taker, confident, "
            "and high emotional-material expectation ('Pehle paisa fir pyaar')."
        ),
    },
    {
        "feature": PalmFeature.HEART_LINE.value, "option": "board_of_director_offshoot",
        "label": "Board of Director Water Offshoot (Apex Office Yoga)",
        "conditions": [{"metric": "board_of_director_score", "min": 0.25}],
        "requires": HEART, "area": "Career", "source": "Heart line.docx Pic 4", "priority": 13,
        "meaning": (
            "An offshoot rising from the Water Line below Saturn up to the Mount of Jupiter denotes high executive elevation—"
            "reaching apex directorship or leadership roles."
        ),
    },
    {
        "feature": PalmFeature.HEART_LINE.value, "option": "heart_deep_clear",
        "label": "Deep & Resilient Water Line",
        "conditions": [{"metric": "heart_line.contrast", "min": 3.0}],
        "requires": HEART, "area": "Relationships", "source": "Heart line", "priority": 7,
        "meaning": (
            "Clearly and deeply traced, this Water Line denotes steadfast emotional resilience, enduring loyalty, and an unshakeable "
            "inner calm during personal challenges."
        ),
    },
    {
        "feature": PalmFeature.HEART_LINE.value, "option": "heart_faint_delicate",
        "label": "Sensitive & Receptive Water Line",
        "conditions": [{"metric": "heart_line.contrast", "max": 1.8}],
        "requires": HEART, "area": "Relationships", "source": "Heart line", "priority": 7,
        "meaning": (
            "A delicate Water Line denotes high sensitivity, refined empathy, and impressionability. The native easily feels the moods "
            "of those around them and thrives in peaceful, supportive environments."
        ),
    },
    {
        "feature": PalmFeature.HEART_LINE.value, "option": "heart_balanced_line",
        "label": "Balanced Water Line", "requires": HEART, "is_default": True,
        "area": "Relationships", "source": "Heart line",
        "meaning": (
            "The Water Line follows a smooth, healthy trajectory across the upper palm, reflecting balanced empathy, emotional "
            "intelligence, and positive interpersonal connection."
        ),
    },

    # ======================================================================
    # 10. Head Line (Air Line) - Mind, Intellect & Strategy [NP], [HL], [RS]
    # ======================================================================
    {
        "feature": PalmFeature.HEAD_LINE.value, "option": "head_straight_practical",
        "label": "Linear Air Line (Sharp Logic & Practical Acumen)",
        "conditions": [{"metric": "head_slope", "max": 0.04}],
        "requires": HEAD, "area": "Thinking", "source": "Palmistry Notes Astro Rahul Sharma; Nature through palm",
        "priority": 10,
        "meaning": (
            "A direct, horizontal Air Line extending across the palm signifies sharp analytical reasoning, scientific clarity, "
            "commercial discernment, and realistic problem-solving. Prefers factual accuracy over wishful thinking."
        ),
    },
    {
        "feature": PalmFeature.HEAD_LINE.value, "option": "head_sloping_creative",
        "label": "Sloping Air Line (Creative Imagination & Intuition)",
        "conditions": [{"metric": "head_slope", "min": 0.08}],
        "requires": HEAD, "area": "Thinking", "source": "Palmistry Notes Astro Rahul Sharma; Nature through palm",
        "priority": 10,
        "meaning": (
            "An Air Line curving gently down towards the Moon mount signifies expansive imagination, intuitive perception, "
            "literary or artistic aptitude, and a visionary approach to life's possibilities."
        ),
    },
    {
        "feature": PalmFeature.HEAD_LINE.value, "option": "head_independent_origin",
        "label": "Independent Air Line (Bold Thinker & Pioneer)",
        "conditions": [{"metric": "head_life_gap", "min": 0.06}],
        "requires": HEAD, "area": "Thinking", "source": "Earth line; Nature through palm",
        "priority": 9,
        "meaning": (
            "A clear gap between the start of the Air Line and Earth Line signifies early intellectual independence. The native "
            "thinks outside conventional limits, is bold, self-directed, and unafraid to challenge orthodoxy."
        ),
    },
    {
        "feature": PalmFeature.HEAD_LINE.value, "option": "head_joined_origin",
        "label": "Joined Air Line (Thoughtful & Respectful of Roots)",
        "conditions": [{"metric": "head_life_gap", "max": 0.03}],
        "requires": HEAD, "area": "Thinking", "source": "Earth line; Palmistry Notes Astro Rahul Sharma",
        "priority": 9,
        "meaning": (
            "The Air Line commences joined with the Earth Line, reflecting prudence, deep respect for family traditions, "
            "thoughtful deliberation before acting, and strong conscientious loyalty."
        ),
    },
    {
        "feature": PalmFeature.HEAD_LINE.value, "option": "head_long_thorough",
        "label": "Expansive Air Line (Deep Concentration & Mastery)",
        "conditions": [{"metric": "head_line.length", "min": 0.45}],
        "requires": HEAD, "area": "Thinking", "source": "Palmistry Notes Astro Rahul Sharma",
        "priority": 8,
        "meaning": (
            "A long, continuous Air Line spanning much of the hand denotes sustained mental concentration, exceptional memory, "
            "intellectual stamina, and a capacity to master intricate, multi-layered subjects."
        ),
    },
    {
        "feature": PalmFeature.HEAD_LINE.value, "option": "head_balanced_line",
        "label": "Harmonious Air Line", "requires": HEAD, "is_default": True,
        "area": "Thinking", "source": "Palmistry Notes Astro Rahul Sharma",
        "meaning": (
            "The Air Line displays healthy clarity and balance across the mid-palm, uniting logical precision with flexible, "
            "adaptable problem-solving capability."
        ),
    },

    # ======================================================================
    # 11. Life Line (Earth Line) - Vitality, Roots & Expansion [EL], [RS]
    # ======================================================================
    {
        "feature": PalmFeature.LIFE_LINE.value, "option": "life_wide",
        "label": "Expansive Earth Line (Travel & Distant Growth)",
        "conditions": [{"metric": "life_reach", "min": 0.40}],
        "requires": LIFE, "area": "Vitality", "source": "Earth line", "priority": 10,
        "meaning": (
            "An Earth Line sweeping in a wide, magnificent arc across the palm. The client's material reads this as expansion: "
            "travel to distant lands, living beyond one's birthplace, thriving in large spaces, and an appetite for adventure."
        ),
    },
    {
        "feature": PalmFeature.LIFE_LINE.value, "option": "life_narrow",
        "label": "Close-Set Earth Line (Home-Loving & Energy-Conserving)",
        "conditions": [{"metric": "life_reach", "max": 0.28}],
        "requires": LIFE, "area": "Vitality", "source": "Earth line", "priority": 10,
        "meaning": (
            "An Earth Line curving close to the thumb base signifies domestic attachment, respect for familiar surroundings, and "
            "a quiet, energy-conserving lifestyle. The client explicitly notes this reflects caution rather than brevity of life."
        ),
    },
    {
        "feature": PalmFeature.LIFE_LINE.value, "option": "life_clear",
        "label": "Deep & Well-Carved Earth Line (Robust Vitality)",
        "conditions": [{"metric": "life_line.contrast", "min": 3.2}],
        "requires": LIFE, "area": "Vitality", "source": "Earth line", "priority": 8,
        "meaning": (
            "The Earth Line is the line of roots, family, and vitality. Deep and clearly defined, the client's notes link it to "
            "sound digestion, abundant physical stamina, settled peace of mind, and an ability to thrive anywhere."
        ),
    },
    {
        "feature": PalmFeature.LIFE_LINE.value, "option": "life_faint",
        "label": "Delicate Earth Line (Sensitive Constitution)",
        "conditions": [{"metric": "life_line.contrast", "max": 2.2}],
        "requires": LIFE, "area": "Vitality", "source": "Earth line", "priority": 8,
        "meaning": (
            "A delicate Earth Line signifies sensitive nervous energy rather than poor health. Thrives best when honoring a regular "
            "sleep schedule, nourishing diet, and serene surroundings that preserve inner calm."
        ),
    },
    {
        "feature": PalmFeature.LIFE_LINE.value, "option": "life_long_reach",
        "label": "Long-Rooted Earth Line (Enduring Stamina)",
        "conditions": [{"metric": "life_descent", "min": 0.78}],
        "requires": LIFE, "area": "Vitality", "source": "Earth line", "priority": 7,
        "meaning": (
            "The Earth Line sweeps cleanly into the base of the palm towards the wrist bracelets, signifying long-term vitality, "
            "a deep connection to ancestral roots, and steady lifetime resilience."
        ),
    },
    {
        "feature": PalmFeature.LIFE_LINE.value, "option": "earth_foreign_settlement",
        "label": "Foreign Settlement Earth Path (Lunar Sweep #3)",
        "conditions": [{"metric": "earth_variation", "equals": "3_foreign_settlement"}],
        "requires": LIFE, "area": "Vitality", "source": "Earth line.docx #3", "priority": 11,
        "meaning": (
            "Earth line sweeping outward to Mount Moon signals permanent settlement in a distant land or profound cultural transformation."
        ),
    },
    {
        "feature": PalmFeature.LIFE_LINE.value, "option": "earth_return_homeland",
        "label": "Homing Arc Earth Path (Returns to Homeland #4)",
        "conditions": [{"metric": "earth_variation", "equals": "4_return_homeland"}],
        "requires": LIFE, "area": "Vitality", "source": "Earth line.docx #4", "priority": 11,
        "meaning": (
            "An expansive Earth Line that curves back toward Venus signifies rewarding global experience followed by a joyful return to one's native roots."
        ),
    },
    {
        "feature": PalmFeature.LIFE_LINE.value, "option": "earth_short_fertility_focus",
        "label": "Self-Paced Vitality Earth Path (#5)",
        "conditions": [{"metric": "earth_variation", "equals": "5_short_vitality_fertility"}],
        "requires": LIFE, "area": "Vitality", "source": "Earth line.docx #5", "priority": 11,
        "meaning": (
            "Earth line notes affirm a compact Earth line does NOT imply short life; rather it reflects quiet restraint and mindful reproductive & digestive energy management."
        ),
    },
    {
        "feature": PalmFeature.LIFE_LINE.value, "option": "life_balanced_line",
        "label": "Harmonious Earth Line", "requires": LIFE, "is_default": True,
        "area": "Vitality", "source": "Earth line",
        "meaning": (
            "A well-proportioned Earth Line providing steady physical stamina, rooted domestic security, and dependable recuperative power."
        ),
    },

    # ======================================================================
    # 12. Fate Line (Fire Line) - Career, Purpose & Vocation [EL], [NP], [ML]
    # ======================================================================
    {
        "feature": PalmFeature.FATE_LINE.value, "option": "fate_from_moon",
        "label": "Fire Line from Moon Mount (Public Support & Creativity)",
        "conditions": [{"metric": "fate_origin", "equals": "moon"}],
        "requires": FATE, "area": "Work", "source": "Mercury line; Nature through palm", "priority": 10,
        "meaning": (
            "The Fire Line originates from the lower lunar mount, indicating that professional growth and fortune are bolstered by "
            "public rapport, clients, networking, partnerships, travel, or creative fields."
        ),
    },
    {
        "feature": PalmFeature.FATE_LINE.value, "option": "fate_strong",
        "label": "Defined Fire Line (Clear Vocational Trajectory)",
        "conditions": [{"metric": "fate_line.contrast", "min": 2.8}],
        "requires": FATE, "area": "Work", "source": "Earth line; Nature through palm", "priority": 9,
        "meaning": (
            "A strongly etched Fire Line marks a continuous thread of purpose running through the working life, conferring focus, "
            "professional recognition, and purposeful career advancement."
        ),
    },
    {
        "feature": PalmFeature.FATE_LINE.value, "option": "fate_moderate",
        "label": "Emerging Fire Line (Adaptive Professional Progress)",
        "conditions": [{"metric": "fate_line.contrast", "min": 1.4}],
        "requires": FATE, "area": "Work", "source": "Earth line", "priority": 7,
        "meaning": (
            "A discernible Fire Line showing steady vocational responsibility, where career success develops naturally through "
            "perseverance and self-directed ambition."
        ),
    },
    {
        "feature": PalmFeature.FATE_LINE.value, "option": "fate_absent",
        "label": "Free-Spirited Destiny (Self-Made Path)",
        "conditions": [{"metric": "fate_line.found", "equals": "False"}],
        "requires": GEOMETRY, "area": "Work", "source": "Earth line", "priority": 8,
        "meaning": (
            "No single rigid Fire Line was traced. In classical palmistry this is a liberating sign: the native is not bound to a "
            "single corporate track, shaping their own destiny through adaptable skills and self-created opportunities."
        ),
    },
    {
        "feature": PalmFeature.FATE_LINE.value, "option": "fate_balanced_line",
        "label": "Balanced Fire Line", "requires": FATE, "is_default": True,
        "area": "Work", "source": "Earth line",
        "meaning": (
            "A balanced Fire Line providing flexibility and career stability, enabling the native to navigate changes with confidence."
        ),
    },

    # ======================================================================
    # 13. Line Relationships - Mind-Heart Equilibrium [HL]
    # ======================================================================
    {
        "feature": PalmFeature.LINE_RELATIONSHIP.value, "option": "wide_gap",
        "label": "Expansive Spacing (Broad-Minded & Generous)",
        "conditions": [{"metric": "heart_head_gap", "min": 0.15}],
        "requires": HEART_HEAD, "area": "Disposition", "source": "Heart line", "priority": 9,
        "meaning": (
            "A wide expanse between the Water and Air lines reflects an open-minded, generous spirit, willing to share knowledge "
            "and resources freely, with real independence of thought."
        ),
    },
    {
        "feature": PalmFeature.LINE_RELATIONSHIP.value, "option": "narrow_gap",
        "label": "Close Spacing (Cautious & Laser-Focused)",
        "conditions": [{"metric": "heart_head_gap", "max": 0.09}],
        "requires": HEART_HEAD, "area": "Disposition", "source": "Heart line", "priority": 9,
        "meaning": (
            "A compact interval between Water and Air lines indicates intense focus, prudent discretion, and a careful habit of "
            "guarding what is known and given away."
        ),
    },
    {
        "feature": PalmFeature.LINE_RELATIONSHIP.value, "option": "heart_high",
        "label": "High Water Line (Emotion Leading Reason)",
        "conditions": [{"metric": "heart_height", "max": 0.25}],
        "requires": HEART, "area": "Disposition", "source": "Heart line", "priority": 7,
        "meaning": (
            "The Water Line runs close beneath the finger mounts, meaning emotional impressions and spontaneous heart responses "
            "arrive first, with intellectual arguments following."
        ),
    },
    {
        "feature": PalmFeature.LINE_RELATIONSHIP.value, "option": "heart_low",
        "label": "Low Water Line (Reason Tempering Emotion)",
        "conditions": [{"metric": "heart_height", "min": 0.35}],
        "requires": HEART, "area": "Disposition", "source": "Heart line", "priority": 7,
        "meaning": (
            "The Water Line reaches down into the reasoning zone of the hand. Reasoning tempers feeling, resulting in composed, "
            "cool deliberation before expressing emotion."
        ),
    },
    {
        "feature": PalmFeature.LINE_RELATIONSHIP.value, "option": "balanced_gap",
        "label": "Balanced Mind-Heart Equilibrium", "requires": HEART_HEAD, "is_default": True,
        "area": "Disposition", "source": "Heart line",
        "meaning": (
            "Water and Air lines maintain ideal proportional spacing, enabling emotional empathy and logical intellect to support "
            "each other in harmonious balance."
        ),
    },

    # ======================================================================
    # 14. Career & Financial Synthesis [RS], [ML], [JF]
    # ======================================================================
    {
        "feature": PalmFeature.CAREER_FORECAST.value, "option": "career_executive",
        "label": "Executive & Strategic Leadership",
        "conditions": [{"metric": "index_ring_ratio", "min": 0.98}, {"metric": "thumb_length_ratio", "min": 1.05}],
        "requires": GEOMETRY, "area": "Work", "source": "Palmistry Notes Astro Rahul Sharma; Jupiter finger", "priority": 10,
        "meaning": (
            "Combination of high Jupiter finger authority and strong thumb determination indicates substantial executive capability. "
            "Suited for leadership, corporate management, entrepreneurship, governance, and high-responsibility leadership."
        ),
    },
    {
        "feature": PalmFeature.CAREER_FORECAST.value, "option": "career_commerce_media",
        "label": "Commerce, Media & Communication Mastery",
        "conditions": [{"metric": "mercury_reach_ratio", "min": 0.85}],
        "requires": GEOMETRY, "area": "Work", "source": "Mercury line; Palmistry Notes Astro Rahul Sharma", "priority": 8,
        "meaning": (
            "Prominent Mercury proportion points towards exceptional success in trade, business negotiations, sales, media, "
            "journalism, digital commerce, law, and advisory professions requiring persuasive presentation."
        ),
    },
    {
        "feature": PalmFeature.CAREER_FORECAST.value, "option": "career_practical_industry",
        "label": "Grounded Industry & Technical Excellence",
        "conditions": [{"metric": "is_square_palm", "min": 0.5}],
        "requires": GEOMETRY, "area": "Work", "source": "Nature through palm", "priority": 6,
        "meaning": (
            "A grounded palm foundation flourishes in engineering, real estate, finance, technology infrastructure, operations, "
            "and building solid, tangible enterprises with compounding long-term value."
        ),
    },
    {
        "feature": PalmFeature.CAREER_FORECAST.value, "option": "career_creative_innovator",
        "label": "Creative Vision & Independent Enterprise",
        "conditions": [{"metric": "is_square_palm", "max": 0.5}],
        "requires": GEOMETRY, "area": "Work", "source": "Nature through palm", "priority": 6,
        "meaning": (
            "An intuitive palm framework excels in creative design, branding, psychology, holistic counseling, independent "
            "consulting, and ventures requiring out-of-the-box conceptual innovation."
        ),
    },
    {
        "feature": PalmFeature.CAREER_FORECAST.value, "option": "career_balanced_path",
        "label": "Versatile Vocational Achievement", "requires": GEOMETRY, "is_default": True,
        "area": "Work", "source": "Palmistry Notes Astro Rahul Sharma",
        "meaning": (
            "Balanced hand geometry indicates versatile career adaptability, with financial momentum accelerating as self-directed "
            "initiatives are established."
        ),
    },

    # ======================================================================
    # 15. Love & Marriage Synthesis [HL], [FT], [RS]
    # ======================================================================
    {
        "feature": PalmFeature.RELATIONSHIP_FORECAST.value, "option": "love_deep_devotion",
        "label": "Devoted & Family-Centric Harmony",
        "conditions": [{"metric": "heart_line.termination_zone", "contains": "Jupiter"}],
        "requires": HEART, "area": "Relationships", "source": "Heart line; Palmistry Notes Astro Rahul Sharma", "priority": 9,
        "meaning": (
            "Water Line termination under Jupiter indicates an affectionate, deeply devoted partner who places domestic loyalty "
            "and family values at the center of their emotional world. Creates an enduring, supportive home."
        ),
    },
    {
        "feature": PalmFeature.RELATIONSHIP_FORECAST.value, "option": "love_independent_respect",
        "label": "Dignified Sovereignty & Mutual Respect",
        "conditions": [{"metric": "heart_line.termination_zone", "contains": "Saturn"}],
        "requires": HEART, "area": "Relationships", "source": "Heart line", "priority": 9,
        "meaning": (
            "Water Line ending under Saturn denotes a relationship built on quiet loyalty, shared principles, and mutual respect "
            "for personal autonomy. Thrives with a partner who values self-sufficiency and mature companionship."
        ),
    },
    {
        "feature": PalmFeature.RELATIONSHIP_FORECAST.value, "option": "love_harmonious_growth",
        "label": "Harmonious Partnership & Companionship", "requires": GEOMETRY, "is_default": True,
        "area": "Relationships", "source": "Heart line; Fingers in general and Thumb",
        "meaning": (
            "Balanced relationship indicators signify emotional reliability, warm companionship, and mutual dedication to "
            "building a harmonious and prosperous shared future."
        ),
    },

    # ======================================================================
    # 16. Vitality & Wellness Synthesis [EL], [HP], [RS]
    # ======================================================================
    {
        "feature": PalmFeature.HEALTH_FORECAST.value, "option": "vitality_robust",
        "label": "Robust Constitution & High Stamina",
        "conditions": [{"metric": "life_reach", "min": 0.35}],
        "requires": LIFE, "area": "Vitality", "source": "Earth line; Health palmistry", "priority": 9,
        "meaning": (
            "A well-extended Earth Line combined with grounded palm geometry reflects sound vitality, natural physical endurance, "
            "resilient digestion, and steady energy throughout demanding life phases."
        ),
    },
    {
        "feature": PalmFeature.HEALTH_FORECAST.value, "option": "vitality_sensitive_rhythm",
        "label": "Rhythmic Wellness & Nervous Restoration",
        "conditions": [{"metric": "life_reach", "max": 0.30}],
        "requires": LIFE, "area": "Vitality", "source": "Earth line; Health palmistry", "priority": 9,
        "meaning": (
            "A delicate Earth Line indicates a receptive nervous system that flourishes best through regular daily routines, "
            "mindful stress management, nourishing whole foods, and grounding outdoor activities."
        ),
    },
    {
        "feature": PalmFeature.HEALTH_FORECAST.value, "option": "vitality_balanced_lifestyle",
        "label": "Steady Vitality & Balanced Lifestyle", "requires": GEOMETRY, "is_default": True,
        "area": "Vitality", "source": "Earth line; Palmistry Notes Astro Rahul Sharma",
        "meaning": (
            "Balanced vitality indicators support consistent physical well-being, healthy recuperation, and a long-term foundation "
            "of active energy."
        ),
    },

    # ======================================================================
    # 17. 3D Mount Topography & Planetary Energies [JF], [HP], [RS]
    # ======================================================================
    {
        "feature": PalmFeature.MOUNTS_3D.value, "option": "mount_jupiter_prominent",
        "label": "Elevated Jupiter Mount (Executive Authority & Wisdom)",
        "conditions": [{"metric": "jupiter_mount_mm", "min": -7.2}],
        "requires": GEOMETRY, "area": "Planetary Energy", "source": "Jupiter finger; Palmistry Notes Astro Rahul Sharma", "priority": 12,
        "meaning": (
            "3D topographic scan indicates a prominent Jupiter Mount under the index knuckle. In Astro Rahul Sharma's palmistry notes, "
            "an elevated Jupiter mount grants natural leadership commanding respect, expansive vision, philosophical insight, "
            "and dignified self-respect. The native naturally mentors others and holds high ethical standards."
        ),
    },
    {
        "feature": PalmFeature.MOUNTS_3D.value, "option": "mount_venus_vitality",
        "label": "Full Venus Mount (Warmth, Vitality & Charisma)",
        "conditions": [{"metric": "venus_mount_mm", "min": -25.5}],
        "requires": GEOMETRY, "area": "Planetary Energy", "source": "Earth line; Health palmistry", "priority": 11,
        "meaning": (
            "3D elevation mapping reveals an expansive, vibrant Venusian zone at the thumb base. Signifies deep warmth, "
            "sensory refinement, generous hospitality, and an innate capacity to savor art, culinary pleasures, and loving domestic life."
        ),
    },
    {
        "feature": PalmFeature.MOUNTS_3D.value, "option": "mount_moon_intuitive",
        "label": "Expansive Lunar Mount (Intuitive Imagination & Wanderlust)",
        "conditions": [{"metric": "moon_mount_mm", "min": -3.5}],
        "requires": GEOMETRY, "area": "Planetary Energy", "source": "Nature through palm; Loops", "priority": 10,
        "meaning": (
            "3D topographic scan highlights a well-developed Lunar Mount (Moon). Reflects a powerful subconscious mind, "
            "vivid creative imagination, empathy, intuitive dreams, and an affinity for travel and exploring distant horizons."
        ),
    },
    {
        "feature": PalmFeature.MOUNTS_3D.value, "option": "mount_balanced_distribution",
        "label": "Harmonious Mount Balance (Even Temperament)",
        "requires": GEOMETRY, "is_default": True, "area": "Planetary Energy", "source": "Palmistry Notes Astro Rahul Sharma",
        "meaning": (
            "3D elevation scan demonstrates an evenly distributed palm terrain without extreme imbalances. "
            "Signals emotional stability, balanced ambition, steady fortitude, and practical everyday competence."
        ),
    },

    # ======================================================================
    # 18. 3D Joint Flexibility & Spontaneity [FG], [NP]
    # ======================================================================
    {
        "feature": PalmFeature.FINGER_FLEXIBILITY_3D.value, "option": "dorsiflexion_spontaneous",
        "label": "3D Spontaneous & Psychologically Agile (Flexible Joints)",
        "conditions": [{"metric": "is_spontaneous_flexible", "min": 0.5}],
        "requires": GEOMETRY, "area": "Flexibility", "source": "Fingers in general and Thumb (1)", "priority": 12,
        "meaning": (
            "3D joint angle measurement captures backward dorsiflexion. Client notes state that flexible, backward-curving digits "
            "signify an open, highly spontaneous psyche: 'Can do multiple jobs at one time. Open psychologically. "
            "Freedom comes before structure.' The native adapts instantly to sudden opportunities and thrives outside rigid bureaucracy."
        ),
    },
    {
        "feature": PalmFeature.FINGER_FLEXIBILITY_3D.value, "option": "dorsiflexion_structured",
        "label": "3D Methodical & Resilient Focus (Stiff Fingers)",
        "conditions": [{"metric": "is_stiff_fingers", "min": 0.5}],
        "requires": GEOMETRY, "area": "Flexibility", "source": "Fingers in general and Thumb (1)", "priority": 11,
        "meaning": (
            "3D scan reveals firm, unyielding digit alignment. Client document notes: 'Stiff fingers like on Earth hand indicates "
            "disciplined, methodical mental processing; likes to work in structured systems and reliable frameworks.' "
            "Values consistency, deep endurance, and unwavering dependability."
        ),
    },
    {
        "feature": PalmFeature.FINGER_FLEXIBILITY_3D.value, "option": "dorsiflexion_adaptable",
        "label": "Balanced Executive Adaptability",
        "requires": GEOMETRY, "is_default": True, "area": "Flexibility", "source": "Fingers in general and Thumb (1)",
        "meaning": (
            "3D finger flexibility sits in the optimal golden zone (15°-28°). Combines practical discipline with the "
            "ability to pivot effectively when circumstances require."
        ),
    },

    # ======================================================================
    # 19. 3D Plain of Mars & Core Fortitude [HP], [RS]
    # ======================================================================
    {
        "feature": PalmFeature.PALM_HOLLOW_3D.value, "option": "hollow_deep_resilience",
        "label": "Deep Palm Cup (Tested Resilience & Emotional Fortitude)",
        "conditions": [{"metric": "hollow_depth_mm", "min": 3.8}],
        "requires": GEOMETRY, "area": "Constitution", "source": "Palmistry Notes Astro Rahul Sharma; Health palmistry", "priority": 12,
        "meaning": (
            "3D scan measures a distinct hollow in the center of the palm (Plain of Mars / Rahu field). "
            "Traditional palmistry regards this as an indicator of internal fortitude: the native faces life's tests "
            "with patience and tenacity, transmuting early challenges into formidable inner strength and lasting triumph."
        ),
    },
    {
        "feature": PalmFeature.PALM_HOLLOW_3D.value, "option": "hollow_direct_flow",
        "label": "Balanced Palm Hollow (Direct Action & Steady Flow)",
        "requires": GEOMETRY, "is_default": True, "area": "Constitution", "source": "Palmistry Notes Astro Rahul Sharma",
        "meaning": (
            "The 3D plain of the palm exhibits a firm, level contour. Energy flows directly into action without lingering "
            "hesitation, supporting straightforward communication and steady, unencumbered progress."
        ),
    },

    # ======================================================================
    # 20. Sun Line (Surya Rekha / Apollo Line) [RS]
    # ======================================================================
    {
        "feature": PalmFeature.SUN_LINE.value, "option": "sun_prominent",
        "label": "Prominent Sun Line (Public Eminence & Creative Glory)",
        "conditions": [{"metric": "sun_found", "min": 0.5}, {"metric": "sun_contrast", "min": 2.2}],
        "requires": GEOMETRY, "area": "Destiny", "source": "Palmistry Notes Astro Rahul Sharma", "priority": 12,
        "meaning": (
            "A well-defined Sun Line rising toward the Mount of Apollo denotes immense creative brilliance, public renown, "
            "and government or institutional favor. Bestows natural charisma, artistic distinction, and financial prosperity."
        ),
    },
    {
        "feature": PalmFeature.SUN_LINE.value, "option": "sun_faint_or_absent",
        "label": "Self-Made Quiet Competence",
        "requires": GEOMETRY, "is_default": True, "area": "Destiny", "source": "Palmistry Notes Astro Rahul Sharma",
        "meaning": (
            "Success is built through steady, self-reliant competence rather than immediate public fame. "
            "The native prefers substance over ostentation, finding satisfaction in tangible real-world accomplishment."
        ),
    },

    # ======================================================================
    # 21. Mars Line (Mangal Rekha / Sanjeevani Shield) [EL], [RS]
    # ======================================================================
    {
        "feature": PalmFeature.MARS_LINE.value, "option": "mars_line_guardian",
        "label": "Sanjeevani Line (Guardian Angel & Vital Shield)",
        "conditions": [{"metric": "mars_found", "min": 0.5}],
        "requires": GEOMETRY, "area": "Vitality", "source": "Earth line; Palmistry Notes Astro Rahul Sharma", "priority": 12,
        "meaning": (
            "A clear Mars Line running parallel to the Life Line on the Venus mount is revered in Vedic palmistry as the Sanjeevani Rekha. "
            "It acts as a divine protective shield: bestowing supernatural recovery from acute illness, protection during travel, "
            "and exceptional physical stamina."
        ),
    },
    {
        "feature": PalmFeature.MARS_LINE.value, "option": "mars_line_standard",
        "label": "Harmonious Single Vitality Arc",
        "requires": GEOMETRY, "is_default": True, "area": "Vitality", "source": "Earth line",
        "meaning": (
            "Vitality flows directly along the primary Earth Line. Health and resilience are maintained through regular lifestyle "
            "habits, balanced nutrition, and peaceful emotional surroundings."
        ),
    },

    # ======================================================================
    # 22. Sacred Marks & Auspicious Yogas [RS], [HP]
    # ======================================================================
    {
        "feature": PalmFeature.SACRED_MARKS.value, "option": "mark_mystic_cross_active",
        "label": "Mystic Cross (La Croix Mystique - Esoteric Wisdom)",
        "conditions": [{"metric": "mark_mystic_cross", "min": 0.5}],
        "requires": GEOMETRY, "area": "Spirituality", "source": "Palmistry Notes Astro Rahul Sharma", "priority": 15,
        "meaning": (
            "The sacred Mystic Cross resides in the Plain of Mars between the Heart and Head lines. "
            "Signifies an extraordinary sixth sense, predictive dreams, spiritual discernment, and a natural gift for "
            "astrology, healing, and understanding human destiny."
        ),
    },
    {
        "feature": PalmFeature.SACRED_MARKS.value, "option": "mark_trishula_active",
        "label": "Shiva Trishula (Trident of Authority & Rajayoga)",
        "conditions": [{"metric": "mark_trishula_fate", "min": 0.5}],
        "requires": GEOMETRY, "area": "Destiny", "source": "Palmistry Notes Astro Rahul Sharma", "priority": 14,
        "meaning": (
            "A sacred trident crowning the upper Fate line on the Saturn mount. Regarded in classical Samudrika Shastra as a premier "
            "Rajayoga marker: unyielding moral authority, protection from defeat, and widespread societal influence."
        ),
    },
    {
        "feature": PalmFeature.SACRED_MARKS.value, "option": "mark_matsya_active",
        "label": "Matsya Chinha (Sacred Fish of Wealth & Moksha)",
        "conditions": [{"metric": "mark_matsya_ketu", "min": 0.5}],
        "requires": GEOMETRY, "area": "Destiny", "source": "Palmistry Notes Astro Rahul Sharma", "priority": 13,
        "meaning": (
            "The Matsya symbol at the palm base indicates unexpected financial prosperity, charitable generosity, religious merit, "
            "and peaceful spiritual liberation."
        ),
    },
    {
        "feature": PalmFeature.SACRED_MARKS.value, "option": "mark_raksha_active",
        "label": "Raksha Kavach (Protective Shield Square)",
        "conditions": [{"metric": "mark_raksha_kavach", "min": 0.5}],
        "requires": GEOMETRY, "area": "Vitality", "source": "Palmistry Notes Astro Rahul Sharma", "priority": 11,
        "meaning": (
            "A protective square configuration shields the vitality axis from acute perils, ensuring that personal adversity "
            "turns into renewed wisdom and lasting security."
        ),
    },
    {
        "feature": PalmFeature.SACRED_MARKS.value, "option": "mark_brihaspati_valaya_active",
        "label": "Brihaspati Valaya (Ring of Solomon & Ethical Mastery)",
        "conditions": [{"metric": "mark_brihaspati_valaya", "min": 0.5}],
        "requires": GEOMETRY, "area": "Spirituality", "source": "Arun Pandit E-Book Ch 11", "priority": 14,
        "meaning": (
            "The Ring of Solomon circling Jupiter signifies intuitive wisdom, high institutional honor, teaching gift, and spiritual authority."
        ),
    },
    {
        "feature": PalmFeature.SACRED_MARKS.value, "option": "mark_dhwaj_active",
        "label": "Vijaya Dhwaj (Royal Flag of Triumph)",
        "conditions": [{"metric": "mark_dhwaj_flag", "min": 0.5}],
        "requires": GEOMETRY, "area": "Destiny", "source": "Arun Pandit E-Book Ch 12", "priority": 15,
        "meaning": (
            "Arun Pandit Samudrika Shastra celebrates the Dhwaj Flag sign as universal victory in enterprise, public prestige, and steady comfort."
        ),
    },
    {
        "feature": PalmFeature.SACRED_MARKS.value, "option": "mark_standard_flow",
        "label": "Unencumbered Pranic Geometry",
        "requires": GEOMETRY, "is_default": True, "area": "Spirituality", "source": "Palmistry Notes Astro Rahul Sharma",
        "meaning": (
            "Energy circulates cleanly through the major planetary channels, free from conflicting marks or turbulent crossbars."
        ),
    },

    # ======================================================================
    # 23. Ayurvedic Skin Radiance & Prana Flush [HP]
    # ======================================================================
    {
        "feature": PalmFeature.SKIN_VITALITY.value, "option": "skin_high_vitality",
        "label": "Radiant Agni & Optimal Pranic Flush",
        "conditions": [{"metric": "skin_vitality_score", "min": 88.0}],
        "requires": GEOMETRY, "area": "Constitution", "source": "Health palmistry", "priority": 10,
        "meaning": (
            "The colorimetric radiance of the palm reflects vigorous blood circulation, balanced Agni (digestive fire), and "
            "high constitutional resilience. Sustains boundless optimism, active stamina, and swift recuperative capability."
        ),
    },
    {
        "feature": PalmFeature.SKIN_VITALITY.value, "option": "skin_balanced_vitality",
        "label": "Harmonious Constitutional Vitality",
        "requires": GEOMETRY, "is_default": True, "area": "Constitution", "source": "Health palmistry",
        "meaning": (
            "Palm flush reflects steady, well-regulated circulation and serene nervous energy, supporting continuous long-term vitality."
        ),
    },

    # ======================================================================
    # 24. Palmer Dermatoglyphic Loops [Loops.docx]
    # ======================================================================
    {
        "feature": PalmFeature.DERMATOGLYPHIC_LOOPS.value, "option": "loop_leisure_active",
        "label": "Loop of Leisure (Wit, Levity & Early Retirement)",
        "conditions": [{"metric": "loop_loop_leisure", "min": 0.5}],
        "requires": GEOMETRY, "area": "Temperament", "source": "Loops.docx", "priority": 12,
        "meaning": (
            "Located between Mercury and Sun digits. Mercury (Air) injects ideas into Sun (Fire), yielding a delightful sense of levity, "
            "humor, and social brilliance. The client's text notes you tend to make your hobby your career, dislike monotonous bureaucracy, "
            "and aspire toward early freedom and celebratory living."
        ),
    },
    {
        "feature": PalmFeature.DERMATOGLYPHIC_LOOPS.value, "option": "loop_industry_active",
        "label": "Loop of Industry (Creative Enterprise & Tangible Harvest)",
        "conditions": [{"metric": "loop_loop_industry", "min": 0.5}],
        "requires": GEOMETRY, "area": "Career", "source": "Loops.docx", "priority": 12,
        "meaning": (
            "Located under the Saturn digit. Fuses Fire and Earth energies: work itself is experienced as pleasure. "
            "You inject relentless creativity into your profession and pursue material achievement with unflagging discipline."
        ),
    },
    {
        "feature": PalmFeature.DERMATOGLYPHIC_LOOPS.value, "option": "loop_raja_active",
        "label": "Raja Loop (Natural Executive Leadership & Sovereign Stature)",
        "conditions": [{"metric": "loop_loop_raja", "min": 0.5}],
        "requires": GEOMETRY, "area": "Destiny", "source": "Loops.docx", "priority": 14,
        "meaning": (
            "Located under the Jupiter digit. Binds Water and Earth energies to grant spontaneous organizational command. "
            "You naturally acquire status within any collective, providing calm strategic governance."
        ),
    },
    {
        "feature": PalmFeature.DERMATOGLYPHIC_LOOPS.value, "option": "loop_sensitivity_active",
        "label": "Loop of Sensitivity (Extrasensory Perception & Déjà Vu)",
        "conditions": [{"metric": "loop_loop_sensitivity", "min": 0.5}],
        "requires": GEOMETRY, "area": "Spirituality", "source": "Loops.docx", "priority": 11,
        "meaning": (
            "An inside loop on the Lunar mount where the Air (Head) line terminates. Bestows extrasensory perception, intuitive hunches, "
            "and frequent Déjà vu experiences. Registers unspoken psychological atmospheres with high fidelity."
        ),
    },
    {
        "feature": PalmFeature.DERMATOGLYPHIC_LOOPS.value, "option": "loop_memory_active",
        "label": "Loop of Memory (The 'Yaad Rakhunga' Retentive Recall)",
        "conditions": [{"metric": "loop_loop_memory", "min": 0.5}],
        "requires": GEOMETRY, "area": "Intellect", "source": "Loops.docx", "priority": 11,
        "meaning": (
            "Located on Upper Mars where the Head line straightens. Classic 'Yaad Rakhunga' marker conferring photographic recall, "
            "encyclopedic retention, and an unshakeable memory that preserves past deeds and commitments."
        ),
    },
    {
        "feature": PalmFeature.DERMATOGLYPHIC_LOOPS.value, "option": "loop_inspiration_active",
        "label": "Loop of Inspiration (Subconscious Visionary Flow)",
        "conditions": [{"metric": "loop_loop_inspiration", "min": 0.5}],
        "requires": GEOMETRY, "area": "Spirituality", "source": "Loops.docx", "priority": 11,
        "meaning": (
            "Located on inner Venus descending towards Ketu. Channels direct visionary inspiration from the subconscious into waking art, "
            "music, and spiritual awareness. Typical of dreamers and profound mystics."
        ),
    },
    {
        "feature": PalmFeature.DERMATOGLYPHIC_LOOPS.value, "option": "loop_courage_active",
        "label": "Loop of Courage (Martial Audacity & Battlefield Stamina)",
        "conditions": [{"metric": "loop_loop_courage", "min": 0.5}],
        "requires": GEOMETRY, "area": "Vitality", "source": "Loops.docx", "priority": 12,
        "meaning": (
            "Located on Lower Mars. Bestows fearless crisis management, high physical pain tolerance, and natural heroic grit "
            "worthy of martial arts, sports champions, or high-stakes defense."
        ),
    },
    {
        "feature": PalmFeature.DERMATOGLYPHIC_LOOPS.value, "option": "loop_balanced_default",
        "label": "Integrated Palmer Dermatoglyphic Flow",
        "requires": GEOMETRY, "is_default": True, "area": "Temperament", "source": "Loops.docx",
        "meaning": (
            "Skin ridges circulate symmetrically across interdigital quadrants, providing balanced emotional resilience and steady career drive."
        ),
    },

    # ======================================================================
    # 25. Authentic Marriage Cards & Soul Bonds [IMG_2718 - IMG_2729]
    # ======================================================================
    {
        "feature": PalmFeature.MARRIAGE_RELATIONSHIPS.value, "option": "marriage_card_6_active",
        "label": "Bhagya Vardhini Vivaha (Elevating Marital Alliance) [Card 6]",
        "conditions": [{"metric": "marriage_card_6", "min": 0.5}],
        "requires": GEOMETRY, "area": "Relationships", "source": "IMG_2723.jpg (Card 6)", "priority": 14,
        "meaning": (
            "A line rising from Mount Moon smoothly merges with the Fate Line. The client's card documents that marriage triggers an immediate "
            "escalation in career stature, wealth, and community reputation. The partner proves to be an auspicious catalyst for your destiny."
        ),
    },
    {
        "feature": PalmFeature.MARRIAGE_RELATIONSHIPS.value, "option": "marriage_card_7_active",
        "label": "Raksha Sangam (Enduring Marital Guardian Support) [Card 7]",
        "conditions": [{"metric": "marriage_card_7", "min": 0.5}],
        "requires": GEOMETRY, "area": "Relationships", "source": "IMG_2722.jpg (Card 7)", "priority": 13,
        "meaning": (
            "A parallel sister support line guards the Life line while the emotional flow is deeply anchored. "
            "Signifies profound marital fidelity and a partner who serves as an unshakeable guardian shield through every worldly trial."
        ),
    },
    {
        "feature": PalmFeature.MARRIAGE_RELATIONSHIPS.value, "option": "marriage_card_8_active",
        "label": "Guru Sparsha Vivaha (Auspicious Noble Union) [Card 8]",
        "conditions": [{"metric": "marriage_card_8", "min": 0.5}],
        "requires": GEOMETRY, "area": "Relationships", "source": "IMG_2721.jpg (Card 8)", "priority": 13,
        "meaning": (
            "An upward branch rises from the Earth line towards Mount Jupiter. Points to marriage into a family of high honor, "
            "bringing noble ancestry, dignified character, and societal respect."
        ),
    },
    {
        "feature": PalmFeature.MARRIAGE_RELATIONSHIPS.value, "option": "marriage_card_1_active",
        "label": "Bahu Prema Rekha (Preliminary Attachments before Union) [Card 1]",
        "conditions": [{"metric": "marriage_card_1", "min": 0.5}],
        "requires": GEOMETRY, "area": "Relationships", "source": "IMG_2728.jpg (Card 1)", "priority": 11,
        "meaning": (
            "Multiple fine parallel lines under Mercury indicate early emotional experiences and flirtations "
            "that serve as necessary maturity steps before committing to a permanent life partner."
        ),
    },
    {
        "feature": PalmFeature.MARRIAGE_RELATIONSHIPS.value, "option": "marriage_card_11_active",
        "label": "Dwi-Sambandha (Dual Significant Partnerships) [Card 11]",
        "conditions": [{"metric": "marriage_card_11", "min": 0.5}],
        "requires": GEOMETRY, "area": "Relationships", "source": "IMG_2718.jpg (Card 11)", "priority": 12,
        "meaning": (
            "Two distinct, deep parallel marriage lines under Mercury indicate two profound soul partnerships "
            "in the lifetime, each carrying substantial karmic significance and emotional transformation."
        ),
    },
    {
        "feature": PalmFeature.MARRIAGE_RELATIONSHIPS.value, "option": "marriage_card_12_active",
        "label": "Ekapatni / Ekapati Vrata (Single Devoted Lifelong Union) [Card 12]",
        "conditions": [{"metric": "marriage_card_12", "min": 0.5}],
        "requires": GEOMETRY, "area": "Relationships", "source": "IMG_2729.jpg (Card 12)", "priority": 12,
        "meaning": (
            "A clean, deep unbroken single horizontal marriage line signifies pure lifelong devotion, marital stability, "
            "and deep mutual alignment between spouses."
        ),
    },
    {
        "feature": PalmFeature.MARRIAGE_RELATIONSHIPS.value, "option": "marriage_standard_default",
        "label": "Harmonious Marital Flow & Emotional Stability",
        "requires": GEOMETRY, "is_default": True, "area": "Relationships", "source": "IMG_2718 - IMG_2729",
        "meaning": (
            "The marriage lines reflect a balanced emotional partnership with steady mutual commitment and reciprocal respect."
        ),
    },

    # ======================================================================
    # 26. 17 Authentic Vedic Temperament Archetypes [Nature through palm.docx]
    # ======================================================================
    {
        "feature": PalmFeature.TEMPERAMENT_ARCHETYPE.value, "option": "archetype_fire_pioneer",
        "label": "The Restless Pioneer (Dynamic Trailblazer)",
        "conditions": [{"metric": "hand_type", "equals": "Fire"}, {"metric": "dorsiflexion_deg", "min": 182.0}],
        "requires": GEOMETRY, "area": "Temperament", "source": "Nature through palm.docx #1", "priority": 15,
        "meaning": (
            "Restless, dynamic, and intensely driven. Possesses immense initiative and impatient vitality. "
            "Thrives under high stakes, hates stagnation, and pioneers new territories where others hesitate."
        ),
    },
    {
        "feature": PalmFeature.TEMPERAMENT_ARCHETYPE.value, "option": "archetype_bon_vivant",
        "label": "The Fun-Loving Bon Vivant (Joyous Optimist)",
        "conditions": [{"metric": "finger_palm_ratio", "max": 0.78}],
        "requires": GEOMETRY, "area": "Temperament", "source": "Nature through palm.docx #2", "priority": 12,
        "meaning": (
            "Large basal phalanges with quick levity and magnetic social warmth. Transforms daily labor into an enjoyable endeavor "
            "and spreads effortless optimism."
        ),
    },
    {
        "feature": PalmFeature.TEMPERAMENT_ARCHETYPE.value, "option": "archetype_water_visionary",
        "label": "The High Intuitive Visionary (Prophetic Perception)",
        "conditions": [{"metric": "hand_type", "equals": "Water"}],
        "requires": GEOMETRY, "area": "Temperament", "source": "Nature through palm.docx #3", "priority": 12,
        "meaning": (
            "A delicate, deep palm with rich lunar receptivity. Guided by prophetic gut instincts, vivid dreams, "
            "and instantaneous sizing up of people's motives before a word is spoken."
        ),
    },
    {
        "feature": PalmFeature.TEMPERAMENT_ARCHETYPE.value, "option": "archetype_earth_builder",
        "label": "The Materialistic Builder (Architect of Generational Wealth)",
        "conditions": [{"metric": "hand_type", "equals": "Earth"}],
        "requires": GEOMETRY, "area": "Temperament", "source": "Nature through palm.docx #9", "priority": 12,
        "meaning": (
            "Dense palm and pragmatic tenacity. Evaluates endeavors by concrete returns and tangible assets, "
            "building enduring generational wealth stone by stone."
        ),
    },
    {
        "feature": PalmFeature.TEMPERAMENT_ARCHETYPE.value, "option": "archetype_flexible_chameleon",
        "label": "The Flexible Chameleon (Adaptable Strategist)",
        "conditions": [{"metric": "is_spontaneous_flexible", "min": 0.5}],
        "requires": GEOMETRY, "area": "Temperament", "source": "Nature through palm.docx #10", "priority": 14,
        "meaning": (
            "Remarkable situational agility and supple joint flexibility. Thrives in changing circumstances, "
            "effortlessly switches strategies, and turns crises into creative opportunities."
        ),
    },
    {
        "feature": PalmFeature.TEMPERAMENT_ARCHETYPE.value, "option": "archetype_balanced_default",
        "label": "Integrated Classical Vedic Temperament",
        "requires": GEOMETRY, "is_default": True, "area": "Temperament", "source": "Nature through palm.docx",
        "meaning": (
            "An integrated balance of elemental energies, allowing smooth adaptation between contemplation, action, and commercial acumen."
        ),
    },

    # ======================================================================
    # 27. Medical Chirology & Ayurvedic Constitution [Health palmistry.docx]
    # ======================================================================
    {
        "feature": PalmFeature.MEDICAL_CONSTITUTION.value, "option": "med_simian_or_sydney_alert",
        "label": "Simian / Sydney Line Intensity Marker (Stress Mind-Care)",
        "conditions": [{"metric": "simian_crease", "min": 0.5}],
        "requires": GEOMETRY, "area": "Constitution", "source": "Health palmistry.docx", "priority": 15,
        "meaning": (
            "Health palmistry identifies this single-crease convergence as intense emotional-rational concentration: balance enthusiasm "
            "with daily Pranayama to calm overstimulation and anxiety."
        ),
    },
    {
        "feature": PalmFeature.MEDICAL_CONSTITUTION.value, "option": "med_sydney_line_alert",
        "label": "Sydney Brain Line (Hyper-Restless Drive)",
        "conditions": [{"metric": "sydney_line", "min": 0.5}],
        "requires": GEOMETRY, "area": "Constitution", "source": "Health palmistry.docx", "priority": 14,
        "meaning": (
            "A full-width straight Air line spanning to percussion signals ceaseless mental activity and restlessness; "
            "digital downtime before sleep brings optimal calm."
        ),
    },
    {
        "feature": PalmFeature.MEDICAL_CONSTITUTION.value, "option": "med_serotonin_resilient",
        "label": "Stable Serotonin Secretion & Grounded Fortitude",
        "conditions": [{"metric": "saturn_sun_tilt_deg", "max": 5.0}],
        "requires": GEOMETRY, "area": "Constitution", "source": "Health palmistry.docx", "priority": 12,
        "meaning": (
            "The upright Saturn digit reflects balanced serotonin production, sound circadian rhythm, "
            "and resilient mental composure under isolation or stress."
        ),
    },
    {
        "feature": PalmFeature.MEDICAL_CONSTITUTION.value, "option": "med_optimal_ojas",
        "label": "Optimal Ojas & Constitutional Health Balance",
        "requires": GEOMETRY, "is_default": True, "area": "Constitution", "source": "Health palmistry.docx",
        "meaning": (
            "Harmonious circulation, balanced Agni (metabolic fire), and stable Tridoshic equilibrium, supporting long-term vitality."
        ),
    },

    # ======================================================================
    # 28. Kundli-Palm Planetary Synchronization (Graha-Mount Synthesis)
    # ======================================================================
    {
        "feature": PalmFeature.KUNDLI_PALM_SYNC.value, "option": "kundli_sync_high",
        "label": "High Astral-Physical Concordance (Kundli-Mount Harmony)",
        "conditions": [{"metric": "kundli_alignment_pct", "min": 85.0}],
        "requires": GEOMETRY, "area": "Destiny", "source": "Vedic Hasta Samudrika & Jyotish", "priority": 10,
        "meaning": (
            "Strong 90%+ correlation between the 9 Grahas in your Vedic Kundli and the 7 physical Mount elevations in your palm. "
            "Your physical palm lines faithfully execute the planetary strengths ordained in your natal birth chart."
        ),
    },
    {
        "feature": PalmFeature.KUNDLI_PALM_SYNC.value, "option": "kundli_sync_default",
        "label": "Planetary Resonance & Karmic Alignment",
        "requires": GEOMETRY, "is_default": True, "area": "Destiny", "source": "Vedic Hasta Samudrika & Jyotish",
        "meaning": (
            "Planetary energies maintain active resonance between your natal astrological chart and physical palm topography."
        ),
    },
]


PALM_RULES_SEED.extend(EXTRA_RULES)


def rule_count_by_feature() -> dict[str, int]:
    counts: dict[str, int] = {}
    for rule in PALM_RULES_SEED:
        counts[rule["feature"]] = counts.get(rule["feature"], 0) + 1
    return counts
