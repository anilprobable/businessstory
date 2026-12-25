# BusinessStory AI Studio — V1.0.2

A separate, low-cost documentary production project, independent of MarketSense India.

## What works now
- Evidence pack and source-linked 75-second Nokia pilot storyboard, with an episode-specific character registry.
- Offline Python CLI to validate evidence references, scene timing, visual rights status and generate a review package.
- Antigravity instructions for the next development stages.
- Automated unit tests.

This is a preproduction foundation, NOT a finished video renderer or autonomous fact checker. Sources are manually researched; human editorial approval is required. No AI calls, paid APIs, remote upload, or publishing occur in V1.0.

## Windows quick start

From PowerShell:

```powershell
git clone -b dev https://github.com/anilprobable/businessstory.git
cd businessstory
python -m unittest discover -s tests -v
python studio.py doctor
python studio.py prepare episodes/nokia_pilot.json --out output/nokia
```

If already cloned, run `git fetch origin` and `git switch dev` (or `git switch --track origin/dev` if needed).

Inspect `output/nokia/review.md` and `output/nokia/timeline.json`. The review status is PREPRODUCTION_ONLY. Planned scene timings are estimates, not measured audio timings.

Open the repository folder in Antigravity. Read AGENTS.md and docs/NEXT_PHASE.md. Ask Antigravity to implement only V1.1 and run tests; require review before V1.2. Never paste API keys into an agent prompt or commit them.

## Character policy
Each documentary defines its own cast from the story, locations, historical period and roles. There is no permanent host. Use off-screen narration and cast-driven cinematic 2D scenes; preserve identity within an episode, not across unrelated episodes. Reuse rigs and animation libraries, not character identities. Fictional composite characters must be labeled as illustrative recreations; never invent historical dialogue or present synthetic footage as archival evidence.

## Approved visual direction — cinematic 2D storytelling
Original illustrated characters, expressive acting, animated multi-plane environments, dramatic lighting, cinematic camera movement and emotional beats. Use layered 2D artwork, independent body/face parts, smooth eased motion and parallax. Every scene carries a camera, lighting, environment motion, character action and emotional beat plan. Remotion is the primary compositor; Blender's 2D tools are optional. No mandatory 3D character modeling or heavy generative video models. Avoid static slideshows, repetitive puppet gestures, or an animated host reading text.

## Production roadmap
1. V1.0: evidence/storyboard contract and review.
2. V1.1: story-driven character casting, original layered 2D character assets, reusable 2D animation rig and voice audition (no robotic fallback).
3. V1.2: Remotion cinematic templates, scene-based audio/timing, local FFmpeg assembly.
4. V1.3: verified 60–90 second pilot MP4.
5. V1.4: 10–15 minute documentary.
6. V2.0: scheduled production, human approval before upload.

No heavy AI video models are required. Optional generative clips may be used only with explicit approval and budget. All third-party assets require permission or applicable licenses. 
