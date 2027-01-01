import { say } from '../lib/lang.js';
import React from 'react';
import { Link } from '../lib/router.js';
import { head, INK, line } from '../lib/dog.js';
import { edge } from './brand.js';

/** Beside the script, wherever that is: the example stands in a folder of its own. */
const sign = (id) => new URL(`agents/${id}.svg`, import.meta.url).href;
const paw = (x) => `<path fill="#fff" stroke="${INK}" stroke-width="5" d="M${x - 21} 196v-15a21 19 0 0 1 42 0v15a21 14 0 0 1-42 0Z"/><path ${line} stroke-width="4" d="M${x - 7} 192v10M${x + 7} 192v10"/>`;

/** The agents Recollie listens to: the dog holds a board with their signs. */
export function Pack({ agents }) {
  const told = say('{n} agent[s] connected', { n: agents.length });
  return (
    <Link to="/sistem" className="pack" aria-label={`${told}: ${agents.map((a) => a.name).join(', ')}`}>
      <svg className="dog pack-dog" data-form="classic" viewBox="-30 10 260 200" aria-hidden="true" dangerouslySetInnerHTML={{ __html: edge + head({ look: [0, 3.5], tongue: false }) }} />
      <span className="pack-board">
        <span className="pack-signs">{agents.map((a) => <i key={a.id} title={a.name}><img src={sign(a.id)} alt="" /></i>)}</span>
        <span className="pack-count">{told}</span>
      </span>
      <svg className="pack-paws" viewBox="-30 160 260 56" aria-hidden="true" dangerouslySetInnerHTML={{ __html: paw(8) + paw(192) }} />
    </Link>
  );
}
