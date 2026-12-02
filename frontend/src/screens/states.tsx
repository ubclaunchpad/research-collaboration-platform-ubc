// Shared loading / error / empty states, so no page ever shows a blank screen.
export function Loading({ what }: { what: string }) {
  return (
    <p className="muted" role="status">
      Loading {what}…
    </p>
  )
}

export function ErrorBox({ message, retry }: { message: string | null; retry?: () => void }) {
  return (
    <div className="card" role="alert">
      <p className="error">{message ?? 'Something went wrong.'}</p>
      {retry && (
        <button className="secondary" onClick={retry}>
          Try again
        </button>
      )}
    </div>
  )
}
