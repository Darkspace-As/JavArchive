/** History contains only an allowlisted top-level view, not IDs or search terms. */
export function readView<T extends string>(state:unknown, allowed:readonly T[]):T {
  const value=state&&typeof state==='object'&&'javarchiveView' in state?state.javarchiveView:undefined
  return allowed.find(v=>v===value)??allowed[0]
}
export function writeView(history:Pick<History,'pushState'|'replaceState'>,view:string,replace=false){
  const data={javarchiveView:view}
  if(replace)history.replaceState(data,'')
  else history.pushState(data,'')
}
