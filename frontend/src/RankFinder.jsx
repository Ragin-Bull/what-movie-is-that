import { useState } from 'react'
import { filmsByTitle, rankOf } from './api.js'

const place = (rank, missing) => (rank === null ? missing : `number ${rank.toLocaleString('en')}`)
const nameOf = (film) => (film.year ? `${film.title} (${film.year})` : film.title)

export default function RankFinder({ query, onPick, isRecorded }) {
  const [title, setTitle] = useState('')
  const [answer, setAnswer] = useState(null) // { kind: ranks | choose | none | error, ... }

  async function show(film) {
    try {
      setAnswer({ kind: 'ranks', film, ranks: await rankOf(query, film.movie_id) })
    } catch {
      setAnswer({ kind: 'error' })
    }
  }

  async function lookUp(event) {
    event.preventDefault()
    const wanted = title.trim()
    if (!wanted) return
    try {
      const films = await filmsByTitle(wanted)
      const exact = films.filter((film) => film.title.toLowerCase() === wanted.toLowerCase())
      const matches = exact.length ? exact : films
      if (matches.length === 0) setAnswer({ kind: 'none', wanted })
      else if (matches.length === 1) await show(matches[0])
      else setAnswer({ kind: 'choose', films: matches })
    } catch {
      setAnswer({ kind: 'error' })
    }
  }

  return (
    <section className="finder">
      <form onSubmit={lookUp}>
        <label htmlFor="film">Not on a shelf? Name the film to see how far down it was.</label>
        <div>
          <input
            id="film"
            placeholder="Film title"
            autoComplete="off"
            maxLength={200}
            value={title}
            onChange={(event) => setTitle(event.target.value)}
          />
          <button className="outline">Show its rank</button>
        </div>
      </form>
      <div role="status">
        {answer?.kind === 'none' && <p>“{answer.wanted}” isn’t one of the films here.</p>}
        {answer?.kind === 'error' && <p>That didn’t work. Try again.</p>}
        {answer?.kind === 'choose' && (
          <>
            <p>Which one?</p>
            <ul>
              {answer.films.map((film) => (
                <li key={film.movie_id}>
                  <button className="outline" onClick={() => show(film)}>{nameOf(film)}</button>
                </li>
              ))}
            </ul>
          </>
        )}
        {answer?.kind === 'ranks' && (
          <>
            <p>
              <strong>{nameOf(answer.film)}</strong> was {place(answer.ranks.keyword, 'not found')} by keyword,{' '}
              {place(answer.ranks.vector, 'not found')} by meaning and{' '}
              {place(answer.ranks.combined, 'outside the top 100s that get merged')} with both together.
            </p>
            <button
              className="outline"
              disabled={isRecorded(answer.film.movie_id)}
              onClick={() => onPick(answer.film)}
            >
              {isRecorded(answer.film.movie_id) ? 'On the scoreboard' : "That's the one"}
            </button>
          </>
        )}
      </div>
    </section>
  )
}
