import { APP_NAME } from '../config/brand'
import type { ApiErrorBody, ApiSuccess, AuthTokens, FieldErrors } from '../types'

const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? '/api'
const ACCESS_TOKEN_KEY = 'shopsphere.accessToken'
const REFRESH_TOKEN_KEY = 'shopsphere.refreshToken'
const NETWORK_ERROR_MESSAGE = "We couldn't reach the server. Check your connection and try again."
const UNEXPECTED_RESPONSE_MESSAGE =
  `The server's reply didn't come from the ${APP_NAME} API. Check that the ${APP_NAME} backend is running and that the dev proxy points to it.`
const SERVER_ERROR_MESSAGE = 'The server ran into a problem. Please try again in a moment.'
const SESSION_EXPIRED_MESSAGE = 'Your session has expired. Please sign in again.'

export const SESSION_EXPIRED_EVENT = 'shopsphere:session-expired'

type QueryValue = string | number | boolean | null | undefined

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  body?: unknown
  query?: Record<string, QueryValue>
  auth?: boolean
}

export class ApiError extends Error {
  status: number
  fieldErrors: FieldErrors

  constructor(status: number, message: string, fieldErrors: FieldErrors = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.fieldErrors = fieldErrors
  }
}

export function getTokens(): AuthTokens | null {
  const access = localStorage.getItem(ACCESS_TOKEN_KEY)
  const refresh = localStorage.getItem(REFRESH_TOKEN_KEY)
  return access && refresh ? { access, refresh } : null
}

export function saveTokens(tokens: AuthTokens): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access)
  localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh)
}

export function clearTokens(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
}

export function errorMessage(error: unknown, fallback = 'Something went wrong. Please try again.'): string {
  return error instanceof ApiError ? error.message : fallback
}

export function fieldErrorsOf(error: unknown): FieldErrors {
  return error instanceof ApiError ? error.fieldErrors : {}
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<ApiSuccess<T>> {
  const authenticated = options.auth !== false
  const response = await send(path, options, authenticated)
  if (response.status !== 401 || !authenticated || !getTokens()) {
    return parse<T>(response)
  }
  if (await refreshAccessToken()) {
    const retried = await send(path, options, authenticated)
    if (retried.status !== 401) {
      return parse<T>(retried)
    }
  }
  clearTokens()
  window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT))
  throw new ApiError(401, SESSION_EXPIRED_MESSAGE)
}

function buildUrl(path: string, query?: Record<string, QueryValue>): string {
  const params = new URLSearchParams()
  Object.entries(query ?? {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      params.set(key, String(value))
    }
  })
  const search = params.toString()
  return `${API_BASE_URL}${path}${search ? `?${search}` : ''}`
}

async function send(path: string, options: RequestOptions, authenticated: boolean): Promise<Response> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  const isFormData = options.body instanceof FormData
  if (options.body !== undefined && !isFormData) {
    headers['Content-Type'] = 'application/json'
  }
  const tokens = getTokens()
  if (authenticated && tokens) {
    headers.Authorization = `Bearer ${tokens.access}`
  }
  try {
    return await fetch(buildUrl(path, options.query), {
      method: options.method ?? 'GET',
      headers,
      body: options.body === undefined ? undefined : isFormData ? (options.body as FormData) : JSON.stringify(options.body),
    })
  } catch {
    throw new ApiError(0, NETWORK_ERROR_MESSAGE)
  }
}

async function parse<T>(response: Response): Promise<ApiSuccess<T>> {
  const body = parseJson(await response.text())
  if (!response.ok) {
    const errorBody = body as Partial<ApiErrorBody> | null
    if (!errorBody || typeof errorBody.success !== 'boolean') {
      throw new ApiError(response.status, response.status >= 500 ? SERVER_ERROR_MESSAGE : UNEXPECTED_RESPONSE_MESSAGE)
    }
    throw new ApiError(
      response.status,
      errorBody.message || `The request failed (${response.status}).`,
      normalizeFieldErrors(errorBody.errors),
    )
  }
  return body as ApiSuccess<T>
}

function parseJson(text: string): unknown {
  if (!text) {
    return null
  }
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

function normalizeFieldErrors(errors: Record<string, unknown> | undefined): FieldErrors {
  const normalized: FieldErrors = {}
  Object.entries(errors ?? {}).forEach(([field, value]) => {
    normalized[field] = flattenMessages(value)
  })
  return normalized
}

function flattenMessages(value: unknown): string[] {
  if (typeof value === 'string') {
    return [value]
  }
  if (Array.isArray(value)) {
    return value.flatMap(flattenMessages)
  }
  if (value && typeof value === 'object') {
    return Object.values(value).flatMap(flattenMessages)
  }
  return []
}

let refreshInFlight: Promise<boolean> | null = null

function refreshAccessToken(): Promise<boolean> {
  refreshInFlight ??= requestNewAccessToken().finally(() => {
    refreshInFlight = null
  })
  return refreshInFlight
}

async function requestNewAccessToken(): Promise<boolean> {
  const tokens = getTokens()
  if (!tokens) {
    return false
  }
  try {
    const response = await fetch(buildUrl('/users/token/refresh/'), {
      method: 'POST',
      headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: tokens.refresh }),
    })
    if (!response.ok) {
      return false
    }
    const body = (await response.json()) as ApiSuccess<{ access: string }>
    saveTokens({ access: body.data.access, refresh: tokens.refresh })
    return true
  } catch {
    return false
  }
}
