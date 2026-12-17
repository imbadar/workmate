// A label with its input, and the hint or error message underneath
export default function Field({ label, error, hint, children }) {
  return (
    <div className="field">
      <label className="field-label-wrap">
        <span className="field-label">{label}</span>
        {children}
      </label>
      {hint && !error && <span className="hint">{hint}</span>}
      {error && <span className="error-text" role="alert">{error}</span>}
    </div>
  )
}
