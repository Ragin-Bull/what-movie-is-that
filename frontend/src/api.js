const BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '')

async function request(path, options) {
  const response = await fetch(BASE + path, options)
  if (!response.ok) {
    const error = new Error(`The search service answered with ${response.status}`)
    error.status = response.status
    throw error
  }
  return response.json()
}

const get = (path, params, signal) => request(`${path}?${new URLSearchParams(params)}`, { signal })

export const searchFilms = (q, signal) => get('/search', { q, k: 5 }, signal)
export const askForAnswer = (q, signal) =>
  request('/answer', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ q }),
    signal,
  })
export const rankOf = (q, movieId) => get('/rank', { q, movie_id: movieId })
export const filmsByTitle = (title, signal) => get('/films', { title }, signal)
