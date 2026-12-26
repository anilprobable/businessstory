"""AI Visual Director — Converts Any Screenplay into a Shot-by-Shot Cinematic Storyboard (Section 7).

Produces 4–8 second shots with all 21 required cinematic attributes and routes each
shot across Hybrid Engines A (Layered 2.5D ~60%), B (Rigged 2D ~30%), and
C (Selective AI I2V ~10%, falling back gracefully to Engine A/B on CPU-only hardware).
"""
from __future__ import annotations

from typing import Any

from engine.v15.schemas import (
    CharacterBibleEntry,
    SceneBible,
    StoryboardShot,
)


def allocate_hybrid_provider(
    shot_index: int,
    has_character_action: bool,
    is_hero_motion: bool,
    allow_i2v: bool = False,
) -> str:
    """Allocate Engine A (~60%), Engine B (~30%), or Engine C (~10% when GPU allows)."""
    if is_hero_motion and allow_i2v:
        return "engine_c_ai_i2v"
    if has_character_action and (shot_index % 3 == 1 or shot_index in {2, 4, 6}):
        return "engine_b_rigged_2d"
    return "engine_a_layered_25d"


def build_prototype_60s_storyboard(
    characters: list[CharacterBibleEntry],
    scene_bible: SceneBible,
    allow_i2v: bool = False,
) -> list[StoryboardShot]:
    """Build the 8-scene, exact 60.0-second original small-town Indian entrepreneur prototype storyboard."""
    rohan = characters[0]
    vikram = characters[1]
    arjun = characters[2]

    rohan_work_cloth = rohan.clothing
    rohan_meet_cloth = "Clean pressed olive-grey cotton shirt, charcoal trousers, wristwatch (no apron)"
    vikram_cloth = vikram.clothing
    arjun_cloth = arjun.clothing

    shots = [
        StoryboardShot(
            shot_id="s01_morning_town",
            chapter_id="ch01_beginnings",
            narration_segment="सुबह की पहली रोशनी में एक छोटे भारतीय कस्बे की गली जाग रही है — और उसी कोने में एक छोटे-से workshop से शुरू होती है एक बड़ी जिद की कहानी।",
            duration_seconds=7.0,
            scene_description="Cinematic golden-hour establishing shot of a small Indian industrial town lane at morning; cyclists, pedestrians, roadside tea steam, and Rohan's small painted-shutter manufacturing workshop opening for the day.",
            location="Small-Town Indian Industrial Lane at Dawn",
            environment_id="env_smalltown_morning_street",
            characters_involved=[rohan.character_id],
            character_actions="Rohan stands by his newly opened workshop shutter, rolling up his sleeves and looking out with quiet determination.",
            emotional_context="Warm hopeful beginnings and grounded ambition",
            facial_expressions={rohan.character_id: "determined"},
            clothing={rohan.character_id: rohan_work_cloth},
            historical_period="Contemporary India (2020s)",
            background_details="Warm morning mist over brick shopfronts, neem trees, parked bicycles, distant auto-rickshaw and waking local market.",
            props=["Painted corrugated workshop shutter", "Roadside chai kettle", "Bicycles", "Small hand-painted signboard"],
            lighting_conditions="Warm golden sunrise rim light cutting through soft morning haze with long gentle street shadows",
            camera_angle="wide_establishing",
            camera_movement="slow_pan",
            environmental_movement="Drifting morning mist, warm volumetric sunbeams, subtle street depth parallax, rising tea steam.",
            animation_provider=allocate_hybrid_provider(1, False, True, allow_i2v),
            transition_type="fade_from_black",
            source_references=["Original fictional illustrative business story — BusinessStory V1.5 prototype"],
            content_label="Illustrative fictional story",
            prop_interaction="Opening workshop shutter & rolling shirt sleeves",
        ),
        StoryboardShot(
            shot_id="s02_workshop_craft",
            chapter_id="ch01_beginnings",
            narration_segment="बड़े कारखाने नहीं, महँगी मशीनें नहीं — बस एक पुराना lathe, सटीक औज़ार और हाथों के हुनर पर पूरा भरोसा।",
            duration_seconds=8.0,
            scene_description="Medium tracking shot inside the sunlit manufacturing workshop as Rohan leans over the benchtop lathe, measuring a steel bushing with a vernier caliper and adjusting the carriage wheel.",
            location="Small Metal Precision Manufacturing Workshop",
            environment_id="env_manufacturing_workshop_interior",
            characters_involved=[rohan.character_id],
            character_actions="Natural head tilt examining steel component, articulated right hand tightening vernier caliper, steady shoulder breathing.",
            emotional_context="Focused craftsmanship and hands-on pride",
            facial_expressions={rohan.character_id: "thoughtful"},
            clothing={rohan.character_id: rohan_work_cloth},
            historical_period="Contemporary India (2020s)",
            background_details="Tool pegboard, stacked brass/steel raw rods, oil cans, dusty morning shafts through high iron window.",
            props=["Benchtop metal lathe", "Vernier caliper", "Machined steel bushing", "Oil can", "Wrenches"],
            lighting_conditions="Directional sunlit window shafts catching workshop dust motes and gleaming steel highlights",
            camera_angle="medium_shot",
            camera_movement="tracking_shot",
            environmental_movement="Rotating lathe chuck highlight, floating illuminated dust motes, gentle foreground tool parallax.",
            animation_provider="engine_b_rigged_2d",
            transition_type="cross_dissolve",
            source_references=["Original fictional illustrative business story"],
            content_label="Illustrative fictional story",
            prop_interaction="Rohan measuring machined steel component with vernier caliper on the lathe",
        ),
        StoryboardShot(
            shot_id="s03_financial_pressure",
            chapter_id="ch02_struggles",
            narration_segment="लेकिन असली परीक्षा तब शुरू हुई जब महीने के आखिर में बिजली का बिल, कच्चे माल का खर्च और खाली order book एक साथ सामने खड़े थे।",
            duration_seconds=7.0,
            scene_description="Intimate low-key close-up of Rohan at his corner wooden desk at dusk, reviewing a red-bound ledger and raw-material invoices under a warm tungsten lamp with visible worry.",
            location="Corner Accounts & Ledger Desk (Dusk/Evening)",
            environment_id="env_workshop_expense_desk",
            characters_involved=[rohan.character_id],
            character_actions="Slow tired head drop, hand turning invoice pages and tapping calculator keys, blinking with furrowed worried brow.",
            emotional_context="Financial stress, quiet vulnerability, and determination not to quit",
            facial_expressions={rohan.character_id: "worried"},
            clothing={rohan.character_id: rohan_work_cloth},
            historical_period="Contemporary India (2020s)",
            background_details="Dim shadowed workshop shelving behind him, stacked bills, wall calendar, half-drunk steel tea tumbler.",
            props=["Red bahi-khata ledger", "Electricity & steel invoices", "Pocket calculator", "Ballpoint pen", "Desk lamp"],
            lighting_conditions="Intimate moody Rembrandt tungsten desk lamp light contrasted against cool evening slate shadows",
            camera_angle="close_up",
            camera_movement="push_in",
            environmental_movement="Subtle warm tungsten lamp flicker, drifting dust particles in lamp cone, gentle shadow depth.",
            animation_provider="engine_b_rigged_2d",
            transition_type="cross_dissolve",
            source_references=["Original fictional illustrative business story"],
            content_label="Illustrative fictional story",
            prop_interaction="Hand reviewing financial ledger entries and tapping calculator",
        ),
        StoryboardShot(
            shot_id="s04_customer_pitch",
            chapter_id="ch03_opportunity",
            narration_segment="हार मानने के बजाय वह खुद बाजार में उतरा — एक बड़े industrial buyer के सामने अपना sample और अपनी गुणवत्ता का वादा लेकर।",
            duration_seconds=8.0,
            scene_description="Over-the-shoulder medium two-shot in distributor Vikram Mehta's bright showroom counter; Rohan gestures earnestly while presenting a precision sample box as Vikram listens with measured scrutiny.",
            location="Industrial Distributor's Showroom & Sample Counter",
            environment_id="env_buyer_meeting_office",
            characters_involved=[rohan.character_id, vikram.character_id],
            character_actions="Rohan opens sample box and gestures naturally explaining tolerances; Vikram leans forward slightly, nodding thoughtfully.",
            emotional_context="High-stakes persuasion, earnest professionalism, and cautious evaluation",
            facial_expressions={rohan.character_id: "determined", vikram.character_id: "thoughtful"},
            clothing={rohan.character_id: rohan_meet_cloth, vikram.character_id: vikram_cloth},
            historical_period="Contemporary India (2020s)",
            background_details="Organized wooden spare-parts display shelves, street daylight through glass storefront, technical catalogs.",
            props=["Velvet-lined sample box", "Machined precision component", "Technical specification sheet", "Leather portfolio"],
            lighting_conditions="Clean bright natural daylight through showroom windows with warm interior bounce",
            camera_angle="over_the_shoulder",
            camera_movement="layered_parallax",
            environmental_movement="Subtle outdoor street bokeh movement through showroom window, depth parallax between foreground shoulder and counter.",
            animation_provider="engine_b_rigged_2d",
            transition_type="cross_dissolve",
            source_references=["Original fictional illustrative business story"],
            content_label="Illustrative fictional story",
            prop_interaction="Presenting machined sample box & technical spec sheet on counter",
            character_interaction="Rohan pitching directly to industrial distributor Vikram Mehta",
        ),
        StoryboardShot(
            shot_id="s05_process_upgrade",
            chapter_id="ch04_breakthrough",
            narration_segment="वापस लौटकर उसने प्रक्रिया बदली — नया jig, सटीक alignment और हर piece पर दोहरी quality जांच।",
            duration_seconds=8.0,
            scene_description="Dynamic low-angle medium-closeup inside the workshop showing Rohan operating an upgraded precision jig on the lathe with bright warm sparks flying and crisp metal shavings curling off.",
            location="Small Metal Precision Manufacturing Workshop",
            environment_id="env_manufacturing_workshop_interior",
            characters_involved=[rohan.character_id],
            character_actions="Both hands guiding precision feed wheel steadily, intense laser focus, subtle torso lean with machine rhythm.",
            emotional_context="Relentless engineering focus and breakthrough momentum",
            facial_expressions={rohan.character_id: "determined"},
            clothing={rohan.character_id: rohan_work_cloth},
            historical_period="Contemporary India (2020s)",
            background_details="Bright glowing machining sparks, clean organized tray of uniform brass-steel components, pillar drill and jigs.",
            props=["Upgraded lathe jig", "Glowing machined cylinder", "Protective safety glasses", "Uniform inspection tray"],
            lighting_conditions="Dramatic orange spark illumination dancing across face and steel surfaces against cool workshop steel tones",
            camera_angle="low_angle",
            camera_movement="tilt",
            environmental_movement="Animated glowing orange spark bursts, rotating chuck shimmer, rising heat wisps.",
            animation_provider=allocate_hybrid_provider(5, True, True, allow_i2v),
            transition_type="dip_to_warm_light",
            source_references=["Original fictional illustrative business story"],
            content_label="Illustrative fictional story",
            prop_interaction="Operating precision lathe jig with glowing cutting sparks",
        ),
        StoryboardShot(
            shot_id="s06_product_inspection",
            chapter_id="ch04_breakthrough",
            narration_segment="जब ग्राहक ने तैयार पुर्जे को हाथ में लेकर परखा, तो उसकी बारीकी और finish ने हर शक को खत्म कर दिया।",
            duration_seconds=7.0,
            scene_description="Close-up / reaction shot of buyer Vikram Mehta lifting the gleaming finished precision part up to the light, turning it between his fingers, his skeptical expression shifting into an impressed smile while Rohan watches.",
            location="Industrial Distributor's Showroom & Sample Counter",
            environment_id="env_buyer_meeting_office",
            characters_involved=[vikram.character_id, rohan.character_id],
            character_actions="Vikram rotates the gleaming metal component in his hands and looks up with an approving smile; Rohan exhales in hopeful anticipation.",
            emotional_context="Suspense breaking into earned respect and validation",
            facial_expressions={vikram.character_id: "happy", rohan.character_id: "surprised"},
            clothing={vikram.character_id: vikram_cloth, rohan.character_id: rohan_meet_cloth},
            historical_period="Contemporary India (2020s)",
            background_details="Soft shallow-depth showroom shelves catching warm sunlit reflections off the polished steel surface.",
            props=["Finished precision machined brass-steel component", "Micrometer gauge", "Showroom counter"],
            lighting_conditions="Warm crisp key light highlighting metallic glint on the finished part and expressive eyes",
            camera_angle="extreme_close_up",
            camera_movement="focus_transition",
            environmental_movement="Metallic specular glint sweep across finished component, soft rack-focus bokeh shift.",
            animation_provider="engine_b_rigged_2d",
            transition_type="cross_dissolve",
            source_references=["Original fictional illustrative business story"],
            content_label="Illustrative fictional story",
            prop_interaction="Customer Vikram Mehta holding and turning the finished precision metal component",
            character_interaction="Vikram's approving reaction shared directly with Rohan",
        ),
        StoryboardShot(
            shot_id="s07_first_order",
            chapter_id="ch05_success",
            narration_segment="और फिर मिला वह पहला बड़ा order — जो सिर्फ एक कागज़ नहीं, महीनों के संघर्ष और भरोसे की पहली जीत थी।",
            duration_seconds=8.0,
            scene_description="Emotional golden-hour medium close-up of Rohan holding the officially stamped first commercial purchase order sheet in his workshop, his worried tension melting into deep relief and quiet confidence.",
            location="Small Metal Precision Manufacturing Workshop",
            environment_id="env_manufacturing_workshop_interior",
            characters_involved=[rohan.character_id],
            character_actions="Rohan holds the stamped purchase order gently with both hands, looks down then lifts his gaze toward the sunlit workshop with a proud, relieved smile.",
            emotional_context="Deep emotional relief, earned confidence, and quiet triumph",
            facial_expressions={rohan.character_id: "confident"},
            clothing={rohan.character_id: rohan_meet_cloth},
            historical_period="Contemporary India (2020s)",
            background_details="Warm golden late-afternoon sun streaming through open workshop doors onto neatly stacked finished component crates.",
            props=["Stamped first purchase order sheet", "Pen", "Neatly stacked sample crates"],
            lighting_conditions="Rich golden-hour backlight halo with warm sunlit face fill",
            camera_angle="medium_shot",
            camera_movement="push_in",
            environmental_movement="Golden sunlight beams drifting across workshop air, gentle celebratory dust shimmer.",
            animation_provider="engine_a_layered_25d",
            transition_type="dip_to_warm_light",
            source_references=["Original fictional illustrative business story"],
            content_label="Illustrative fictional story",
            prop_interaction="Holding and reading the stamped first commercial purchase order",
        ),
        StoryboardShot(
            shot_id="s08_thriving_workshop",
            chapter_id="ch05_success",
            narration_segment="आज वही छोटा-सा workshop पूरे जोश से चल रहा है — क्योंकि जब गुणवत्ता और हिम्मत मिलती है, तो छोटा कस्बा भी बड़ा व्यापार खड़ा कर देता है।",
            duration_seconds=7.0,
            scene_description="Sweeping wide cinematic pull-out across the thriving, brightly lit workshop: Rohan and technician Arjun coordinate packed shipping cartons while two machines run smoothly and golden sunlight fills the busy shop.",
            location="Small Metal Precision Manufacturing Workshop",
            environment_id="env_manufacturing_workshop_interior",
            characters_involved=[rohan.character_id, arjun.character_id],
            character_actions="Rohan checks a dispatch clipboard alongside machinist Arjun packing finished boxes while workshop machinery hums actively.",
            emotional_context="Energetic growth, teamwork, and inspiring entrepreneurial momentum",
            facial_expressions={rohan.character_id: "excited", arjun.character_id: "happy"},
            clothing={rohan.character_id: rohan_work_cloth, arjun.character_id: arjun_cloth},
            historical_period="Contemporary India (2020s)",
            background_details="Active lathe & drill press stations, stacked labeled delivery crates, bright sunlit doorway opening onto the bustling small town.",
            props=["Dispatch clipboard", "Packed shipping cartons", "Precision parts trays", "Two active workstations"],
            lighting_conditions="Vibrant sunlit golden industrial daylight with lively warm atmosphere",
            camera_angle="high_angle",
            camera_movement="pull_out",
            environmental_movement="Layered 2.5D depth pull-out, subtle workshop sparks, sunlit dust motes, warm closing cinematic fade.",
            animation_provider="engine_a_layered_25d",
            transition_type="fade_to_black",
            source_references=["Original fictional illustrative business story"],
            content_label="Illustrative fictional story",
            prop_interaction="Checking dispatch clipboard & packing outgoing customer crates",
            character_interaction="Rohan and technician Arjun coordinating active workshop fulfillment",
        ),
    ]
    return shots


