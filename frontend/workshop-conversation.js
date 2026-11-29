/* Compatibility entry for old imports. Build conversations now use the
   owner-scoped /api/chat workbench flow; this module never opens a legacy lab
   or retains a second, browser-only confirmation state. Stored projects are
   unaffected and remain in their existing storage. */
export function reset(){}
export async function command(){return null;}
