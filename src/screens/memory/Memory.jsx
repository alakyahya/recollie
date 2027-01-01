import { say } from '../../lib/lang.js';
import React from 'react';
import { ArrowLeft } from 'lucide-react';
import { Link, navigate } from '../../lib/router.js';
import { useQuery } from '../../lib/store.js';
import { at } from '../../lib/data.js';
import { Tabs } from '../../ui/index.jsx';
import { Inbox } from './Inbox.jsx';
import { Records } from './Records.jsx';
import { Told } from './Told.jsx';

export function Memory({ tab }) {
  const { data: overview } = useQuery(at.overview);
  const counts = overview?.counts || {};
  return (
    <div className="page">
      <header className="page-head">
        <div className="crumbs"><Link to="/hafiza"><ArrowLeft size={14} />{' '}{say('What your agents know')}</Link></div>
        <h1>{{ inbox: say('Questions for you'), records: say('All records'), told: say('What came by itself') }[tab]}</h1>
        {tab === 'told' && <p>{say('What Recollie handed to your agents without being asked, and whether it left a trace in their answers.')}</p>}
        {tab === 'records' && <p>{say('Records in force are given to your agents; drafts and questions are not.')}</p>}
      </header>
      <Tabs value={tab} label={say('Parts of the memory')} onChange={(v) => navigate({ inbox: '/hafiza/bekleyen', records: '/hafiza/kayitlar', told: '/hafiza/hatirlatma' }[v])} items={[
        { value: 'inbox', label: say('Questions'), count: counts.review },
        { value: 'records', label: say('Records'), count: counts.records },
        { value: 'told', label: say('By itself') },
      ]} />
      {tab === 'inbox' && <Inbox />}
      {tab === 'records' && <Records />}
      {tab === 'told' && <Told />}
    </div>
  );
}
