// Shows an API error (or nothing). Field details, if any, are listed underneath.
export default function ErrorNote({ error }) {
  if (!error) return null
  return (
    <div className="alert alert-error" role="alert">
      {error.message}
      {error.details?.length > 0 && (
        <ul>{error.details.map((d, i) => <li key={i}>{d.field}: {d.message}</li>)}</ul>
      )}
    </div>
  )
}
