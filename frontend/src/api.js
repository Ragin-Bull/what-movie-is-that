const BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '')

async function get(path, params, signal) {
  const response = await fetch(`${BASE}${path}?${new URLSearchParams(params)}`, { signal })
  if (!response.ok) throw new Error(`The search service answered with ${response.status}`)
  return response.json()
}

export const searchFilms = (q, signal) => get('/search', { q, k: 5 }, signal)
export const rankOf = (q, movieId) => get('/rank', { q, movie_id: movieId })
export const filmsByTitle = (title, signal) => get('/films', { title }, signal)
