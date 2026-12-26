export interface V15CameraPreset {
  movement: string;
  start_scale: number;
  end_scale: number;
  start_x_pct: number;
  end_x_pct: number;
  start_y_pct: number;
  end_y_pct: number;
  parallax_strength: number;
  focus_rack: boolean;
  description?: string;
}

export interface V15ShotSpec {
  shotId: string;
  chapterId: string;
  durationSeconds: number;
  durationInFrames: number;
  imageFile: string;
  cameraAngle: string;
  cameraMovement: string;
  cameraPreset: V15CameraPreset;
  lighting: string;
  emotionalContext: string;
  animationProvider: string;
  transitionType: string;
  propInteraction?: string;
  characterInteraction?: string;
  fxMode: string;
}

export interface V15PrototypeProps {
  [key: string]: unknown;
  projectId: string;
  title: string;
  fps: number;
  width: number;
  height: number;
  totalDurationInFrames: number;
  contentLabel: string;
  shots: V15ShotSpec[];
}

export interface V15SingleSceneProps {
  [key: string]: unknown;
  fps: number;
  width: number;
  height: number;
  contentLabel: string;
  shot: V15ShotSpec;
}
