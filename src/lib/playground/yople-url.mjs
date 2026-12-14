// Only URL serialization is delegated to the generated client. The request
// controller owns consent, timeouts, credentials, response bounds and errors.
import * as generated from './generated/yople.ts';
export function yopleUrl(operation, request) {
  const name = 'get' + operation.id[0].toUpperCase() + operation.id.slice(1) + 'Url';
  const build = generated[name];
  if (typeof build !== 'function') throw new Error('Missing generated Yople operation');
  const args = operation.parameters.filter(p=>p.in==='path').map(p=>request.pathParams[p.name]);
  if (operation.parameters.some(p=>p.in==='query')) args.push(Object.fromEntries(request.query
    .filter(({name,value})=>value!=='' || name==='q').map(({name,value})=>[name,value])));
  return build(...args);
}
