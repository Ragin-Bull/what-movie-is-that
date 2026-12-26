const GOAL = 5
const COLUMNS = [
  ['keyword', 'Keyword'],
  ['vector', 'Meaning'],
  ['combined', 'Both'],
]

const orLast = (rank) => rank ?? Infinity

function Reels({ name, wins }) {
  return (
    <div className="reels">
      <h3>{name} wins: {wins}</h3>
      <div aria-hidden="true">
        {Array.from({ length: GOAL }, (_, i) => <i key={i} className={i < wins ? 'won' : undefined} />)}
      </div>
    </div>
  )
}

export default function Scoreboard({ scores, onClear }) {
  const keyword = scores.filter((s) => orLast(s.ranks.keyword) < orLast(s.ranks.vector)).length
  const meaning = scores.filter((s) => orLast(s.ranks.vector) < orLast(s.ranks.keyword)).length

  return (
    <section className="scoreboard" aria-labelledby="scoreboard">
      <h2 id="scoreboard">Who found it first?</h2>
      <p>When you spot your film, open its tape and press “That’s the one”. Try to collect five wins for each side.</p>
      <div className="tally">
        <Reels name="Keyword" wins={keyword} />
        <Reels name="Meaning" wins={meaning} />
      </div>
      {scores.length > 0 && (
        <>
          <table>
            <thead>
              <tr>
                <th scope="col">You typed</th>
                <th scope="col">The film</th>
                {COLUMNS.map(([id, name]) => <th scope="col" key={id}>{name}</th>)}
              </tr>
            </thead>
            <tbody>
              {scores.map((s) => {
                const best = Math.min(...COLUMNS.map(([id]) => orLast(s.ranks[id])))
                return (
                  <tr key={`${s.movieId} ${s.query}`}>
                    <td className="typed">{s.query}</td>
                    <td className="film">{s.title}</td>
                    {COLUMNS.map(([id, name]) => (
                      <td key={id} data-name={name} className={s.ranks[id] === best ? 'rank best' : 'rank'}>
                        {s.ranks[id]?.toLocaleString('en') ?? <span title="Not found">–</span>}
                      </td>
                    ))}
                  </tr>
                )
              })}
            </tbody>
          </table>
          <button className="outline" onClick={onClear}>Clear the scoreboard</button>
        </>
      )}
    </section>
  )
}
