import React from 'react';
import { Composition } from 'remotion';
import { FPS } from './linea.ts';
import { LINEA, Video } from './Video';

export const Root: React.FC = () => (
  <Composition id="DamasEspanolas" component={Video} durationInFrames={LINEA.duracion} fps={FPS} width={1920} height={1080} />
);
