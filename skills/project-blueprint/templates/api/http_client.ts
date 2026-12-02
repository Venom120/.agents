// Shared HTTP client + mock switch. The ONLY file that reads the mock env vars.
import axios, { AxiosError } from 'axios'

const env = import.meta.env

// Development builds only: a production bundle can never use mock data.
export const USE_MOCK_DATA: boolean = env.DEV && env.VITE_USE_MOCK_DATA === 'true'

// Development only: when the server answers 5xx, use the mock instead (4xx is never masked).
const MOCK_FALLBACK: boolean = env.DEV && env.VITE_MOCK_FALLBACK === 'true'

export const api = axios.create({ baseURL: env.VITE_BACKEND_URL, withCredentials: true })

/**
 * Wrap a server call with the mock rules.
 *   USE_MOCK_DATA        -> mock only, no network.
 *   MOCK_FALLBACK + 5xx  -> mock, with a console warning.
 *   anything else        -> the server result or its error.
 */
export async function withMock<T>(real: () => Promise<T>, mock: () => T | Promise<T>): Promise<T> {
  if (USE_MOCK_DATA) return mock()
  try {
    return await real()
  } catch (error) {
    const status = (error as AxiosError).response?.status ?? 0
    if (MOCK_FALLBACK && status >= 500) {
      console.warn(`[mock fallback] server returned ${status}; using mock data`)
      return mock()
    }
    throw error
  }
}