def direct_any_screenplay_to_storyboard(
    chapters: list[dict[str, Any]],
    characters: list[CharacterBibleEntry],
    scene_bible: SceneBible,
    allow_i2v: bool = False,
) -> list[StoryboardShot]:
    """Convert any business documentary screenplay into a 4–8s shot-by-shot V1.5 storyboard."""
    shots: list[StoryboardShot] = []
    angles = ("wide_establishing", "medium_shot", "close_up", "over_the_shoulder", "low_angle", "high_angle")
    moves = ("slow_pan", "tracking_shot", "push_in", "layered_parallax", "tilt", "pull_out")
    transitions = ("cross_dissolve", "dip_to_warm_light", "match_cut")

    idx = 0
    for ch in chapters:
        ch_id = ch.get("id", f"ch_{idx + 1}")
        text = str(ch.get("narration_display", "")).strip()
        target_sec = float(ch.get("target_seconds", 60))
        num_shots = max(2, int(round(target_sec / 6.5)))
        dur_each = round(target_sec / num_shots, 2)
        sentences = [s.strip() for s in text.replace("।", "।|").split("|") if s.strip()] or [text]

        for local_i in range(num_shots):
            idx += 1
            env = scene_bible.environments[(idx - 1) % len(scene_bible.environments)]
            main_char = characters[0]
            involved = [main_char.character_id]
            if local_i % 3 == 2 and len(characters) > 1:
                involved.append(characters[1].character_id)

            seg = sentences[local_i % len(sentences)]
            shots.append(
                StoryboardShot(
                    shot_id=f"{ch_id}_sh{local_i + 1:02d}",
                    chapter_id=ch_id,
                    narration_segment=seg,
                    duration_seconds=max(4.0, min(8.0, dur_each)),
                    scene_description=f"{env.name}: visual storytelling sequence illustrating {ch.get('title', ch_id)}.",
                    location=env.name,
                    environment_id=env.environment_id,
                    characters_involved=involved,
                    character_actions="Natural gestures, attentive posture, and authentic business environment action.",
                    emotional_context=ch.get("emotional_direction") or "Engaging cinematic business storytelling",
                    facial_expressions={cid: "determined" if local_i % 2 == 0 else "thoughtful" for cid in involved},
                    clothing={cid: next(c.clothing for c in characters if c.character_id == cid) for cid in involved},
                    historical_period=env.historical_period,
                    background_details=env.atmosphere,
                    props=list(env.props[:3]),
                    lighting_conditions=env.atmosphere,
                    camera_angle=angles[(idx - 1) % len(angles)],
                    camera_movement=moves[(idx - 1) % len(moves)],
                    environmental_movement="Layered 2.5D depth parallax, subtle ambient light & atmospheric motion.",
                    animation_provider=allocate_hybrid_provider(idx, True, local_i == 0, allow_i2v),
                    transition_type=transitions[idx % len(transitions)],
                    source_references=list(ch.get("claim_ids", [])),
                )
            )
    return shots
