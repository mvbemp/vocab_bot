import { registerHooks } from 'node:module';
const fake = new URL('./fake-sdk.mjs', import.meta.url).href;
registerHooks({
  resolve(spec, ctx, next) {
    if (spec === 'sdk' || spec.startsWith('sdk/')) return { url: fake, shortCircuit: true };
    return next(spec, ctx);
  },
});
