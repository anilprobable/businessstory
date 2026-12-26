"""Activity-Based Business Model Visualization Planner (Section 12).

Explains business mechanics through real operational activities rather than text-heavy
slides or fabricated quantitative charts. Explicitly flags hypothetical financial walkthroughs.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

SUPPORTED_BUSINESS_MECHANICS: tuple[str, ...] = (
    "suppliers",
    "raw_materials",
    "manufacturing",
    "operating_expenses",
    "inventory",
    "distribution",
    "customer_purchases",
    "revenue",
    "profit_mechanisms",
    "franchising",
    "subscription_models",
    "digital_platforms",
    "supply_chains",
    "expansion_strategy",
    "market_competition",
)


@dataclass
class BusinessActivityBeat:
    mechanic: str
    visual_activity: str
    environment_id: str
    props_in_action: list[str]
    educational_takeaway: str
    is_hypothetical_example: bool = False
    verified_source_note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def plan_business_model_visuals(
    industry: str,
    mechanics: list[str] | None = None,
    is_fictional_or_hypothetical: bool = True,
) -> list[BusinessActivityBeat]:
    """Generate real-activity visual beats explaining how a business creates and captures value."""
    selected = mechanics or [
        "raw_materials",
        "manufacturing",
        "operating_expenses",
        "customer_purchases",
        "profit_mechanisms",
    ]
    beats: list[BusinessActivityBeat] = []
    activity_map = {
        "suppliers": ("Supplier unloading raw stock at shop entrance", ["Metal rods", "Delivery invoice"], "Reliable supplier terms protect production uptime."),
        "raw_materials": ("Inspecting raw brass & steel rods stacked by the bench", ["Steel rods", "Vernier caliper"], "Raw material quality directly determines scrap rate and unit cost."),
        "manufacturing": ("Precision lathe turning & quality-jig machining", ["Benchtop lathe", "Precision jig"], "Process standardization improves quality while lowering per-unit labor time."),
        "operating_expenses": ("Reviewing electricity bills, rent, and ledger costs under desk lamp", ["Ledger book", "Utility bills", "Calculator"], "Fixed costs like power and rent must be covered before true profit begins."),
        "inventory": ("Organizing uniform inspected components in labeled workshop trays", ["Inspection trays", "Finished bushings"], "Controlled inventory prevents cash from getting trapped on shelves."),
        "distribution": ("Packing bulk order cartons onto local transport carrier", ["Shipping cartons", "Dispatch clipboard"], "Repeat distributor orders unlock predictable factory utilization."),
        "customer_purchases": ("Industrial buyer inspecting finished finish and signing purchase order", ["Sample box", "Stamped order sheet"], "Solving a buyer's reliability pain point earns repeat business without heavy discounting."),
        "revenue": ("First commercial order flowing into workshop operations", ["Purchase order", "Order book"], "Revenue grows when unit quality turns a trial sample into recurring volume."),
        "profit_mechanisms": ("Balancing raw material cost, machine uptime, and fair wholesale pricing", ["Production ledger", "Finished batch"], "Profit comes from disciplined unit economics, not just top-line sales."),
    }
    for mech in selected:
        if mech not in SUPPORTED_BUSINESS_MECHANICS:
            raise ValueError(f"Unsupported business mechanic: {mech}")
        vis, props, takeaway = activity_map.get(
            mech,
            (f"Real-world operational activity demonstrating {mech.replace('_', ' ')} in {industry}", ["Operational props"], f"Visualizes {mech.replace('_', ' ')} through concrete business action."),
        )
        beats.append(
            BusinessActivityBeat(
                mechanic=mech,
                visual_activity=vis,
                environment_id="env_manufacturing_workshop_interior",
                props_in_action=props,
                educational_takeaway=takeaway,
                is_hypothetical_example=is_fictional_or_hypothetical,
                verified_source_note=(
                    "Illustrative / hypothetical business model example (no invented audited figures)."
                    if is_fictional_or_hypothetical
                    else "Requires verified company filing citation before publishing quantitative metrics."
                ),
            )
        )
    return beats
