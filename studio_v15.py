"""BusinessStory AI Studio V1.5 CLI — Hardware Assessment, Storyboard & 60s Prototype Renderer.

Zero Gemini TTS quota consumed. Zero paid APIs enabled. Does not modify Nokia V1.3.1
or Streamlit V1.4.1 branches.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from engine.v15.hardware import inspect_hardware_and_environment
from engine.v15.models_catalog import MODEL_AND_TOOL_CATALOG, recommend_minimum_stack
from engine.v15.prototype_builder import prepare_prototype_project, render_and_validate_v15_prototype
from engine.v15.streamlit_bridge import get_streamlit_v15_capabilities


def main() -> int:
    parser = argparse.ArgumentParser(description="BusinessStory AI Studio V1.5 Cinematic 2D Engine CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("assess", help="Inspect hardware, installed tools, and recommended minimum stack")
    sub.add_parser("bridge-schema", help="Print JSON integration contract for Streamlit Creator Dashboard")

    prep = sub.add_parser("prepare-prototype", help="Prepare isolated Character Bible, Scene Bible & 8-shot storyboard")
    prep.add_argument("--assets", type=Path, default=Path("docs/v15_prototype"))
    prep.add_argument("--out-root", type=Path, default=None)

    rend = sub.add_parser("render-prototype", help="Render 8 scene previews + 60s 1080p30 MP4 & run FFprobe QC")
    rend.add_argument("--assets", type=Path, default=Path("docs/v15_prototype"))
    rend.add_argument("--out-root", type=Path, default=None)
    rend.add_argument("--backend", choices=["auto", "ffmpeg", "remotion"], default="auto")
    rend.add_argument("--skip-individual-scenes", action="store_true")

    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parent

    if args.command == "assess":
        hw = inspect_hardware_and_environment(repo_root)
        print(
            json.dumps(
                {
                    "hardware": hw.to_dict(),
                    "minimum_stack": recommend_minimum_stack(hw.execution_profile),
                    "evaluated_models": [m.to_dict() for m in MODEL_AND_TOOL_CATALOG],
                },
                indent=2,
            )
        )
        return 0

    if args.command == "bridge-schema":
        print(json.dumps(get_streamlit_v15_capabilities(), indent=2))
        return 0

    if args.command == "prepare-prototype":
        bundle = prepare_prototype_project(repo_root, args.assets, output_root=args.out_root)
        print(
            json.dumps(
                {
                    "project_dir": str(bundle["store"].project_dir),
                    "continuity_qc": bundle["continuity_qc"],
                    "saved_paths": bundle["saved_paths"],
                },
                indent=2,
            )
        )
        return 0 if bundle["continuity_qc"]["passed"] else 1

    if args.command == "render-prototype":
        report = render_and_validate_v15_prototype(
            repo_root=repo_root,
            assets_source_dir=args.assets,
            output_root=args.out_root,
            render_individual_scenes=not args.skip_individual_scenes,
            backend=args.backend,
        )
        print(json.dumps(report, indent=2))
        return 0 if report["all_passed"] else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
