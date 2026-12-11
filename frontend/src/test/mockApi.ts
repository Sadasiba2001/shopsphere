import { vi } from 'vitest'

export interface RecordedRequest {
  method: string
  path: string
  query: URLSearchParams
  body: unknown
}

interface Reply {
  status?: number
  message?: string
  data?: unknown
  errors?: Record<string, unknown>
}

type Handler = Reply | ((request: RecordedRequest) => Reply)

function readBody(body: BodyInit | null | undefined): unknown {
  return typeof body === 'string' ? JSON.parse(body) : (body ?? undefined)
}

export function mockApi(routes: Record<string, Handler>) {
  const requests: RecordedRequest[] = []
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input), 'http://localhost')
    const request: RecordedRequest = {
      method: init?.method ?? 'GET',
      path: url.pathname.replace(/^\/api/, ''),
      query: url.searchParams,
      body: readBody(init?.body),
    }
    requests.push(request)
    const handler = routes[`${request.method} ${request.path}`] ?? {
      status: 404,
      message: `No mock for ${request.method} ${request.path}`,
    }
    const reply = typeof handler === 'function' ? handler(request) : handler
    const status = reply.status ?? 200
    const body =
      status < 400
        ? { success: true, message: reply.message ?? 'OK', data: reply.data }
        : { success: false, message: reply.message ?? 'Failed', errors: reply.errors }
    return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
  })
  vi.stubGlobal('fetch', fetchMock)
  return {
    requests,
    sent: (method: string, path: string) =>
      requests.filter((request) => request.method === method && request.path === path),
  }
}

export function page<T>(results: T[]) {
  return { count: results.length, next: null, previous: null, results }
}
