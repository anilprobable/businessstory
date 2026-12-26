"""Story-Specific AI Environment Engine & Scene Bible Builder (Section 9).

Generates historically and geographically authentic business environments with realistic
props, furniture, machinery, multi-camera view specs, and Scene Bible continuity rules.
"""
from __future__ import annotations

from engine.v15.schemas import (
    SUPPORTED_ENVIRONMENT_TYPES,
    SceneBible,
    SceneEnvironmentSpec,
)


def build_scene_bible(
    project_id: str,
    topic_prompt: str,
    industry: str,
    geography: str = "Small-town North India",
    historical_period: str = "Contemporary India (2020s)",
) -> SceneBible:
    """Create a cohesive, story-specific Scene Bible avoiding generic dark/empty backgrounds."""
    low = f"{topic_prompt} {industry}".lower()

    if any(k in low for k in ("manufacturing", "workshop", "factory", "small-town", "small town", "metal")):
        envs = [
            SceneEnvironmentSpec(
                environment_id="env_smalltown_morning_street",
                name="Small-Town Indian Industrial Lane at Dawn",
                environment_type="indian_city",
                historical_period=historical_period,
                geography=geography,
                atmosphere="Warm golden morning sunlight cutting through soft mist, waking roadside shops and local commuters",
                lighting_palette={"key": "#F6C270", "fill": "#6B8CA6", "shadow": "#242D3C"},
                props=["Painted corrugated workshop shutter", "Parked commuter bicycles & auto-rickshaw", "Roadside chai kettle", "Utility poles & neem trees"],
                machinery_or_furniture=["Rolled-up metal workshop shutter", "Small painted brick storefront"],
                business_activities=["Shopkeepers opening shutters", "Cyclists and pedestrians heading to work", "Morning tea steam rising"],
                camera_views=["wide_establishing", "street_tracking", "workshop_entrance_push"],
            ),
            SceneEnvironmentSpec(
                environment_id="env_manufacturing_workshop_interior",
                name="Small Metal Precision Manufacturing Workshop",
                environment_type="small_manufacturing_workshop",
                historical_period=historical_period,
                geography=geography,
                atmosphere="Sunlit dusty industrial interior with authentic worn concrete floor, steel shelving, and warm practical lamp highlights",
                lighting_palette={"key": "#E8A85C", "fill": "#4C6478", "shadow": "#1B2129"},
                props=["Vernier calipers", "Micrometers", "Steel rods & brass bushings", "Oil cans", "Tool pegboard", "Blueprints & quality trays"],
                machinery_or_furniture=["Benchtop belt-driven metal lathe", "Vertical pillar drill press", "Heavy steel workbench with vise"],
                business_activities=["Precision lathe turning", "Component measurement", "Sparks flying during deburring", "Quality batch stacking"],
                camera_views=["medium_workbench", "macro_lathe_closeup", "wide_workshop_operating"],
            ),
            SceneEnvironmentSpec(
                environment_id="env_workshop_expense_desk",
                name="Corner Accounts & Ledger Desk (Dusk/Evening)",
                environment_type="corporate_office",
                historical_period=historical_period,
                geography=geography,
                atmosphere="Quiet intimate late-evening lighting under a single warm tungsten desk lamp casting deep shadows across bills and ledger books",
                lighting_palette={"key": "#F2B05E", "fill": "#2F4258", "shadow": "#10161F"},
                props=["Red-bound Indian bahi-khata ledger", "Electricity & raw-material invoices", "Old pocket calculator", "Half-finished steel tea tumbler", "Ballpoint pen"],
                machinery_or_furniture=["Weathered wooden desk", "Metal folding chair", "Wall calendar & stacked files"],
                business_activities=["Tallying monthly workshop expenses", "Reviewing unpaid bills & raw material costs"],
                camera_views=["intimate_closeup", "over_desk_high_angle"],
            ),
            SceneEnvironmentSpec(
                environment_id="env_buyer_meeting_office",
                name="Industrial Distributor's Showroom & Sample Counter",
                environment_type="retail_store",
                historical_period=historical_period,
                geography=geography,
                atmosphere="Crisp bright daytime interior with wooden sample shelves, glass display counter, and warm conversational daylight from street windows",
                lighting_palette={"key": "#F4DEC0", "fill": "#5D7890", "shadow": "#242A33"},
                props=["Machined precision sample components in velvet-lined box", "Technical spec sheet", "Brass inspection gauge", "Stamped purchase order pad"],
                machinery_or_furniture=["Polished wooden counter", "Spare-parts display shelves", "Two visitor chairs"],
                business_activities=["Live product pitch", "Hands-on tactile component quality inspection", "Order confirmation handshake"],
                camera_views=["medium_two_shot", "over_the_shoulder_pitch", "reaction_closeup"],
            ),
        ]
    else:
        envs = [
            SceneEnvironmentSpec(
                environment_id="env_origin_location",
                name=f"{industry.title()} Founding Setting",
                environment_type="street",
                historical_period=historical_period,
                geography=geography,
                atmosphere="Warm grounded morning light establishing authentic local scale and business energy",
                lighting_palette={"key": "#F0BA6B", "fill": "#5E7B96", "shadow": "#1D2430"},
                props=["Local signage", "Customer activity", "Delivery crates"],
                machinery_or_furniture=["Operating counter", "Workstation"],
                business_activities=["Opening operations", "Serving early customers"],
            ),
            SceneEnvironmentSpec(
                environment_id="env_operations_floor",
                name=f"{industry.title()} Core Operations Floor",
                environment_type="warehouse",
                historical_period=historical_period,
                geography=geography,
                atmosphere="Focused natural and practical work lighting emphasizing real business activity",
                lighting_palette={"key": "#E6B67A", "fill": "#475E75", "shadow": "#18202B"},
                props=["Inventory trays", "Quality checklists", "Packaging"],
                machinery_or_furniture=["Production racks", "Packing bench"],
                business_activities=["Fulfillment", "Quality control", "Cost optimization"],
            ),
            SceneEnvironmentSpec(
                environment_id="env_decision_boardroom",
                name="Strategic Review & Decision Room",
                environment_type="boardroom",
                historical_period=historical_period,
                geography=geography,
                atmosphere="Balanced dramatic side lighting framing pivotal business choices",
                lighting_palette={"key": "#E8B064", "fill": "#3B526E", "shadow": "#121923"},
                props=["Financial ledger", "Market map", "Product prototypes"],
                machinery_or_furniture=["Conference table", "Glass window overlooking city"],
                business_activities=["Evaluating trade-offs", "Reviewing expansion strategy"],
            ),
        ]

    for env in envs:
        if env.environment_type not in SUPPORTED_ENVIRONMENT_TYPES:
            raise ValueError(f"Unsupported environment_type: {env.environment_type}")

    return SceneBible(
        project_id=project_id,
        color_script={
            "beginnings": "Warm golden morning amber & soft dust haze",
            "struggles": "Low-key moody tungsten desk lamp vs cool evening slate shadows",
            "decisions": "Balanced daylight window key light with crisp mid-tones",
            "breakthrough": "Bright glowing sparks, clean daylight reflection & golden-hour relief",
            "growth": "Rich sunlit energetic workshop warmth",
        },
        environments=envs,
        continuity_rules=[
            "Maintain consistent architectural layout, wall patina, and machinery placement across all workshop shots.",
            "Keep lighting direction matched to time-of-day progression (dawn -> morning -> evening stress -> next-day pitch -> golden-hour triumph).",
            "Never substitute generic dark gradient slides or empty rooms for real story environments.",
        ],
    )
