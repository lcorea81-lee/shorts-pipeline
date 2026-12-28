import React from 'react';
import { Composition } from 'remotion';
import { ShortsTemplate, StoryboardProps } from './ShortsTemplate';

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="ShortsComp"
      component={ShortsTemplate}
      durationInFrames={180}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={{
        episodeId: 'default',
        fps: 30,
        scenes: [{ id: 's1', durationSec: 6, narration: '', caption: '기본 테스트 화면' }],
      }}
      calculateMetadata={({ props }: { props: StoryboardProps }) => {
        const totalSec = props.scenes?.reduce((acc, s) => acc + s.durationSec, 0) || 6;
        return {
          durationInFrames: Math.max(1, Math.round(totalSec * (props.fps || 30))),
          fps: props.fps || 30,
        };
      }}
    />
  );
};