import React from "react";
import {
  AbsoluteFill,
  Img,
  Html5Video,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export interface Scene {
  id: string;
  durationSec: number;
  narration: string;
  caption: string; // 하단(BOTTOM) 자막
  summaryPoints?: string[]; // 중앙 살짝 위 투명 텍스트 요약
  mediaPath?: string; // .mp4(Higgsfield) 또는 .jpg(나노바나나 3) 자동 판별
  motion?: "zoom-in" | "zoom-out" | "pan-left" | "pan-right" | "none";
}

export interface StoryboardProps {
  episodeId: string;
  title?: string; // 상단(TOP) 고정 영상 제목
  fps: number;
  scenes: Scene[];
}

const SceneView: React.FC<{
  title?: string;
  scene: Scene;
  durationInFrames: number;
}> = ({ title, scene, durationInFrames }) => {
  const frame = useCurrentFrame();

  // 이미지용 Ken Burns 모션 계산 (영상일 때는 원본 모션 유지)
  const motion = scene.motion ?? "zoom-in";
  let scale = 1;
  let translateX = 0;

  if (motion === "zoom-in") {
    scale = interpolate(frame, [0, durationInFrames], [1, 1.12], {
      extrapolateRight: "clamp",
    });
  } else if (motion === "zoom-out") {
    scale = interpolate(frame, [0, durationInFrames], [1.12, 1], {
      extrapolateRight: "clamp",
    });
  } else if (motion === "pan-left") {
    scale = 1.1;
    translateX = interpolate(frame, [0, durationInFrames], [24, -24], {
      extrapolateRight: "clamp",
    });
  } else if (motion === "pan-right") {
    scale = 1.1;
    translateX = interpolate(frame, [0, durationInFrames], [-24, 24], {
      extrapolateRight: "clamp",
    });
  }

  // 씬 전환 페이드인 & 텍스트 부드러운 상승 모션
  const sceneOpacity = interpolate(frame, [0, 8], [0, 1], {
    extrapolateRight: "clamp",
  });
  const textSlideY = interpolate(frame, [0, 10], [14, 0], {
    extrapolateRight: "clamp",
  });

  const hasSummary = Boolean(
    scene.summaryPoints && scene.summaryPoints.length > 0
  );
  const isVideo = Boolean(
    scene.mediaPath && /\.(mp4|webm|mov)$/i.test(scene.mediaPath)
  );

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#0F172A",
        fontFamily:
          "'Pretendard', 'Noto Sans KR', 'Malgun Gothic', sans-serif",
      }}
    >
      {/* 0. 전체 배경 레이어: .mp4 영상 / .jpg 이미지 자동 분기 */}
      <AbsoluteFill style={{ overflow: "hidden", opacity: sceneOpacity }}>
        {scene.mediaPath &&
          (isVideo ? (
            <Html5Video
              src={staticFile(scene.mediaPath)}
              muted
              loop
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
              }}
            />
          ) : (
            <Img
              src={staticFile(scene.mediaPath)}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                transform: `scale(${scale}) translateX(${translateX}px)`,
              }}
            />
          ))}
      </AbsoluteFill>

      {/* 제목·캡션 가독성용 상·하단 그라데이션 */}
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(0, 0, 0, 0.56) 0%, rgba(0, 0, 0, 0) 26%, rgba(0, 0, 0, 0) 72%, rgba(0, 0, 0, 0.68) 100%)",
        }}
      />

      {/* 전경 레이어: 상단 제목 / 중앙 살짝 위 투명 요약 / 하단 자막 */}
      <AbsoluteFill
        style={{
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          alignItems: "center",
          padding: "115px 52px 240px 52px",
          boxSizing: "border-box",
        }}
      >
        {/* 1. 상단 TOP: 영상 제목 고정 */}
        <div
          style={{
            width: "100%",
            minHeight: 160,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            textAlign: "center",
          }}
        >
          {title && (
            <div
              style={{
                color: "#FACC15",
                fontSize: 64,
                fontWeight: 900,
                lineHeight: 1.25,
                whiteSpace: "pre-line",
                wordBreak: "keep-all",
                textShadow:
                  "0 4px 18px rgba(0, 0, 0, 0.85), 0 0 8px rgba(0, 0, 0, 0.6)",
              }}
            >
              {title}
            </div>
          )}
        </div>

        {/* 2. 중간에서 살짝 위: 투명 배경 텍스트 요약 */}
        <div
          style={{
            width: "100%",
            flex: 1,
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            alignItems: "center",
            paddingBottom: 220,
            opacity: sceneOpacity,
          }}
        >
          {hasSummary && (
            <div
              style={{
                width: "94%",
                backgroundColor: "transparent",
                display: "flex",
                flexDirection: "column",
                gap: 20,
                transform: `translateY(${textSlideY}px)`,
              }}
            >
              {scene.summaryPoints!.map((point, idx) => (
                <div
                  key={idx}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 16,
                    color: "#FFFFFF",
                    fontSize: 38,
                    fontWeight: 900,
                    lineHeight: 1.35,
                    wordBreak: "keep-all",
                    WebkitTextStroke: "5px rgba(15, 23, 42, 0.65)",
                    paintOrder: "stroke fill",
                    textShadow:
                      "0 4px 14px rgba(0, 0, 0, 0.75), 0 1px 4px rgba(0, 0, 0, 0.9)",
                  }}
                >
                  <span
                    style={{
                      minWidth: 40,
                      height: 40,
                      borderRadius: 12,
                      background:
                        "linear-gradient(135deg, #0EA5E9 0%, #10B981 100%)",
                      border: "2px solid rgba(255, 255, 255, 0.9)",
                      color: "#FFFFFF",
                      fontSize: 23,
                      fontWeight: 900,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      boxShadow: "0 4px 12px rgba(0, 0, 0, 0.4)",
                      WebkitTextStroke: "0px",
                      textShadow: "none",
                      flexShrink: 0,
                    }}
                  >
                    {idx + 1}
                  </span>
                  <span>{point}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* 3. 하단 BOTTOM: 씬별 핵심 캡션(자막) */}
        <div
          style={{
            width: "100%",
            minHeight: 170,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            textAlign: "center",
            opacity: sceneOpacity,
          }}
        >
          <div
            style={{
              backgroundColor: "rgba(0, 0, 0, 0.72)",
              border: "1px solid rgba(255, 255, 255, 0.18)",
              borderRadius: 20,
              padding: "18px 34px",
              color: "#FFFFFF",
              fontSize: 48,
              fontWeight: 800,
              lineHeight: 1.35,
              whiteSpace: "pre-line",
              wordBreak: "keep-all",
              textShadow: "0 4px 12px rgba(0, 0, 0, 0.8)",
            }}
          >
            {scene.caption}
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const ShortsTemplate: React.FC<StoryboardProps> = ({
  title,
  scenes,
}) => {
  const { fps } = useVideoConfig();
  let currentFrame = 0;

  return (
    <AbsoluteFill style={{ backgroundColor: "#0F172A" }}>
      {scenes.map((scene) => {
        const durationInFrames = Math.max(
          1,
          Math.round(scene.durationSec * fps)
        );
        const from = currentFrame;
        currentFrame += durationInFrames;

        return (
          <Sequence
            key={scene.id}
            from={from}
            durationInFrames={durationInFrames}
          >
            <SceneView
              title={title}
              scene={scene}
              durationInFrames={durationInFrames}
            />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};