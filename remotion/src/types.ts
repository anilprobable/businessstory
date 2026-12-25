export interface CharacterPalette {
  skin_base: string;
  skin_shadow: string;
  hair_beard: string;
  shirt: string;
  waistcoat: string;
  apron: string;
  cap: string;
  accent_brass: string;
  ink_outline: string;
}

export interface CharacterConfig {
  id: string;
  continuityId: string;
  role: string;
  period: string;
  palette: CharacterPalette;
}

export interface SceneDirection {
  camera: string;
  lighting: string;
  environment_motion: string;
  character_action: string;
  emotional_beat: string;
}

export interface WordBoundary {
  type: string;
  offset_seconds: number;
  duration_seconds: number;
  text: string;
}

export type AuditionSceneProps = {
  episodeTitle: string;
  sceneId: string;
  fps: number;
  width: number;
  height: number;
  durationInFrames: number;
  durationSeconds: number;
  narrationOffsetSeconds: number;
  narrationDurationSeconds: number;
  recreationLabel: string;
  eraTitle: string;
  locationSubtitle: string;
  direction: SceneDirection;
  character: CharacterConfig;
  wordBoundaries?: WordBoundary[];
};

export interface FacialExpressionState {
  browLeftAngle: number;
  browRightAngle: number;
  browLift: number;
  eyeGazeX: number;
  eyeGazeY: number;
  eyeOpenness: number;
  mouthCurve: number;
  mouthWidth: number;
  headTiltDeg: number;
  headTurn: number; // -1 (left 3/4) to +1 (right 3/4)
}

export interface CharacterPoseState {
  rootX: number;
  rootY: number;
  bodyLeanDeg: number;
  breathPhase: number;
  shoulderLift: number;
  leftUpperArmDeg: number;
  leftForearmDeg: number;
  leftHandDeg: number;
  rightUpperArmDeg: number;
  rightForearmDeg: number;
  rightHandDeg: number;
  apronSwayDeg: number;
  expression: FacialExpressionState;
}
