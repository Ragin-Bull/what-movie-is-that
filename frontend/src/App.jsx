import { useEffect, useRef, useState } from 'react'
import { searchFilms, askForAnswer, rankOf } from './api.js'
import Answer from './Answer.jsx'
import Shelf from './Shelf.jsx'
import RankFinder from './RankFinder.jsx'
import Scoreboard from './Scoreboard.jsx'

const EXAMPLES = [
  "guy who can't remember anything tattoos clues on himself",
  'stuck living one day over and over',
  'robot cleaning up a planet nobody lives on',
  'bus explodes if it slows down',
  'kid talks to dead people',
  'rat secretly cooks in a fancy restaurant',
  'man alone on an island befriends a ball',
]

const SHELVES = [
  { id: 'keyword', name: 'Keyword search', about: 'Matches the exact words you typed', empty: 'No plot contains any of those words.' },
  { id: 'vector', name: 'Meaning search', about: 'Matches what you meant', empty: 'Nothing found.' },
  { id: 'combined', name: 'Both together', about: 'Merges both, then rereads the best 20', empty: 'Nothing found.' },
]

const STORAGE_KEY = 'what-was-that-movie:scoreboard'

function loadScores() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY))
    return Array.isArray(saved) ? saved : []
  } catch {
    return []
  }
}

export default function App() {
  const [text, setText] = useState('')
  const [found, setFound] = useState(null) // { query, results }
  const [status, setStatus] = useState('idle') // idle, loading, done, error
  const [answer, setAnswer] = useState(null) // { kind: loading | found | unsure | limit | error, film, quote }
  const [open, setOpen] = useState(null) // { shelf, movieId }
  const [scores, setScores] = useState(loadScores)
  const [saveError, setSaveError] = useState(false)
  const running = useRef(null)
  const input = useRef(null)
  const shelves = useRef(null)

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(scores))
    } catch {
      // Private browsing can block storage: the scoreboard still works until the tab closes
    }
  }, [scores])

  // On a phone the results start below the screen, so bring them into view
  useEffect(() => {
    const top = shelves.current?.getBoundingClientRect().top
    if (top > window.innerHeight * 0.6) {
      const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
      document.activeElement?.blur() // closes the on-screen keyboard
      shelves.current.scrollIntoView({ behavior: calm ? 'auto' : 'smooth' })
    }
  }, [found])

  async function search(raw) {
    const query = raw.trim()
    if (!query) {
      input.current?.focus()
      return
    }
    running.current?.abort()
    const controller = new AbortController()
    running.current = controller
    setStatus('loading')
    setSaveError(false)
    try {
      const results = await searchFilms(query, controller.signal)
      setFound({ query, results })
      setOpen(null)
      setStatus('done')
      getAnswer(query, controller.signal)
    } catch (error) {
      if (error.name !== 'AbortError') setStatus('error')
    }
  }

  // Asked for after the shelves appear, so a slow or missing answer never holds them up
  async function getAnswer(query, signal) {
    setAnswer({ kind: 'loading' })
    try {
      const { film, quote } = await askForAnswer(query, signal)
      setAnswer(film ? { kind: 'found', film, quote } : { kind: 'unsure' })
    } catch (error) {
      if (error.name !== 'AbortError') setAnswer({ kind: error.status === 429 ? 'limit' : 'error' })
    }
  }

  async function recordWin(film) {
    const { query } = found
    setSaveError(false)
    try {
      const ranks = await rankOf(query, film.movie_id)
      const row = { query, movieId: film.movie_id, title: film.title, ranks }
      setScores((old) => [row, ...old.filter((s) => s.query !== query || s.movieId !== film.movie_id)])
    } catch {
      setSaveError(true)
    }
  }

  const isRecorded = (movieId) =>
    scores.some((s) => s.query === found?.query && s.movieId === movieId)

  return (
    <>
      <header className="hero">
        <div className="wrap">
          <h1>What was that movie?</h1>
          <form
            onSubmit={(event) => {
              event.preventDefault()
              search(text)
            }}
          >
            <label className="plain" htmlFor="query">Describe the film. Badly is fine.</label>
            <div className="ask">
              <textarea
                id="query"
                ref={input}
                rows={2}
                maxLength={500}
                enterKeyHint="search"
                value={text}
                onChange={(event) => setText(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                    event.preventDefault()
                    search(text)
                  }
                }}
              />
              <button className="find">{status === 'loading' ? 'Looking…' : 'Find it'}</button>
            </div>
          </form>
          <p className="plain try" id="try">Or try one of these:</p>
          <ul className="chips" aria-labelledby="try">
            {EXAMPLES.map((example) => (
              <li key={example}>
                <button
                  onClick={() => {
                    setText(example)
                    search(example)
                  }}
                >
                  {example}
                </button>
              </li>
            ))}
          </ul>
        </div>
      </header>

      <main className="wrap" ref={shelves}>
        <p className="status" role="status">
          {status === 'idle' && 'Your results will line up here, one shelf for each kind of search.'}
          {status === 'loading' && 'Searching the shelves. This takes a few seconds…'}
          {status === 'done' &&
            `Searched ${found.results.total_films.toLocaleString('en')} films. Open a tape to read the plot.`}
        </p>
        {status === 'error' && (
          <p className="error" role="alert">
            The search didn’t work. Check that the backend is running, then{' '}
            <button className="link" onClick={() => search(text)}>try again</button>.
          </p>
        )}

        {found && (
          <div className={status === 'loading' ? 'busy' : undefined} aria-busy={status === 'loading'}>
            {answer && <Answer answer={answer} onPick={recordWin} isRecorded={isRecorded} />}
            <div className="shelves">
              {SHELVES.map((shelf) => (
                <Shelf
                  key={shelf.id}
                  {...shelf}
                  films={found.results[shelf.id]}
                  open={open}
                  onToggle={(movieId) =>
                    setOpen((now) =>
                      now?.shelf === shelf.id && now.movieId === movieId ? null : { shelf: shelf.id, movieId },
                    )
                  }
                  isRecorded={isRecorded}
                  onPick={recordWin}
                />
              ))}
            </div>
            {saveError && (
              <p className="error" role="alert">That film wasn’t added to the scoreboard. Try again.</p>
            )}
            <RankFinder key={found.query} query={found.query} onPick={recordWin} isRecorded={isRecorded} />
          </div>
        )}

        <Scoreboard scores={scores} onClear={() => setScores([])} />
      </main>

      <footer className="wrap">
        Plots from the{' '}
        <a href="https://www.cs.cmu.edu/~ark/personas/">CMU Movie Summary Corpus</a> (CC BY-SA), taken from
        Wikipedia in 2012, so newer films aren’t here.
      </footer>
    </>
  )
}
