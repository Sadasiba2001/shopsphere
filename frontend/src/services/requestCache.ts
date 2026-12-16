interface CachedRequest {
  promise: Promise<unknown>
  expiresAt: number
}

const cachedRequests = new Map<string, CachedRequest>()

export function cachedRequest<T>(key: string, load: () => Promise<T>, ttlMs: number): Promise<T> {
  const now = Date.now()
  const cached = cachedRequests.get(key)
  if (cached && cached.expiresAt > now) {
    return cached.promise as Promise<T>
  }
  const promise = load()
  cachedRequests.set(key, { promise, expiresAt: now + ttlMs })
  promise.catch(() => {
    if (cachedRequests.get(key)?.promise === promise) {
      cachedRequests.delete(key)
    }
  })
  return promise
}

export function clearRequestCache(): void {
  cachedRequests.clear()
}
