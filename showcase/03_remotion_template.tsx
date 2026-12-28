// [발췌] storyboard.json → 9:16 영상 타임라인 — 원본: engine/src/ShortsTemplate.tsx, engine/src/Root.tsx
//
// 핵심 아이디어
// - 영상 전체 길이는 calculateMetadata에서 씬 durationSec 합으로 계산 (하드코딩 없음)
// - 씬마다 <Sequence>로 배치, mediaPath 확장자로 영상(.mp4)/이미지(.jpg) 자동 분기
// - 정지 이미지에는 Ken Burns(줌/팬) 모션을 줘서 슬라이드쇼 느낌을 줄임
// - 화면 3단 구성: TOP 제목(고정) / CENTER 요약 불릿 / BOTTOM 자막
import React from "react";
import {
  AbsoluteFill, Composition, Html5Video, Img, Sequence,
  interpolate, staticFile, useCurrentFrame, useVideoConfig,
} from "remotion";

export interface Scene {
  id: string;
  durationSec: number;
  caption: string;
  summaryPoints?: string[];
  mediaPath?: string;
  motion?: "zoom-in" | "zoom-out" | "pan-left" | "pan-right" | "none";
}
export interface StoryboardProps { episodeId: string; title?: string; fps: number; scenes: Scene[] }

// 1) Ken Burns: 프레임 진행률에 따라 scale / translateX 보간
function kenBurns(motion: Scene["motion"], frame: number, dur: number) {
  const clamp = { extrapolateRight: "clamp" } as const;
  switch (motion ?? "zoom-in") {
    case "zoom-in":   return { scale: interpolate(frame, [0, dur], [1, 1.12], clamp), x: 0 };
    case "zoom-out":  return { scale: interpolate(frame, [0, dur], [1.12, 1], clamp), x: 0 };
    case "pan-left":  return { scale: 1.1, x: interpolate(frame, [0, dur], [24, -24], clamp) };
    case "pan-right": return { scale: 1.1, x: interpolate(frame, [0, dur], [-24, 24], clamp) };
    default:          return { scale: 1, x: 0 };
  }
}

const Background: React.FC<{ scene: Scene; dur: number }> = ({ scene, dur }) => {
  const frame = useCurrentFrame();
  if (!scene.mediaPath) return null;
  const fill = { width: "100%", height: "100%", objectFit: "cover" } as const;
  // 2) 확장자로 Higgsfield 영상 / 나노바나나 이미지 자동 판별
  if (/\.(mp4|webm|mov)$/i.test(scene.mediaPath)) {
    return <Html5Video src={staticFile(scene.mediaPath)} muted loop style={fill} />;
  }
  const { scale, x } = kenBurns(scene.motion, frame, dur);
  return <Img src={staticFile(scene.mediaPath)} style={{ ...fill, transform: `scale(${scale}) translateX(${x}px)` }} />;
};

// 3) 씬을 누적 프레임 오프셋으로 순차 배치 (제목·요약·자막 레이어는 원본 참고)
export const ShortsTemplate: React.FC<StoryboardProps> = ({ scenes }) => {
  const { fps } = useVideoConfig();
  let from = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#0F172A" }}>
      {scenes.map((scene) => {
        const dur = Math.max(1, Math.round(scene.durationSec * fps));
        const start = from;
        from += dur;
        return (
          <Sequence key={scene.id} from={start} durationInFrames={dur}>
            <AbsoluteFill style={{ overflow: "hidden" }}><Background scene={scene} dur={dur} /></AbsoluteFill>
            {/* … TOP 제목 / CENTER summaryPoints / BOTTOM caption 레이어 … */}
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

// 4) 전체 길이 = 음성 동기화로 갱신된 durationSec 합
export const RemotionRoot: React.FC = () => (
  <Composition
    id="ShortsComp" component={ShortsTemplate}
    width={1080} height={1920} fps={30} durationInFrames={180}
    defaultProps={{ episodeId: "default", fps: 30, scenes: [] }}
    calculateMetadata={({ props }: { props: StoryboardProps }) => {
      const totalSec = props.scenes?.reduce((acc, s) => acc + s.durationSec, 0) || 6;
      return { durationInFrames: Math.max(1, Math.round(totalSec * (props.fps || 30))), fps: props.fps || 30 };
    }}
  />
);
