import { say } from '../../lib/lang.js';
import React, { useRef, useState } from 'react';
import { api, post, sendFile } from '../../lib/api.js';
import { at } from '../../lib/data.js';
import { useQuery } from '../../lib/store.js';
import { bytes, fromDayKey, longDate, num, relative } from '../../lib/format.js';
import { Button, ConfirmButton, Dialog, Field, useToast } from '../../ui/index.jsx';

const SHORTEST = 8;

/** The service reads new answers when it starts again; the page comes back with it. */
export async function comeBack(to) {
  for (let tries = 0; tries < 60; tries += 1) {
    await new Promise((resolve) => { setTimeout(resolve, 1000); });
    try { if (tries > 1 && await api('/api/health', { timeout: 2000 })) break; } catch { /* not there yet */ }
  }
  if (to) window.location.assign(to); else window.location.reload();
}

/** One file with the whole memory, locked with a password that only the person has. */
export function MakeBackup() {
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [password, setPassword] = useState('');
  const [again, setAgain] = useState('');
  const [busy, setBusy] = useState(false);
  const wrong = again && again !== password;
  const close = () => { setOpen(false); setPassword(''); setAgain(''); };
  async function make(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const { ticket, name } = await post('/api/v3/backup', { password }, { timeout: 600000 });
      const link = Object.assign(document.createElement('a'), { href: `/api/v3/backup/${ticket}`, download: name });
      link.click();
      toast(say('The backup is in your downloads: {name}', { name }));
      close();
    } catch (error) { toast(error.message, { tone: 'error' }); } finally { setBusy(false); }
  }
  return (
    <>
      <Button variant="primary" onClick={() => setOpen(true)}>{say('Make a backup')}</Button>
      <Dialog open={open} onClose={close} title={say('Lock the backup with a password')}
        footer={<><Button onClick={close}>{say('Cancel')}</Button><Button type="submit" form="backup" variant="primary" busy={busy} disabled={password.length < SHORTEST || again !== password}>{say('Make it')}</Button></>}>
        <form id="backup" className="dialog-body" onSubmit={make}>
          <p>{say('Your conversations and records go into one encrypted file. Nobody can open it without the password, and nobody can bring the password back: write it down.')}</p>
          <Field label={say('Password')} hint={say('At least {n} characters', { n: SHORTEST })}><input className="input" type="password" autoComplete="new-password" autoFocus value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
          <Field label={say('The same once more')} hint={wrong ? say('The two are not the same yet.') : ''}><input className="input" type="password" autoComplete="new-password" value={again} onChange={(e) => setAgain(e.target.value)} /></Field>
        </form>
      </Dialog>
    </>
  );
}

export function OpenBackup({ children, className = 'btn' }) {
  const toast = useToast();
  const picker = useRef(null);
  const [file, setFile] = useState(null);
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const close = () => { setFile(null); setPassword(''); };
  async function open(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const found = await sendFile('/api/v3/restore', file, { 'X-Recollie-Password': encodeURIComponent(password) });
      toast(say('{n} conversation[s] are back. Recollie starts again with them…', { n: num(found.conversations) }), { timeout: 60000 });
      await comeBack('/');
    } catch (error) { toast(error.message, { tone: 'error' }); setBusy(false); }
  }
  return (
    <>
      <button type="button" className={className} onClick={() => picker.current.click()}>{children || say('Open a backup')}</button>
      <input ref={picker} type="file" hidden accept=".recollie" onChange={(e) => { setFile(e.target.files[0] || null); e.target.value = ''; }} />
      <Dialog open={Boolean(file)} onClose={() => !busy && close()} title={say('Open this backup?')}
        footer={<><Button onClick={close} disabled={busy}>{say('Cancel')}</Button><Button type="submit" form="restore" variant="primary" busy={busy} disabled={!password}>{say('Open it')}</Button></>}>
        <form id="restore" className="dialog-body" onSubmit={open}>
          <p><strong>{file?.name}</strong></p>
          <p>{say('What is in the backup takes the place of what is here now. The present memory is put aside in the data folder, not deleted.')}</p>
          <Field label={say('Password of the backup')}><input className="input" type="password" autoComplete="off" autoFocus value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
        </form>
      </Dialog>
    </>
  );
}

/** A copy every day by itself, the last few kept, and the way back to one of them. */
export function DailyCopies() {
  const toast = useToast();
  const { data } = useQuery(at.copies);
  const [folder, setFolder] = useState(null);
  if (!data) return null;
  const attempt = async (work) => { try { return await work(); } catch (error) { toast(error.message, { tone: 'error' }); return null; } };
  const change = (chosen) => attempt(() => post(at.copies, chosen));
  const back = (name) => attempt(async () => {
    await post(`${at.copies}/back`, { name }, { timeout: 300000 });
    toast(say('Recollie starts again with the memory of that day…'), { timeout: 60000 });
    await comeBack('/');
  });
  return (
    <div className="stack">
      <label className="switch plain"><input type="checkbox" checked={data.on} onChange={() => change({ on: !data.on })} />
        <span><strong>{say('Make a copy every day by itself')}</strong><small>{data.made.length ? say('The last one is from {when}. {n} [copy is|copies are] kept.', { when: relative(data.made[0].at), n: num(data.made.length) }) : data.on ? say('The first one is made a few minutes after the start.') : say('There is no copy yet.')}</small></span></label>
      {data.error && <p className="wrong">{data.error}</p>}
      <details className="more">
        <summary>{say('How many, where, and back to one of them')}</summary>
        <div className="stack">
          <div className="setting"><strong>{say('How many are kept')}</strong>
            <select className="select" aria-label={say('How many are kept')} value={data.keep} onChange={(e) => change({ keep: Number(e.target.value) })}>{data.keeps.map((n) => <option key={n} value={n}>{say('The last {n}', { n })}</option>)}</select></div>
          <form className="stack" onSubmit={async (e) => { e.preventDefault(); if (await change({ folder })) { setFolder(null); toast(say('Saved')); } }}>
            <Field label={say('Folder')} hint={say('On another disk they also survive when this one breaks. They are not locked with a password, so choose a place only you can open.')}>
              <input className="input" spellCheck="false" value={folder ?? data.folder} placeholder={data.place} onChange={(e) => setFolder(e.target.value)} /></Field>
            {folder !== null && folder !== data.folder && <div className="go-on"><Button type="submit" variant="primary">{say('Save')}</Button><Button onClick={() => setFolder(null)}>{say('Cancel')}</Button></div>}
          </form>
          {data.made.length > 0 && <div className="rows">{data.made.map((one) => (
            <div key={one.name} className="setting"><span><strong>{longDate(fromDayKey(one.day))}</strong><small>{bytes(one.size)}</small></span>
              <ConfirmButton confirmLabel={say('Put the present memory aside and go back?')} onConfirm={() => back(one.name)}>{say('Go back to it')}</ConfirmButton></div>
          ))}</div>}
          <div><Button busy={data.running} onClick={() => attempt(async () => { await post(`${at.copies}/make`, undefined, { timeout: 600000 }); toast(say('The copy is made')); })}>{say('Make one now')}</Button></div>
        </div>
      </details>
    </div>
  );
}
