// A tab-local reauthentication marker, never a password or session token.
export const LOCK_KEY = 'javarchive-reauth-required-v1'
export const AUTO_LOCK_KEY = 'javarchive-auto-lock-v1'
type StorageAccess = () => Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>

export function requiresReauth(storage: StorageAccess): boolean {
  try { return storage().getItem(LOCK_KEY) !== null }
  catch { return true } // fail closed on a reload when storage is unavailable
}

export function markReauth(storage: StorageAccess, required: boolean): boolean {
  try {
    if (required) storage().setItem(LOCK_KEY, '1')
    else storage().removeItem(LOCK_KEY)
    return true
  } catch { return false }
}

export function autoLockEnabled(value: string): boolean {
  return value === 'on'
}
