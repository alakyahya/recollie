import React, { useId } from 'react';
import { dog } from './brand.js';
import { usePrefs } from './prefs.js';

export function Dog({ form, className = '' }) {
  const mask = useId();
  return <svg className={`dog ${className}`} data-form={form} viewBox="10 8 180 188" aria-hidden="true" dangerouslySetInnerHTML={{ __html: dog(form, mask.replace(/[^a-z0-9]/gi, '')) }} />;
}

/** The dog the person chose, and the name. The letters are drawn, so they need no font; the ball is the dot of the i. */
export function Brand() {
  const { dog: form } = usePrefs();
  return (
    <>
      <Dog form={form} className="brand-dog" />
      <svg className="brand-name" viewBox="0 0 448 118" aria-hidden="true">
        <g fill="none" stroke="currentColor" strokeWidth="17" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 105V45M12 74C12 56 22 46 38 46M62 75H120A30 30 0 1 0 110 97M194 54A30 30 0 1 0 194 96" />
          <circle cx="244" cy="75" r="30" />
          <path d="M299 105V14M326 105V14M353 105V46M378 75H436A30 30 0 1 0 426 97" />
        </g>
        <circle cx="353" cy="16" r="12" fill="currentColor" />
      </svg>
    </>
  );
}
