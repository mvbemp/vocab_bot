// Bir martalik sozlash: buyruqlar ro'yxati va Mini App tugmasi.
// npx tgcloud run tasks/setup '{ webapp_url: "https://app<id>.tgcloud.ai/" }'
import { api, kv, cache } from 'sdk';
import { T } from '../lib/texts.js';

export default async function (input) {
  await api.setMyCommands({ commands: T.COMMANDS.map(([command, description]) => ({ command, description })) });
  if (input.webapp_url) {
    const url = String(input.webapp_url);
    await kv.set('webapp_url', url);
    await cache.delete('webapp_url');
    await api.setChatMenuButton({ menu_button: { type: 'web_app', text: T.WEBAPP_BUTTON, web_app: { url } } });
  }
  console.log('setup tayyor', { webapp_url: input.webapp_url || null });
}
