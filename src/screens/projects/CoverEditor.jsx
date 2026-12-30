import { say } from '../../lib/lang.js';
import React, { useRef, useState } from 'react';
import { ImagePlus, Paintbrush } from 'lucide-react';
import { useQuery, setQueryData } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { post, sendFile } from '../../lib/api.js';
import { Link } from '../../lib/router.js';
import { bytes } from '../../lib/format.js';
import { Button, Dialog, Field, useToast } from '../../ui/index.jsx';
import { Cover } from './Cover.jsx';

const LARGEST = 30e6;

/** The words on a cover, and the picture under them: made of the name, drawn by the chosen assistant, or the person's own. */
export function CoverEditor({ project, onClose }) {
  const toast = useToast();
  const file = useRef(null);
  const { data } = useQuery(at.covers);
  const cover = data?.covers[project.id] || { kind: 'usual', words: '', named: true };
  const [words, setWords] = useState(cover.words);
  const [named, setNamed] = useState(cover.named);
  const [wish, setWish] = useState('');
  const [busy, setBusy] = useState('');
  const address = `${at.covers}/${project.id}`;
  async function attempt(name, work, done) {
    setBusy(name);
    try {
      const result = await work();
      setQueryData(at.covers, () => ({ covers: result.covers, artist: result.artist }));
      done?.(result);
    } catch (error) { toast(error.message, { tone: 'error' }); } finally { setBusy(''); }
  }
  const save = () => attempt('save', () => post(address, { words, named }), () => { toast(say('The cover was saved')); onClose(); });
  const draw = () => attempt('draw', () => post(`${address}/draw`, { named, wish }));
  const away = () => attempt('away', () => post(address, { kind: 'usual' }));
  function pick(event) {
    const chosen = event.target.files?.[0];
    event.target.value = '';
    if (!chosen) return;
    if (chosen.size > LARGEST) { toast(say('A picture may have up to 30 MB.'), { tone: 'error' }); return; }
    attempt('picture', () => sendFile(`${address}/picture`, chosen), ({ before, after }) => toast(say('Added. {before} became {after}.', { before: bytes(before), after: bytes(after) })));
  }
  return (
    <Dialog open onClose={onClose} title={say('Cover of {title}', { title: project.title })} className="cover-dialog"
      footer={<><Button variant="quiet" onClick={onClose}>{say('Cancel')}</Button><Button variant="primary" busy={busy === 'save'} onClick={save}>{say('Save')}</Button></>}>
      <div className="dialog-body">
        <Cover project={project} cover={{ ...cover, words, named }} />
        <Field label={say('What stands on it')} hint={say('Two lines at most. Leave it empty for the name of the project.')}>
          <textarea className="input" rows={2} maxLength={60} value={words} placeholder={project.title} onChange={(e) => setWords(e.target.value)} />
        </Field>
        <label className="cover-named"><input type="checkbox" checked={named} onChange={(e) => setNamed(e.target.checked)} />{say('Write it on a drawing or a picture, too')}</label>
        <section className="cover-part">
          <h3>{say('Have a cover drawn')}</h3>
          {data?.artist ? (
            <>
              <p className="muted">{say('{name} draws one for this project alone. It takes a few minutes, and you can close this window.', { name: data.artist })}</p>
              <input className="input" value={wish} maxLength={500} placeholder={say('What do you want to see? You can leave this empty.')} aria-label={say('What do you want to see? You can leave this empty.')} onChange={(e) => setWish(e.target.value)} />
              <div className="go-on"><Button icon={Paintbrush} busy={busy === 'draw' || cover.drawing} onClick={draw}>{cover.drawing ? say('It is being drawn') : say('Draw a cover')}</Button></div>
            </>
          ) : <p className="muted">{say('Nobody is chosen for drawing. {link}', { link: <Link to="/ayarlar" className="link" onClick={onClose}>{say('Choose somebody in the settings')}</Link> })}</p>}
          {cover.error && <p className="cover-error" role="alert">{say('The last drawing did not work: {error}', { error: cover.error })}</p>}
        </section>
        <section className="cover-part">
          <h3>{say('Your own picture')}</h3>
          <p className="muted">{say('It is made small and kept on this computer. Your file stays as it is.')}</p>
          <div className="go-on">
            <Button icon={ImagePlus} busy={busy === 'picture'} onClick={() => file.current?.click()}>{say('Choose a picture')}</Button>
            {cover.url && <Button variant="quiet" busy={busy === 'away'} onClick={away}>{say('Back to the usual cover')}</Button>}
          </div>
          <input ref={file} type="file" accept="image/png,image/jpeg,image/webp,image/gif" hidden onChange={pick} />
        </section>
      </div>
    </Dialog>
  );
}
