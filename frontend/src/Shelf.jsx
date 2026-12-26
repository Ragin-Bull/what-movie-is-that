import { useState } from 'react'

const COLOURS = ['#75409a', '#d9679f', '#2a6fb5', '#f9b225', '#8cc7e8', '#7cc6b0', '#0e6f6b', '#e2412a']
const PREVIEW_WORDS = 55

// Three different stripes, always the same for the same film
function stripes(movieId) {
  const left = [...COLOURS]
  let seed = movieId
  return [0, 1, 2].map(() => {
    seed = (seed * 1103515245 + 12345) % 2147483648
    return left.splice(Math.floor((seed / 2147483648) * left.length), 1)[0]
  })
}

function Plot({ text }) {
  const [whole, setWhole] = useState(false)
  const words = text.split(' ')
  const long = words.length > PREVIEW_WORDS + 15
  return (
    <>
      <p>{whole || !long ? text : `${words.slice(0, PREVIEW_WORDS).join(' ')}…`}</p>
      {long && (
        <button className="link" onClick={() => setWhole(!whole)}>
          {whole ? 'Show less' : 'Read the whole plot'}
        </button>
      )}
    </>
  )
}

function Tape({ film, isOpen, isMatch, onToggle, recorded, onPick, panelId }) {
  return (
    <div className={`tape${isMatch ? ' match' : ''}`}>
      <button className="label" aria-expanded={isOpen} aria-controls={isOpen ? panelId : undefined} onClick={onToggle}>
        <span className="stripes" aria-hidden="true">
          {stripes(film.movie_id).map((colour) => <i key={colour} style={{ background: colour }} />)}
        </span>
        <span className="title">{film.title}</span>
        <span className="year">{film.year}</span>
      </button>
      {isOpen && (
        <div className="plot" id={panelId}>
          <Plot text={film.plot} />
          <button className="pick" disabled={recorded} onClick={onPick}>
            {recorded ? 'On the scoreboard' : "That's the one"}
          </button>
        </div>
      )}
    </div>
  )
}

export default function Shelf({ id, name, about, empty, films, open, onToggle, isRecorded, onPick }) {
  return (
    <section className="shelf" aria-labelledby={`${id}-name`}>
      <h2 id={`${id}-name`}>{name}</h2>
      <p>{about}</p>
      {films.length === 0 ? (
        <p className="none">{empty}</p>
      ) : (
        <ol>
          {films.map((film, i) => (
            <li key={film.movie_id}>
              <span className="place" aria-hidden="true">{i + 1}</span>
              <Tape
                film={film}
                panelId={`${id}-${film.movie_id}`}
                isOpen={open?.shelf === id && open.movieId === film.movie_id}
                isMatch={open?.movieId === film.movie_id}
                onToggle={() => onToggle(film.movie_id)}
                recorded={isRecorded(film.movie_id)}
                onPick={() => onPick(film)}
              />
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
