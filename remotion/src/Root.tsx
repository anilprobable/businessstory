import React from "react";
import { Composition, Still } from "remotion";
import {
  AnimatedBusinessTimeline,
  BusinessTimelineProps,
  VerifiedEvidenceCard,
  VerifiedEvidenceCardProps,
} from "./engine/BusinessVisuals";
import {
  DocumentaryChapterComposition,
  DocumentaryChapterProps,
} from "./scenes/DocumentaryChapterEngine";
import { ExpressionSheetPreview } from "./scenes/ExpressionSheetPreview";
import {
  Shot01WideEstablishingMill,
  Shot02ObjectCloseupGrindstone,
  Shot03MediumMillWorkerAction,
  Shot04CloseupMillWorker,
  Shot05ObjectCloseupHandsetLab,
  Shot06MediumMobileEngineerSuspense,
  ShotProps,
} from "./scenes/NokiaCinematicShots";
import { NokiaOriginAudition } from "./scenes/NokiaOriginAudition";
import { NokiaThumbnail, ThumbnailProps } from "./scenes/NokiaThumbnail";
import { AuditionSceneProps } from "./types";
import { V15CinematicPrototype60s, V15CinematicSingleScene } from "./v15/V15CinematicPrototype";
import { V15PrototypeProps, V15SingleSceneProps } from "./v15/types";

