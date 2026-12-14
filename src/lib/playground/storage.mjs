import { protect } from "./credentials.mjs";
import { check, LIMITS, size, string } from "./shared.mjs";

const key = "yople.playground.v1";
export const storageWarning = "Browser storage is unavailable. Changes will only last in this tab.";

// Imported documents are not persisted. A restored request remains fully
// editable even if the original description is no longer loaded.
export function standalone(request, imported = []) {
  if (request.source === "imported" && !imported.some(op => op.id === request.operationId))
    return {...request,source:"custom",operationId:""};
  return request;
}

export function readStorage(storage) {
  const raw = storage.getItem(key);
  if (raw === null) return null;
  check(size(raw) <= LIMITS.storageBytes);
  const data = JSON.parse(raw);
  check(data?.version === 1);
  function entries(list, limit) {
    check(Array.isArray(list) && list.length <= limit);
    return list.map(({id,name,request,at,status,durationMs}) => {
      check(string(id) && id.length <= 128 && string(name) && name.length <= 128 &&
        Number.isFinite(at) && (status === null || Number.isInteger(status)) &&
        (durationMs === null || Number.isFinite(durationMs)));
      return {id,name,request:standalone(protect(request).request),at,status,durationMs};
    });
  }
  return {request:standalone(protect(data.request).request),saved:entries(data.saved,LIMITS.saved),
    history:entries(data.history,LIMITS.history)};
}

export function persist(storage, {request,saved,history}) {
  // Discard the oldest history first. Never silently drop a saved request to
  // make room for a response or a transient draft.
  let raw;
  do {
    raw = JSON.stringify({version:1,request,saved,history});
    if (size(raw) <= LIMITS.storageBytes) {
      storage.setItem(key,raw);
      return history;
    }
    history = history.slice(0,-1);
  } while (history.length);
  raw = JSON.stringify({version:1,request,saved,history:[]});
  check(size(raw) <= LIMITS.storageBytes);
  storage.setItem(key,raw);
  return [];
}
