import React from 'react';
import { ball, lying, sitting } from '../lib/dog.js';
import { useMotion } from './prefs.js';

const face = { asks: { look: [3, 3], tilt: 7, tongue: false }, brings: { look: [2, 1], ears: 3, tongue: false }, sits: { look: [2, 0] } };

/** The dog, as it is doing right now: it sleeps while there is nothing to know, asks, brings something, or just sits there. */
export function Helper({ mood }) {
  const moving = useMotion();
  const drawn = mood === 'sleeps' ? lying() : sitting(face[mood]) + (mood === 'brings' ? ball : '');
  return <svg className="helper" data-mood={mood} data-moving={moving} viewBox={mood === 'sleeps' ? '0 30 460 222' : '18 10 196 310'} aria-hidden="true" dangerouslySetInnerHTML={{ __html: drawn }} />;
}
