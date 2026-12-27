// The LLM's pick from the top five films, with a line from the plot as proof
const MESSAGES = {
  loading: 'Reading the top five plots…',
  unsure: 'Not sure about this one: none of the top five plots clearly matches. Try adding another detail you remember.',
  limit: 'That’s all the answers for today. The shelves below still work.',
  error: 'There’s no answer right now, but the shelves below still work.',
}

export default function Answer({ answer, onPick, isRecorded }) {
  const { kind, film, quote } = answer
  return (
    <section className="answer" role="status" aria-busy={kind === 'loading'}>
      {kind === 'found' ? (
        <>
          <p>It sounds like</p>
          <h2>
            {film.title} {film.year && <span>{film.year}</span>}
          </h2>
          <blockquote>“{quote}”</blockquote>
          <button className="outline" disabled={isRecorded(film.movie_id)} onClick={() => onPick(film)}>
            {isRecorded(film.movie_id) ? 'On the scoreboard' : "That's the one"}
          </button>
        </>
      ) : (
        <p>{MESSAGES[kind]}</p>
      )}
    </section>
  )
}