const DEFAULT_AUDITION_PROPS: AuditionSceneProps = {
  episodeTitle: "Nokia: Phone empire se network business tak",
  sceneId: "origin",
  fps: 30,
  width: 1920,
  height: 1080,
  durationInFrames: 390,
  durationSeconds: 13.0,
  narrationOffsetSeconds: 1.2,
  narrationDurationSeconds: 10.0,
  recreationLabel: "Illustrative recreation",
  eraTitle: "1865",
  locationSubtitle: "Nokia Wood Pulp Mill · Finland",
  direction: {
    camera: "Wide establishing shot, then slow push toward the worker",
    lighting: "Warm window light through dusty air, soft shadows",
    environment_motion: "Moving mill machinery, drifting dust and foreground/midground parallax",
    character_action: "Worker turns toward the machinery and adjusts a tool with a natural eased gesture",
    emotional_beat: "Curiosity about the origins of industry",
  },
  character: {
    id: "mill_worker",
    continuityId: "nokia_phone_empire_se_network_bu__mill_worker__default",
    role: "Mill worker",
    period: "1860s Finland",
    palette: {
      skin_base: "#D9A986",
      skin_shadow: "#AE7957",
      hair_beard: "#5C4030",
      shirt: "#DDD2BE",
      waistcoat: "#4E4537",
      apron: "#6D472D",
      cap: "#3B3732",
      accent_brass: "#C99A52",
      ink_outline: "#231914",
    },
  },
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="NokiaOriginAudition"
        component={NokiaOriginAudition}
        durationInFrames={DEFAULT_AUDITION_PROPS.durationInFrames}
        fps={DEFAULT_AUDITION_PROPS.fps}
        width={DEFAULT_AUDITION_PROPS.width}
        height={DEFAULT_AUDITION_PROPS.height}
        defaultProps={DEFAULT_AUDITION_PROPS}
        calculateMetadata={({ props }) => ({
          durationInFrames: props.durationInFrames ?? DEFAULT_AUDITION_PROPS.durationInFrames,
          fps: props.fps ?? 30,
          width: props.width ?? 1920,
          height: props.height ?? 1080,
        })}
      />

      <Still
        id="MillWorkerExpressionSheet"
        component={ExpressionSheetPreview}
        width={1920}
        height={1080}
        defaultProps={{
          characterId: "mill_worker",
          role: "Mill worker",
          period: "1860s Finland",
          continuityId: DEFAULT_AUDITION_PROPS.character.continuityId,
          palette: DEFAULT_AUDITION_PROPS.character.palette,
        }}
      />

      {(
        [
          ["Shot01WideEstablishingMill", Shot01WideEstablishingMill, 210],
          ["Shot02ObjectCloseupGrindstone", Shot02ObjectCloseupGrindstone, 195],
          ["Shot03MediumMillWorkerAction", Shot03MediumMillWorkerAction, 225],
          ["Shot04CloseupMillWorker", Shot04CloseupMillWorker, 195],
          ["Shot05ObjectCloseupHandsetLab", Shot05ObjectCloseupHandsetLab, 225],
          ["Shot06MediumMobileEngineerSuspense", Shot06MediumMobileEngineerSuspense, 240],
        ] as Array<[string, React.FC<ShotProps>, number]>
      ).map(([id, Comp, defaultFrames]) => (
        <Composition
          key={id}
          id={id}
          component={Comp}
          durationInFrames={defaultFrames}
          fps={30}
          width={1920}
          height={1080}
          defaultProps={{
            durationInFrames: defaultFrames,
            fps: 30,
            recreationLabel: "Illustrative recreation",
          }}
          calculateMetadata={({ props }) => ({
            durationInFrames: props.durationInFrames ?? defaultFrames,
            fps: props.fps ?? 30,
            width: 1920,
            height: 1080,
          })}
        />
      ))}
      <Still
        id="NokiaThumbnail"
        component={NokiaThumbnail}
        width={1280}
        height={720}
        defaultProps={
          {
            headlineTop: "Paper Mill Se",
            headlineAccent: "Mobile Empire Tak",
            subline: "Nokia ki 150 saal ki asli kahani",
          } satisfies ThumbnailProps
        }
      />

      <Composition
        id="AnimatedBusinessTimeline"
        component={AnimatedBusinessTimeline}
        durationInFrames={210}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={
          {
            title: "Nokia: 150 Years of Reinvention",
            subtitle: "From Nordic forestry to global mobile devices and telecom networks",
            milestones: [
              { year: "1865", label: "Wood Pulp Mill", sublabel: "Tampere / Nokianvirta", highlight: true },
              { year: "1967", label: "Nokia Corp.", sublabel: "Paper, Rubber & Cable Merger" },
              { year: "1990s", label: "GSM & Mobile Boom", sublabel: "Global Phone Leadership", highlight: true },
              { year: "2014", label: "Handset Sale", sublabel: "Devices sold to Microsoft" },
              { year: "2016+", label: "Networks & Bell Labs", sublabel: "Alcatel-Lucent & 5G Infra", highlight: true },
            ],
            sourceFooter: "Nokia Form 20-F 2015, Annual Reports 2016 & 2021, Nokia Newsroom",
            fps: 30,
            durationInFrames: 210,
          } satisfies BusinessTimelineProps
        }
      />

      <Composition
        id="VerifiedEvidenceCard"
        component={VerifiedEvidenceCard}
        durationInFrames={180}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={
          {
            dateLabel: "April 2014",
            headline: "Nokia completes sale of Devices & Services business to Microsoft",
            summary:
              "Nokia exited consumer mobile handset manufacturing while retaining its telecom network infrastructure, mapping, and patent licensing divisions.",
            sourceTitle: "Nokia completes sale of substantially all of its Devices & Services business to Microsoft",
            sourcePublisher: "Nokia Newsroom",
            fps: 30,
            durationInFrames: 180,
          } satisfies VerifiedEvidenceCardProps
        }
      />
      <Composition
        id="DocumentaryChapter"
        component={DocumentaryChapterComposition}
        durationInFrames={300}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={
          {
            chapterId: "ch1_empire",
            chapterTitle: "The Mobile Phone Empire",
            chapterNumber: 1,
            fps: 30,
            durationInFrames: 300,
            shots: [
              {
                id: "default_hook",
                template: "nostalgia_hook",
                durationInFrames: 300,
                label: "Illustrative recreation",
                paletteMode: "mill_1865",
                headline: "The Mobile Phone Empire",
                subheadline: "Paper mill se mobile empire tak ka safar",
              },
            ],
          } satisfies DocumentaryChapterProps
        }
        calculateMetadata={({ props }) => ({
          durationInFrames: props.durationInFrames ?? 300,
          fps: props.fps ?? 30,
          width: 1920,
          height: 1080,
        })}
      />

      <Composition
        id="V15CinematicPrototype60s"
        component={V15CinematicPrototype60s}
        durationInFrames={1800}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={
          {
            projectId: "v15_proto_rohan_manufacturing",
            title: "Small-Town Workshop — First Breakthrough",
            fps: 30,
            width: 1920,
            height: 1080,
            totalDurationInFrames: 1800,
            contentLabel: "Illustrative fictional business story",
            shots: [],
          } satisfies V15PrototypeProps
        }
        calculateMetadata={({ props }) => ({
          durationInFrames: props.totalDurationInFrames ?? 1800,
          fps: props.fps ?? 30,
          width: props.width ?? 1920,
          height: props.height ?? 1080,
        })}
      />

      <Composition
        id="V15CinematicSingleScene"
        component={V15CinematicSingleScene}
        durationInFrames={210}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={
          {
            fps: 30,
            width: 1920,
            height: 1080,
            contentLabel: "Illustrative fictional business story",
            shot: {
              shotId: "s01_morning_town",
              chapterId: "ch01_beginnings",
              durationSeconds: 7,
              durationInFrames: 210,
              imageFile: "v15_prototype/scene_01_morning_town.jpg",
              cameraAngle: "wide_establishing",
              cameraMovement: "slow_pan",
              cameraPreset: {
                movement: "slow_pan",
                start_scale: 1.12,
                end_scale: 1.14,
                start_x_pct: -3.5,
                end_x_pct: 3.5,
                start_y_pct: 0,
                end_y_pct: -0.4,
                parallax_strength: 1.35,
                focus_rack: false,
              },
              lighting: "Golden sunrise",
              emotionalContext: "Hopeful beginnings",
              animationProvider: "engine_a_layered_25d",
              transitionType: "fade_from_black",
              fxMode: "s01_morning_town",
            },
          } satisfies V15SingleSceneProps
        }
        calculateMetadata={({ props }) => ({
          durationInFrames: props.shot?.durationInFrames ?? 210,
          fps: props.fps ?? 30,
          width: props.width ?? 1920,
          height: props.height ?? 1080,
        })}
      />
    </>
  );
};
