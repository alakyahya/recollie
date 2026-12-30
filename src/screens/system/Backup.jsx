import { say } from '../../lib/lang.js';
import React, { useRef, useState } from 'react';
import { api, post, sendFile } from '../../lib/api.js';
import { num } from '../../lib/format.js';
import { Button, Dialog, Field, useToast } from '../../ui/index.jsx';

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
