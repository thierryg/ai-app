// Le client officiel d'AG-UI pilote notre console. Il vérifie lui-même l'ordre et la forme de chaque événement.
//   npm install @ag-ui/client@1.0.7 zod@4   puis   CONSOLE_URL=http://127.0.0.1:8120 JETON=ana node client_officiel.mjs
import { HttpAgent } from '@ag-ui/client';

const { CONSOLE_URL: base = 'http://127.0.0.1:8120', JETON: jeton = 'ana' } = process.env;
const agent = new HttpAgent({ url: `${base}/agent`, headers: { Authorization: `Bearer ${jeton}` }, threadId: `o-${Date.now()}` });
const montrer = { onEvent: ({ event }) => { if (/^(RUN|STEP_STARTED|TOOL_CALL_(START|RESULT))/.test(event.type)) console.log('  ', event.type, event.stepName ?? event.toolCallName ?? event.content ?? event.outcome?.type ?? ''); } };

agent.addMessage({ id: 'u1', role: 'user', content: process.argv[2] ?? "Redémarrez l'API." });
console.log('demande');
await agent.runAgent({}, montrer);
const demandes = agent.pendingInterrupts;
console.log('à décider :', demandes.map((d) => d.message));
if (demandes.length) {
  await agent.runAgent({ resume: demandes.map((d) => ({ interruptId: d.id, status: 'resolved', payload: { approved: true, empreinte: d.metadata.empreinte } })) }, montrer);
}
console.log('messages  :', agent.messages.map((m) => m.role).join(', '), '| état :', JSON.stringify(agent.state));
